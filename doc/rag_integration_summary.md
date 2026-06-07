# RAG Integration — English Tutor

## Arsitektur

```mermaid
flowchart LR
    A["User Input"] --> B["Language Detection"]
    B --> C["Embed Query\n(nomic-embed-text)"]
    C --> D["ChromaDB\nSimilarity Search"]
    D --> E["Top-K Grammar\nChunks"]
    E --> F["Build Prompt\n(System + Context + Query)"]
    F --> G["qwen3:4b\n(Streaming)"]
    G --> H["Output ke Console"]
```

## Kenapa RAG Mempercepat Thinking?

| Tanpa RAG | Dengan RAG |
|-----------|------------|
| LLM harus **mengingat** semua grammar rules dari training data | LLM **membaca** referensi grammar yang diberikan di prompt |
| Butuh reasoning panjang untuk menentukan tense, pola, dll | Referensi sudah spesifik — LLM tinggal **mencocokkan** |
| Output sering inkonsisten (tergantung "mood" model) | Output lebih konsisten karena ada **ground truth** |
| Prompt pendek tapi model "berpikir keras" | Prompt lebih panjang tapi model **berpikir sedikit** |

## File yang Dibuat/Dimodifikasi

### Materi Grammar Baru (`data/grammar/`)
| File | Isi |
|------|-----|
| [tenses.md](file:///d:/Coding/Python/learn%20english/data/grammar/tenses.md) | 12 tenses lengkap (pola, penggunaan, contoh, kata kunci) |
| [sentence_patterns.md](file:///d:/Coding/Python/learn%20english/data/grammar/sentence_patterns.md) | 10 pola kalimat (S+V, S+V+O, passive, conditional, dll) |
| [parts_of_speech.md](file:///d:/Coding/Python/learn%20english/data/grammar/parts_of_speech.md) | 9 kelas kata (noun, verb, adjective, adverb, dll) |

### Kode
| File | Perubahan |
|------|-----------|
| [ingest.py](file:///d:/Coding/Python/learn%20english/app/service/ingest.py) | Refactored: menggunakan `chromadb` langsung (tanpa langchain_community), custom text splitter berbasis markdown headers |
| [LLM.py](file:///d:/Coding/Python/learn%20english/app/service/LLM.py) | Integrasi RAG: retrieve context dari ChromaDB → inject ke prompt → streaming output |

## Cara Pakai

```bash
# 1. Ingest materi grammar ke ChromaDB (jalankan sekali)
python app/service/ingest.py

# 2. Jalankan English Tutor
python app/service/LLM.py
```

## Menambah Materi Grammar

Cukup tambahkan file `.md` ke folder `data/grammar/`, lalu jalankan ulang `ingest.py`:

```bash
# Contoh: tambahkan materi modal verbs
# Buat file: data/grammar/modal_verbs.md
# Lalu re-ingest:
python app/service/ingest.py
```

> [!TIP]
> Gunakan format heading `## ` dan pemisah `---` untuk setiap section agar chunking optimal.
