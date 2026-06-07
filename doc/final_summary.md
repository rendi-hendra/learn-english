# English Tutor — Final Summary

## Masalah yang Diperbaiki (dari result_2.md)

| # | Masalah | Solusi |
|---|---------|--------|
| 1 | Preamble sebelum "## Translation" | Instruksi eksplisit + preamble stripper di kode |
| 2 | "Berapa harga kopi" dideteksi sebagai English | Heuristik kata Indonesia (50+ marker words) |
| 3 | Vocabulary dari kalimat Indonesia saat input English | "Analisis kalimat INGGRIS" + english_source dinamis |
| 4 | Grammar Tense/Pattern dalam Bahasa Inggris | Full few-shot example dalam Bahasa Indonesia |

## File Baru

- engine.py — Core engine (shared by CLI & API)
- main.py — CLI interface
- server.py — FastAPI RESTful API (4 endpoints)

## Auto-Ingest RAG

Otomatis re-ingest saat ada perubahan file grammar.
Tidak perlu jalankan ingest.py manual lagi.

## FastAPI Endpoints

- GET  /health          — Status server
- POST /analyze         — Analisis kalimat (full)
- POST /analyze/stream  — Analisis (Server-Sent Events)
- POST /ingest          — Force re-ingest

## Cara Menjalankan

CLI: python app/service/main.py
API: uvicorn app.api.server:app --host 127.0.0.1 --port 8000
Docs: http://127.0.0.1:8000/docs
