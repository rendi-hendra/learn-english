"""
Ingest script: Memuat materi grammar (.md) ke ChromaDB.

Jalankan:
    python app/service/ingest.py

Materi grammar disimpan di: data/grammar/*.md

Menggunakan chromadb + langchain_ollama langsung (tanpa langchain_community)
untuk menghindari dependency berat (spacy, torch).
"""

import os
import sys
import glob
import shutil
import chromadb
from langchain_ollama import OllamaEmbeddings

# Fix encoding untuk Windows console
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


# ==================================================
# CONFIG
# ==================================================

GRAMMAR_FOLDER = os.path.join("data", "grammar")
DB_PATH = os.path.join("chroma_db")
EMBEDDING_MODEL = "nomic-embed-text"
COLLECTION_NAME = "grammar"

CHUNK_SIZE = 500
CHUNK_OVERLAP = 100


# ==================================================
# TEXT SPLITTER (manual, tanpa langchain_text_splitters)
# ==================================================

def split_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list:
    """Memecah teks berdasarkan separator, lalu bagi per chunk_size."""

    # Split berdasarkan section header dulu
    sections = []
    current = ""

    for line in text.split("\n"):
        # Deteksi header markdown sebagai pemisah section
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

    # Pecah section yang terlalu besar
    chunks = []
    for section in sections:
        if len(section) <= chunk_size:
            chunks.append(section)
        else:
            # Sliding window
            words = section.split()
            current_chunk = []
            current_len = 0

            for word in words:
                current_chunk.append(word)
                current_len += len(word) + 1

                if current_len >= chunk_size:
                    chunks.append(" ".join(current_chunk))
                    # Overlap: simpan sebagian kata terakhir
                    overlap_words = max(1, len(current_chunk) * overlap // chunk_size)
                    current_chunk = current_chunk[-overlap_words:]
                    current_len = sum(len(w) + 1 for w in current_chunk)

            if current_chunk:
                chunks.append(" ".join(current_chunk))

    return chunks


# ==================================================
# LOAD & PROCESS GRAMMAR FILES
# ==================================================

def load_grammar_files() -> list:
    """Memuat dan memecah semua file .md dari folder grammar."""

    md_files = glob.glob(
        os.path.join(GRAMMAR_FOLDER, "**", "*.md"),
        recursive=True,
    )

    all_chunks = []

    for filepath in md_files:
        filename = os.path.basename(filepath)
        print(f"  [+] {filename}")

        with open(filepath, "r", encoding="utf-8") as f:
            text = f.read()

        chunks = split_text(text)

        for i, chunk in enumerate(chunks):
            all_chunks.append({
                "id": f"{filename}_{i}",
                "text": chunk,
                "source": filename,
            })

    return all_chunks


# ==================================================
# BUILD VECTOR DB
# ==================================================

def build_vector_db(chunks: list):
    """Membuat ChromaDB dari chunks."""

    # Hapus DB lama
    if os.path.exists(DB_PATH):
        shutil.rmtree(DB_PATH)
        print("[*] Removed old database.")

    # Buat embedding function
    embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)

    # Buat ChromaDB
    client = chromadb.PersistentClient(path=DB_PATH)
    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    # Batch embed & insert
    batch_size = 20
    total = len(chunks)

    for i in range(0, total, batch_size):
        batch = chunks[i : i + batch_size]
        texts = [c["text"] for c in batch]
        ids = [c["id"] for c in batch]
        metadatas = [{"source": c["source"]} for c in batch]

        # Embed
        vectors = embeddings.embed_documents(texts)

        collection.add(
            ids=ids,
            documents=texts,
            embeddings=vectors,
            metadatas=metadatas,
        )

        print(f"  [OK] {min(i + batch_size, total)}/{total} chunks indexed")

    return collection


# ==================================================
# MAIN
# ==================================================

def main():
    print("[START] Starting grammar indexing...\n")

    # Load
    print("[LOAD] Loading grammar files:")
    chunks = load_grammar_files()

    if not chunks:
        print("\n[WARN] Tidak ada file ditemukan di data/grammar/")
        print("       Pastikan ada file .md di folder tersebut.")
        return

    print(f"\n[OK] Total: {len(chunks)} chunks dari folder grammar\n")

    # Build
    print("[BUILD] Building vector database...")
    collection = build_vector_db(chunks)

    print(f"\n[DONE] INDEXING COMPLETE!")
    print(f"  Database   : {DB_PATH}")
    print(f"  Collection : {COLLECTION_NAME}")
    print(f"  Chunks     : {len(chunks)}")

    # Quick test
    print("\n[TEST] Query: 'present continuous tense'")
    embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)
    query_vec = embeddings.embed_query("present continuous tense")

    results = collection.query(
        query_embeddings=[query_vec],
        n_results=2,
    )

    if results["documents"]:
        for i, doc in enumerate(results["documents"][0]):
            source = results["metadatas"][0][i].get("source", "?")
            print(f"\n--- Result {i+1} (source: {source}) ---")
            print(doc[:200] + "...")


if __name__ == "__main__":
    main()
