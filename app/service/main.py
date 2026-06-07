"""
English Tutor — CLI interface.

Jalankan:
    python -m app.service.main
    atau
    python app/service/main.py
"""

import sys
import os

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Tambahkan root directory ke sys.path agar import 'app' berfungsi
base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if base_dir not in sys.path:
    sys.path.insert(0, base_dir)

from app.service.engine import auto_ingest, analyze_stream, detect_language, MODEL


def main():
    print("=" * 60)
    print("   English Tutor — RAG-Powered")
    print(f"   Model: {MODEL}")
    print("   Ketik 'exit' untuk keluar.")
    print("=" * 60)

    # Auto-ingest: otomatis rebuild DB jika ada file grammar baru/berubah
    print("\n[*] Memeriksa knowledge base...", end=" ", flush=True)
    try:
        collection, embeddings = auto_ingest()
        print(f"OK! ({collection.count()} chunks)\n")
    except Exception as e:
        print(f"\n[ERROR] {e}")
        return

    while True:
        try:
            query = input("Anda: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSampai jumpa!")
            break

        if not query:
            print("[!] Input tidak boleh kosong.\n")
            continue

        if query.lower() == "exit":
            print("Sampai jumpa!")
            break

        language = detect_language(query)
        print(f"\n[Bahasa: {language}]")
        print("=" * 60)

        for text in analyze_stream(query, collection, embeddings):
            print(text, end="", flush=True)

        print("\n" + "=" * 60 + "\n")


if __name__ == "__main__":
    main()
