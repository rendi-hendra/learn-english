"""
English Tutor — Core engine.

Berisi semua logic: language detection, RAG retrieval, prompt building, LLM call.
Dipakai oleh CLI (main.py) dan API (api.py).
"""

import os
import sys
import glob
import hashlib
import shutil

# pyrefly: ignore [missing-import]
from langdetect import detect
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_core.messages import SystemMessage, HumanMessage
import chromadb


# ==================================================
# CONFIG
# ==================================================

MODEL = "qwen2.5:7b"
EMBEDDING_MODEL = "nomic-embed-text"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
GRAMMAR_FOLDER = os.path.join(BASE_DIR, "..", "..", "data", "grammar")
DB_PATH = os.path.join(BASE_DIR, "..", "..", "chroma_db")
COLLECTION_NAME = "grammar"
TOP_K = 4
CHUNK_SIZE = 500
CHUNK_OVERLAP = 100

# File hash untuk deteksi perubahan (auto-ingest)
HASH_FILE = os.path.join(DB_PATH, ".content_hash")

llm = ChatOllama(
    model=MODEL,
    temperature=0.1,
    think=False,
)


# ==================================================
# TEXT SPLITTER
# ==================================================

def split_text(text: str) -> list[str]:
    """Memecah teks berdasarkan markdown headers, lalu sliding window."""
    sections = []
    current = ""

    for line in text.split("\n"):
        if line.startswith("## ") and current.strip():
            sections.append(current.strip())
            current = line + "\n"
        elif line.strip() == "---" and current.strip():
            sections.append(current.strip())
            current = ""
        else:
            current += line + "\n"

    if current.strip():
        sections.append(current.strip())

    chunks = []
    for section in sections:
        if len(section) <= CHUNK_SIZE:
            chunks.append(section)
        else:
            words = section.split()
            buf = []
            buf_len = 0
            for word in words:
                buf.append(word)
                buf_len += len(word) + 1
                if buf_len >= CHUNK_SIZE:
                    chunks.append(" ".join(buf))
                    keep = max(1, len(buf) * CHUNK_OVERLAP // CHUNK_SIZE)
                    buf = buf[-keep:]
                    buf_len = sum(len(w) + 1 for w in buf)
            if buf:
                chunks.append(" ".join(buf))

    return chunks


# ==================================================
# AUTO-INGEST (RAG otomatis saat startup)
# ==================================================

def _compute_content_hash() -> str:
    """Hash gabungan semua file grammar untuk deteksi perubahan."""
    h = hashlib.md5()
    grammar_path = os.path.normpath(GRAMMAR_FOLDER)

    md_files = sorted(glob.glob(os.path.join(grammar_path, "**", "*.md"), recursive=True))
    for fp in md_files:
        h.update(fp.encode())
        h.update(str(os.path.getmtime(fp)).encode())
        h.update(str(os.path.getsize(fp)).encode())

    return h.hexdigest()


def _read_saved_hash() -> str:
    try:
        with open(HASH_FILE, "r") as f:
            return f.read().strip()
    except FileNotFoundError:
        return ""


def _save_hash(h: str):
    os.makedirs(os.path.dirname(HASH_FILE), exist_ok=True)
    with open(HASH_FILE, "w") as f:
        f.write(h)


def auto_ingest(force: bool = False) -> tuple:
    """
    Otomatis ingest jika:
    - DB belum ada, ATAU
    - Ada file grammar baru/berubah, ATAU
    - force=True

    Returns: (collection, embeddings)
    """
    grammar_path = os.path.normpath(GRAMMAR_FOLDER)
    embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)

    current_hash = _compute_content_hash()
    saved_hash = _read_saved_hash()
    db_exists = os.path.exists(DB_PATH) and os.path.isdir(DB_PATH)

    needs_ingest = force or not db_exists or (current_hash != saved_hash)

    if not needs_ingest:
        # DB masih up-to-date
        client = chromadb.PersistentClient(path=DB_PATH)
        collection = client.get_collection(name=COLLECTION_NAME)
        return collection, embeddings

    # --- Perlu re-ingest ---
    print("[AUTO-INGEST] Perubahan terdeteksi, membangun ulang database...")

    # Load & chunk
    md_files = glob.glob(os.path.join(grammar_path, "**", "*.md"), recursive=True)
    all_chunks = []
    for fp in md_files:
        filename = os.path.basename(fp)
        with open(fp, "r", encoding="utf-8") as f:
            text = f.read()
        for i, chunk in enumerate(split_text(text)):
            all_chunks.append({
                "id": f"{filename}_{i}",
                "text": chunk,
                "source": filename,
            })

    if not all_chunks:
        raise RuntimeError(f"Tidak ada file .md di {grammar_path}")

    print(f"[AUTO-INGEST] {len(all_chunks)} chunks dari {len(md_files)} file")

    # Rebuild DB
    if os.path.exists(DB_PATH):
        shutil.rmtree(DB_PATH)

    client = chromadb.PersistentClient(path=DB_PATH)
    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    batch_size = 20
    for i in range(0, len(all_chunks), batch_size):
        batch = all_chunks[i: i + batch_size]
        vectors = embeddings.embed_documents([c["text"] for c in batch])
        collection.add(
            ids=[c["id"] for c in batch],
            documents=[c["text"] for c in batch],
            embeddings=vectors,
            metadatas=[{"source": c["source"]} for c in batch],
        )

    _save_hash(current_hash)
    print(f"[AUTO-INGEST] Selesai! {collection.count()} chunks indexed.")

    return collection, embeddings


