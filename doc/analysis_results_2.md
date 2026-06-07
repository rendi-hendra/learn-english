# Analisis Hasil Percobaan English Tutor — Round 2

## Perbandingan: qwen2.5:3b vs qwen2.5:7b

Analisis ini membandingkan 6 masalah dari [analysis_results_1.md](file:///d:/Coding/Python/learn%20english/doc/analysis_results_1.md) terhadap hasil baru menggunakan `qwen2.5:7b`.

---

## Ringkasan Skor Per Masalah

| # | Masalah | qwen2.5:3b | qwen2.5:7b | Status |
|---|---------|-----------|-----------|--------|
| 1 | Vocabulary tidak lengkap | ❌ Kosong/gabungan | ✅ Per kata, lengkap | **FIXED** |
| 2 | Penjelasan pakai Bahasa Inggris | ❌ 2/5 English | ⚠️ 2/3 English | **MASIH BERMASALAH** |
| 3 | Grammar analysis salah/ngawur | ❌ Gerund salah | ⚠️ Pola salah di "Berapa tiket" | **MEMBAIK, belum sempurna** |
| 4 | Terjemahan ambigu | ❌ "How many" | ❌ "How many" | **BELUM FIXED** |
| 5 | Sentence Structure duplikasi | ❌ Duplikasi | ✅ Lebih detail | **FIXED** |
| 6 | Catatan berisi info salah | ❌ Factually wrong | ⚠️ Masih ada saran di luar bahasa | **SEBAGIAN FIXED** |

## Verdict: ⚠️ Membaik Signifikan, Tapi 3 Masalah Masih Ada

---

## Detail Analisis Per Percobaan (qwen2.5:7b)

### Percobaan 7B-1: "Nama saya Rendi..."

````carousel
**✅ Vocabulary — FIXED**
Sebelumnya (3b):
```
| Nama saya rendi | Proper Noun | Nama Pribadi |  ← Gabungan
| sekarang sedang kuliah s1 rekayasa perangkat lunak | Common Noun | Jurusan Sistem Informasi | ← SALAH
```

Sekarang (7b):
```
| nama      | Noun    | name                 |
| saya      | Pronoun | I                    |
| tinggal   | Verb    | live                 |
| sekarang  | Adverb  | now                  |
| sedang    | Adverb  | currently            |
| kuliah    | Verb    | studying             |
| rekayasa perangkat lunak | Noun | software engineering |
```
Sudah dipecah per kata dan arti sudah benar (Software Engineering, bukan Sistem Informasi).
<!-- slide -->
**❌ Explanation — MASIH ENGLISH**
```
### Explanation
- Present Simple: Used to describe a habitual action or general truth.
  In the sentence "I live in Surabaya now," "live" is used to state where you reside.
- Present Continuous: Used to describe an action that is happening at the moment of speaking.
```
Seluruh Explanation dan Sentence Structure ditulis dalam **Bahasa Inggris**, melanggar aturan prompt.
<!-- slide -->
**⚠️ Catatan — Saran di Luar Lingkup**
```
### Catatan
For practice, try using different tenses and conjunctions to connect these sentences.
```
Ini masih memberikan **saran praktik** (di luar analisis bahasa) dan ditulis dalam **Bahasa Inggris**.
````

### Percobaan 7B-2: "Berapa tiket kereta ke Surabaya?"

````carousel
**❌ Translation — MASIH SALAH**
```
How many train tickets to Surabaya are there?
```
Sama seperti 3b, model mengartikan "berapa" sebagai "how many" (jumlah), bukan "how much" (harga).
Terjemahan yang lebih tepat: **"How much is the train ticket to Surabaya?"**
<!-- slide -->
**⚠️ Grammar Pattern — SALAH**
```
### Pattern
There + be + Subject
```
Pola ini **bukan** pola dari kalimat input maupun terjemahan. "How many train tickets to Surabaya are there?" seharusnya menggunakan pola **WH-Question**:
```
How many + Noun + Prepositional Phrase + Auxiliary + there?
```
<!-- slide -->
**⚠️ Vocabulary — Gabungan**
```
| tiket kereta | noun | train ticket |
```
"tiket" dan "kereta" seharusnya dipisah masing-masing sebagai kata individual.
<!-- slide -->
**❌ Catatan — MELANGGAR LARANGAN**
```
### Catatan
Pastikan untuk memeriksa ketersediaan tiket kereta secara langsung di stasiun
atau melalui situs resmi perusahaan kereta api...
```
Ini **menjawab isi pertanyaan** dan memberikan **informasi faktual** — keduanya masuk **LARANGAN** di prompt.
````

### Percobaan 7B-3: "Sekarang saya sedang menonton video komedi..."

````carousel
**✅ TERBAIK dari semua percobaan**

Vocabulary sudah per kata dan benar:
```
| now       | adverb | sekarang  |
| watch     | verb   | menonton  |
| comedy    | noun   | komedi    |
| video     | noun   | video     |
| entertain | verb   | menghibur |
```
<!-- slide -->
**✅ Grammar — Benar & Bahasa Indonesia**
```
### Tense
Present Continuous Tense (Tindakan yang sedang terjadi saat ini)

### Pattern
Subject + am/is/are + Verb-ing + Object

### Explanation
Kalimat ini menggunakan Present Continuous Tense untuk menunjukkan tindakan
yang sedang terjadi saat ini. Bentuk kalimatnya adalah Subject + am/is/are + Verb-ing.
```
Ini **satu-satunya percobaan** di mana Explanation ditulis dalam Bahasa Indonesia.
<!-- slide -->
**✅ Sentence Structure — Baik**
```
### Breakdown
1. Now I am watching a comedy video.
2. and I am very entertained.
```
Memecah kalimat berdasarkan klausa (clause), menunjukkan pemahaman compound sentence.
````

---

## Akar Masalah yang Tersisa

### 1. Bahasa Inggris di Explanation (Masalah Dominan)

Dari 3 percobaan 7b, **2 dari 3 masih menggunakan Bahasa Inggris**. Ini masalah **paling kritis** karena target audience adalah pelajar Indonesia.

**Kenapa model "lupa"?**
- Prompt saat ini hanya menyebutkan `Semua bagian lainnya: WAJIB Bahasa Indonesia` — ini terlalu singkat
- Ketika RAG menyuntikkan referensi grammar (yang ditulis dalam Bahasa Indonesia+Inggris campuran), model bingung bahasa mana yang harus dipakai
- Model 7B masih sering "default" ke Bahasa Inggris untuk penjelasan teknis

**Solusi yang direkomendasikan:**
```
Tambahkan di prompt:
1. Contoh konkret Explanation dalam Bahasa Indonesia (few-shot)
2. Penegasan ulang di setiap section: "Tulis dalam Bahasa Indonesia"
3. Tambahkan "PERINGATAN: Jika kamu menulis Explanation dalam Bahasa Inggris, jawaban dianggap GAGAL"
```

### 2. Terjemahan "Berapa" yang Ambigu

Model konsisten salah menerjemahkan "Berapa tiket..." menjadi "How many..." karena:
- Tidak ada konteks tambahan (bisa harga atau jumlah)
- Model default ke interpretasi literal

**Solusi:** Tidak bisa diperbaiki dari prompt saja — ini ambiguitas bahasa Indonesia. Bisa ditambahkan instruksi:
```
"Jika ada ambiguitas makna, berikan 2 kemungkinan terjemahan dan jelaskan perbedaannya."
```

### 3. Catatan yang Menjawab Pertanyaan

Model masih memberikan saran praktis ("periksa ketersediaan tiket di stasiun") meskipun sudah dilarang. 

**Solusi:** Perkuat larangan + berikan contoh catatan yang **benar**:
```
Catatan yang BENAR: "Kata 'how many' digunakan untuk benda yang bisa dihitung (countable noun)"
Catatan yang SALAH: "Silakan cek jadwal kereta di stasiun terdekat" ← JANGAN SEPERTI INI
```

---

## Perbandingan Kualitas Overall

```mermaid
xychart-beta
    title "Skor Per Kategori (0-10)"
    x-axis ["Vocabulary", "Translation", "Grammar", "Explanation", "Structure", "Catatan"]
    y-axis "Skor" 0 --> 10
    bar [3, 5, 4, 3, 4, 2]
    bar [8, 6, 7, 4, 8, 5]
```

> [!NOTE]
> Bar pertama (lebih pendek) = qwen2.5:3b, Bar kedua (lebih tinggi) = qwen2.5:7b

---

## Rekomendasi Prioritas

| Prioritas | Aksi | Effort | Impact |
|-----------|------|--------|--------|
| 🔴 P0 | Perkuat constraint Bahasa Indonesia dengan few-shot examples di prompt | Rendah | Tinggi |
| 🔴 P0 | Tambahkan contoh negatif di prompt ("JANGAN menulis seperti ini: ...") | Rendah | Tinggi |
| 🟡 P1 | Instruksi eksplisit: "Analisis grammar dari kalimat HASIL TERJEMAHAN" | Rendah | Sedang |
| 🟡 P1 | Instruksi terjemahan ambigu: berikan 2 alternatif jika makna ganda | Rendah | Sedang |
| 🟢 P2 | Coba model `qwen2.5:14b` jika hardware cukup | Tinggi | Tinggi |
| 🟢 P2 | Materi referensi grammar 100% Bahasa Indonesia (hapus contoh English di knowledge base) | Sedang | Sedang |

> [!IMPORTANT]
> **Upgrade ke 7B sudah memberikan peningkatan signifikan** — terutama di Vocabulary dan Sentence Structure. Masalah tersisa **bisa diperbaiki lewat prompt engineering** tanpa perlu ganti model. Fokus utama: **paksa Bahasa Indonesia** dan **tambah few-shot examples**.
