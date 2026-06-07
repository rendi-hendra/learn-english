# Analisis Hasil Percobaan English Tutor

## Verdict: ❌ Belum Bagus — Ada 6 Masalah Kritis

---

## Masalah 1: Vocabulary Tidak Lengkap (3 dari 5 percobaan)

**Percobaan 1** — Input: *"Sekarang saya sedang menonton video komedi dan saya sangat terhibur"*
```
| Kata | Kelas Kata | Arti |
|------|------------|------|
| ... | ... | ... |    ← KOSONG, tidak diisi
```

**Percobaan 3** — Input: *"Nama saya rendi..."*
```
| Nama saya rendi | Proper Noun | Nama Pribadi |   ← Tidak dipecah per kata
| sekarang sedang kuliah s1 rekayasa perangkat lunak | Common Noun | Jurusan Sistem Informasi |  ← Salah arti!
```

> [!CAUTION]
> Model menggabungkan beberapa kata jadi satu baris, bukan per kata. Dan "Rekayasa Perangkat Lunak" diterjemahkan jadi "Sistem Informasi" — ini **factually wrong**.

**Akar masalah**: Prompt hanya memberi contoh `| ... | ... | ... |` sebagai placeholder. Model tidak paham harus memecah **per kata**.

---

## Masalah 2: Penjelasan Menggunakan Bahasa Inggris (2 dari 5 percobaan)

**Percobaan 4** — Input: *"Berapa tiket kereta ke Surabaya?"*
```
### Explanation
The sentence uses the present simple tense to ask about a quantity of tickets.
```

**Percobaan 5** — Input: *"Aku sangat suka Jepang..."*
```
### Explanation
The sentence uses the present simple tense to express a general preference.
```

> [!WARNING]
> Aturan prompt menyatakan "Semua bagian lainnya: WAJIB Bahasa Indonesia", tapi model tetap menulis penjelasan dalam Bahasa Inggris. Ini menunjukkan instruksi bahasa **tidak cukup kuat** untuk model `qwen2.5`.

**Akar masalah**: Constraint bahasa kurang tegas. `qwen2.5` cenderung "lupa" constraint saat prompt panjang.

---

## Masalah 3: Grammar Analysis Salah / Ngawur

**Percobaan 2** — *"Saya akan ke Jepang tahun depan saat musim dingin"*
```
| ke Jepang | Verb-ing (Gerund) | ← "ke Jepang" BUKAN gerund
| saat musim dingin | Verb-ing (Gerund) | ← "saat musim dingin" BUKAN gerund
```

**Percobaan 5** — *"Aku sangat suka Jepang karena Jepang negara yang indah"*
```
### Pattern
There is a country that I like.   ← Ini BUKAN pola dari kalimat input
```
Model mengarang pola kalimat yang tidak ada hubungannya dengan input.

> [!CAUTION]
> Model **menganalisis kalimat Indonesia**, bukan kalimat Inggris hasil terjemahan. Ini terbalik — seharusnya grammar analysis dilakukan pada kalimat **Inggris**.

**Akar masalah**: Prompt tidak secara eksplisit menyatakan "analisis grammar dari kalimat **hasil terjemahan (Bahasa Inggris)**, bukan kalimat asli."

---

## Masalah 4: Translation Kurang Tepat

**Percobaan 4** — *"Berapa tiket kereta ke Surabaya?"*
```
Translation: How many train tickets to Surabaya?
```
Seharusnya: **"How much is the train ticket to Surabaya?"** — konteks menanyakan **harga**, bukan jumlah.

**Akar masalah**: "Berapa" dalam Bahasa Indonesia bisa berarti "how much" (harga) atau "how many" (jumlah). Model tidak punya konteks untuk membedakannya. Prompt bisa ditambahkan instruksi untuk mempertimbangkan **konteks makna**.

---

## Masalah 5: Sentence Structure Breakdown Dangkal

Di hampir semua percobaan, breakdown hanya mengulang apa yang sudah ada di Grammar Components tanpa menambah insight baru. Contoh dari Percobaan 3:

```
### Breakdown
- I (Subject)
- am (Be-Verb)
- currently studying (Verb-ing)
- at S1 Software Engineering (Object)
```

Ini **duplikasi** dari tabel Components. Tidak ada analisis tambahan yang berguna.

---

## Masalah 6: Catatan/Notes Berisi Informasi Salah

**Percobaan 1**:
> "I am very entertained" berada di akhir kalimat karena dalam tenses present continuous, **objek biasanya ditempatkan di akhir kalimat**."

Ini **bukan alasan** kenapa "I am very entertained" di akhir. Alasan sebenarnya adalah karena ini klausa kedua yang dihubungkan oleh conjunction "and".

**Percobaan 4**:
> "ke" dalam Bahasa Indonesia berfungsi sebagai preposisi, **yang tidak ada di Bahasa Inggris**."

Ini **salah besar**. Bahasa Inggris punya preposisi "to" yang setara dengan "ke".

---

## Root Cause Analysis

| # | Masalah | Akar Masalah | Solusi |
|---|---------|-------------|--------|
| 1 | Vocabulary kosong/gabungan | Prompt tidak memberi contoh konkret per-kata | Tambah few-shot example di prompt |
| 2 | Explanation pakai Bahasa Inggris | Constraint bahasa lemah | Perkuat instruksi + tambah contoh Bahasa Indonesia |
| 3 | Grammar analysis dari kalimat Indonesia | Tidak jelas mana yang harus dianalisis | Eksplisit: "Analisis grammar dari TRANSLATION" |
| 4 | Terjemahan ambigu | Tidak ada instruksi pertimbangkan konteks | Tambah instruksi konteks |
| 5 | Breakdown duplikasi | Format terlalu mirip Components | Bedakan scope Breakdown vs Components |
| 6 | Catatan factually wrong | Model `qwen2.5` (7B) terlalu kecil | RAG + few-shot untuk constraint output |

> [!IMPORTANT]
> **Masalah utama bukan di RAG**, tapi di **prompt engineering** dan keterbatasan model `qwen2.5` (7B parameter). RAG sudah bekerja (context di-retrieve), tapi model terlalu lemah untuk mengikuti instruksi kompleks secara konsisten.

## Rekomendasi Perbaikan

1. **Perkuat prompt** — Tambah few-shot examples, eksplisitkan "analisis dari kalimat Inggris", dan perkuat constraint bahasa Indonesia
2. **Pecah Vocabulary ke pre-processing** — Gunakan RAG untuk mapping kata → arti dari knowledge base, jangan sepenuhnya bergantung pada model
3. **Pertimbangkan model lebih besar** — `qwen2.5:14b` atau `qwen3:8b` jika hardware memungkinkan
