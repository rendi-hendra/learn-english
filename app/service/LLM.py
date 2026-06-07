"""
English Tutor — RAG-powered language learning assistant.

Menggunakan ChromaDB untuk mengambil materi grammar yang relevan
sebelum meminta LLM membuat analisis. Ini mengurangi beban thinking
LLM secara signifikan karena referensi grammar sudah disediakan.
"""

import sys
# pyrefly: ignore [missing-import]
from langdetect import detect
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_core.messages import SystemMessage, HumanMessage
import chromadb

# Fix encoding untuk Windows console
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


# ==================================================
# CONFIG
# ==================================================

MODEL = "qwen2.5:7b"
EMBEDDING_MODEL = "nomic-embed-text"
DB_PATH = "./chroma_db"
COLLECTION_NAME = "grammar"
TOP_K = 4  # Jumlah chunk referensi yang diambil

llm = ChatOllama(
    model=MODEL,
    temperature=0.1,
    think=False,
)


# ==================================================
# RAG: VECTOR STORE
# ==================================================

def load_vector_store():
    """Memuat ChromaDB yang sudah di-ingest."""
    client = chromadb.PersistentClient(path=DB_PATH)
    collection = client.get_collection(name=COLLECTION_NAME)
    embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)
    return collection, embeddings


def retrieve_context(collection, embeddings, query: str) -> str:
    """Ambil materi grammar yang relevan dari ChromaDB."""
    query_vec = embeddings.embed_query(query)

    results = collection.query(
        query_embeddings=[query_vec],
        n_results=TOP_K,
    )

    if not results["documents"] or not results["documents"][0]:
        return ""

    context_parts = []
    for i, doc in enumerate(results["documents"][0]):
        source = results["metadatas"][0][i].get("source", "unknown")
        context_parts.append(f"[Sumber: {source}]\n{doc}")

    return "\n\n---\n\n".join(context_parts)


# ==================================================
# LANGUAGE DETECTOR
# ==================================================

def detect_language(text: str) -> str:
    """
    Deteksi bahasa dengan multi-signal:
    1. langdetect sebagai primary
    2. Heuristik kata Indonesia umum sebagai fallback
    """
    # Kata-kata Indonesia yang sangat jarang muncul di kalimat English
    indo_markers = {
        "saya", "aku", "kamu", "dia", "kami", "mereka", "ini", "itu",
        "yang", "dan", "atau", "di", "ke", "dari", "untuk", "dengan",
        "pada", "adalah", "ada", "tidak", "bukan", "sudah", "sedang",
        "akan", "bisa", "harus", "mau", "ingin", "sangat", "sekali",
        "berapa", "apa", "siapa", "dimana", "kapan", "kenapa", "mengapa",
        "bagaimana", "kalau", "jika", "karena", "tetapi", "tapi",
        "juga", "lagi", "masih", "belum", "pernah", "selalu", "sering",
        "harga", "beli", "jual", "makan", "minum", "pergi", "datang",
        "rumah", "sekolah", "kerja", "belajar", "tinggal", "butuh",
    }

    words = set(text.lower().split())
    indo_count = len(words & indo_markers)

    # Jika ada 2+ kata Indonesia, pasti Indonesian
    if indo_count >= 2:
        return "Indonesian"

    # Fallback ke langdetect
    try:
        lang = detect(text)
        return "Indonesian" if lang == "id" else "English"
    except Exception:
        return "Indonesian"


# ==================================================
# PROMPT BUILDER (RAG-ENHANCED)
# ==================================================