# ==================================================
# RAG RETRIEVAL
# ==================================================

def retrieve_context(collection, embeddings, query: str) -> str:
    """Ambil materi grammar yang relevan dari ChromaDB."""
    query_vec = embeddings.embed_query(query)
    results = collection.query(query_embeddings=[query_vec], n_results=TOP_K)

    if not results["documents"] or not results["documents"][0]:
        return ""

    parts = []
    for i, doc in enumerate(results["documents"][0]):
        src = results["metadatas"][0][i].get("source", "?")
        parts.append(f"[{src}] {doc}")

    return "\n\n".join(parts)


# ==================================================
# LANGUAGE DETECTOR
# ==================================================

INDO_MARKERS = frozenset({
    "saya", "aku", "kamu", "dia", "kami", "mereka", "ini", "itu",
    "yang", "dan", "atau", "di", "ke", "dari", "untuk", "dengan",
    "pada", "adalah", "ada", "tidak", "bukan", "sudah", "sedang",
    "akan", "bisa", "harus", "mau", "ingin", "sangat", "sekali",
    "berapa", "apa", "siapa", "dimana", "kapan", "kenapa", "mengapa",
    "bagaimana", "kalau", "jika", "karena", "tetapi", "tapi",
    "juga", "lagi", "masih", "belum", "pernah", "selalu", "sering",
    "harga", "beli", "jual", "makan", "minum", "pergi", "datang",
    "rumah", "sekolah", "kerja", "belajar", "tinggal", "butuh",
    "tolong", "boleh", "coba", "suka", "bisa", "seperti", "tentang",
    "kopi", "susu", "toko", "tiket", "kereta", "harga",
})


def detect_language(text: str) -> str:
    words = set(text.lower().replace("?", "").replace("!", "").replace(".", "").split())
    if len(words & INDO_MARKERS) >= 2:
        return "Indonesian"
    try:
        return "Indonesian" if detect(text) == "id" else "English"
    except Exception:
        return "Indonesian"


# ==================================================
# PROMPT BUILDER
# ==================================================

def build_prompt(language: str, context: str) -> str:

    target = "Bahasa Inggris" if language == "Indonesian" else "Bahasa Indonesia"

    ref = ""
    if context:
        ref = f"\nREFERENSI:\n{context}\n---\n"

    return f"""Kamu adalah guru bahasa Inggris untuk pelajar Indonesia.
{ref}
ATURAN WAJIB:
1. Langsung tulis "## Translation" sebagai baris pertama. DILARANG menulis kalimat pembuka apapun.
2. Terjemahkan ke {target}. Jika ambigu, tulis terjemahan utama lalu "Alternatif: ..." beserta penjelasan perbedaannya.
3. Vocabulary: pecah kata dari kalimat INGGRIS (jika input Indonesia, pecah dari hasil terjemahan; jika input Inggris, pecah dari input asli). Satu baris = satu kata Inggris.
4. Grammar & Structure: analisis kalimat INGGRIS-nya.
5. Semua penjelasan (Vocabulary arti, Grammar, Explanation, Breakdown, Catatan) WAJIB Bahasa Indonesia.
6. DILARANG menjawab isi pertanyaan atau memberi info faktual.
7. Catatan harus berisi tips BAHASA saja.

CONTOH (input: "Saya belajar bahasa Inggris setiap hari"):

## Translation

I study English every day.

---

## Vocabulary

| Kata | Kelas Kata | Arti |
|------|------------|------|
| I | pronoun | saya |
| study | verb | belajar |
| English | noun | bahasa Inggris |
| every | adjective | setiap |
| day | noun | hari |

---

## Grammar

### Tense
Simple Present Tense — digunakan untuk kebiasaan atau rutinitas.

### Pattern
Subject + Verb1 + Object

### Components
| Komponen | Kata | Fungsi |
|----------|------|--------|
| Subject | I | pelaku tindakan |
| Verb | study | kata kerja utama |
| Object | English | objek yang dipelajari |
| Adverb | every day | keterangan frekuensi |

### Explanation
Kalimat ini menggunakan Simple Present Tense karena menyatakan kebiasaan. Polanya adalah Subject + Verb1 + Object. Kata "every day" menunjukkan aktivitas rutin.

---

## Sentence Structure

### Breakdown
- "I" — subjek, pelaku
- "study English" — predikat + objek
- "every day" — keterangan waktu

### Catatan
Kata "every day" (dua kata) adalah keterangan waktu. Berbeda dengan "everyday" (satu kata) yang merupakan kata sifat.

--- AKHIR CONTOH ---

Sekarang analisis kalimat pengguna. Ingat: baris pertama HARUS "## Translation"."""


# ==================================================
# ANALYZE (fungsi utama)
# ==================================================

def analyze(query: str, collection, embeddings) -> str:
    """Analisis kalimat: detect → retrieve → prompt → LLM."""
    language = detect_language(query)
    context = retrieve_context(collection, embeddings, query)

    messages = [
        SystemMessage(content=build_prompt(language, context)),
        HumanMessage(content=query),
    ]

    response = llm.invoke(messages)
    result = response.content.strip()

    # Strip preamble jika model masih menambahkan teks sebelum ## Translation
    marker = "## Translation"
    idx = result.find(marker)
    if idx > 0:
        result = result[idx:]

    return result, language


def analyze_stream(query: str, collection, embeddings):
    """Sama seperti analyze tapi streaming (generator)."""
    language = detect_language(query)
    context = retrieve_context(collection, embeddings, query)

    messages = [
        SystemMessage(content=build_prompt(language, context)),
        HumanMessage(content=query),
    ]

    # Collect + strip preamble
    buffer = []
    started = False

    for chunk in llm.stream(messages):
        text = chunk.content
        buffer.append(text)

        if not started:
            joined = "".join(buffer)
            idx = joined.find("## Translation")
            if idx >= 0:
                started = True
                yield joined[idx:]
        else:
            yield text

    # Jika model tidak pernah outputkan marker (fallback)
    if not started:
        yield "".join(buffer)