def build_prompt(language: str, context: str) -> str:

    target_lang = "Bahasa Inggris" if language == "Indonesian" else "Bahasa Indonesia"

    # Tentukan mana kalimat Inggris yang harus dianalisis
    if language == "Indonesian":
        english_source = "kalimat HASIL TERJEMAHAN (Bahasa Inggris)"
    else:
        english_source = "kalimat INPUT asli (yang sudah dalam Bahasa Inggris)"

    context_section = ""
    if context:
        context_section = f"""
REFERENSI GRAMMAR:

{context}

---
"""

    return f"""Kamu adalah guru bahasa Inggris untuk pelajar Indonesia.
{context_section}
INSTRUKSI KRITIS:
- Langsung mulai dari "## Translation". DILARANG menulis kalimat pembuka, sapaan, atau komentar apapun sebelum "## Translation".
- Terjemahkan ke {target_lang}.
- Jika input ambigu (contoh: "berapa" bisa berarti "how much" atau "how many"), berikan terjemahan utama lalu tambahkan alternatif.
- Semua analisis (Vocabulary, Grammar, Structure) SELALU dilakukan pada versi BAHASA INGGRIS dari kalimat, yaitu {english_source}.
- Vocabulary: pecah kalimat Inggris per kata. Satu baris = satu kata Inggris.
- Grammar & Structure: analisis pola, tense, dan komponen dari kalimat Inggris.

BAHASA OUTPUT:
- "## Translation": {target_lang}.
- SEMUA bagian lain: WAJIB Bahasa Indonesia. TIDAK BOLEH ada penjelasan dalam Bahasa Inggris.

LARANGAN:
- DILARANG menulis teks apapun sebelum "## Translation".
- DILARANG menjawab isi pertanyaan (contoh salah: "Silakan cek harga di toko").
- DILARANG memberi informasi faktual (contoh salah: "Jepang terkenal dengan budayanya").

CONTOH OUTPUT LENGKAP (untuk input "Saya belajar bahasa Inggris setiap hari"):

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
Simple Present Tense — digunakan untuk kebiasaan atau rutinitas yang dilakukan secara berulang.

### Pattern
Subject + Verb1 + Object + Adverb of Frequency

### Components
| Komponen | Kata | Fungsi |
|----------|------|--------|
| Subject | I | pelaku tindakan |
| Verb | study | kata kerja utama, menyatakan aktivitas |
| Object | English | objek yang dipelajari |
| Adverb | every day | keterangan frekuensi, menunjukkan kebiasaan |

### Explanation
Kalimat ini menggunakan Simple Present Tense karena menyatakan kebiasaan sehari-hari. Polanya adalah Subject + Verb1 + Object. Kata "every day" menjadi penanda waktu yang menunjukkan bahwa aktivitas ini dilakukan secara rutin.

---

## Sentence Structure

### Breakdown
- "I" — subjek, pelaku tindakan
- "study English" — predikat + objek, inti kegiatan
- "every day" — keterangan waktu, menunjukkan frekuensi

### Catatan
Kata "every day" (dua kata, terpisah) adalah keterangan waktu yang berarti "setiap hari". Berbeda dengan "everyday" (satu kata, digabung) yang merupakan kata sifat yang berarti "sehari-hari".

--- AKHIR CONTOH ---

Sekarang, analisis kalimat yang diberikan pengguna. Ingat:
1. Langsung mulai dari "## Translation", tanpa kalimat pembuka.
2. Vocabulary dan Grammar dari kalimat INGGRIS-nya ({english_source}).
3. Semua penjelasan dalam Bahasa Indonesia."""


# ==================================================
# ENGLISH TUTOR AGENT
# ==================================================

def english_tutor(query: str, language: str, collection, embeddings) -> str:

    # 1. Retrieve materi grammar yang relevan
    context = retrieve_context(collection, embeddings, query)

    # 2. Build prompt dengan konteks RAG
    messages = [
        SystemMessage(content=build_prompt(language, context)),
        HumanMessage(content=query),
    ]

    # 3. Streaming output
    print()
    result_chunks = []
    for chunk in llm.stream(messages):
        text = chunk.content
        print(text, end="", flush=True)
        result_chunks.append(text)
    print()

    return "".join(result_chunks)


# ==================================================
# MAIN LOOP
# ==================================================

def main():

    print("=" * 60)
    print("   ✅ English Tutor — RAG-Powered")
    print(f"   Model: {MODEL}")
    print(f"   Knowledge Base: {DB_PATH}")
    print("   Ketik 'exit' untuk keluar.")
    print("=" * 60)

    # Load vector store
    print("\n📚 Loading knowledge base...", end=" ", flush=True)

    try:
        collection, embeddings = load_vector_store()
        count = collection.count()
        print(f"OK! ({count} chunks loaded)\n")
    except Exception as e:
        print(f"\n⚠️  Gagal memuat ChromaDB: {e}")
        print("   Jalankan dulu: python app/service/ingest.py")
        return

    while True:

        try:
            query = input("Anda: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 Sampai jumpa!")
            break

        if not query:
            print("⚠️  Input tidak boleh kosong.\n")
            continue

        if query.lower() == "exit":
            print("👋 Sampai jumpa!")
            break

        language = detect_language(query)

        print(f"\n🌐 Bahasa terdeteksi : {language}")
        print("📖 Mencari referensi + memproses...", end="", flush=True)

        print("\n" + "=" * 60)

        english_tutor(
            query=query,
            language=language,
            collection=collection,
            embeddings=embeddings,
        )

        print("=" * 60)
        print()


if __name__ == "__main__":
    main()