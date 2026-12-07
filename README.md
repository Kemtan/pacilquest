# PacilQuest

**PacilQuest** merupakan bot kuis berbasis Discord yang dirancang untuk membantu mahasiswa belajar dan berlatih melalui soal-soal pilihan ganda. Bot ini menyediakan bank soal yang dikelompokkan berdasarkan mata kuliah, sistem penilaian berdasarkan kecepatan menjawab, serta papan peringkat untuk melihat pencapaian pemain.

## Gambaran Umum

PacilQuest dikembangkan sebagai sarana pembelajaran interaktif yang dapat digunakan langsung melalui server Discord. Pengguna dapat mengakses soal berdasarkan mata kuliah, sementara administrator dapat menambahkan soal baru untuk memperkaya bank soal.

Project ini menggunakan Python sebagai bahasa pemrograman utama, SQLite untuk menyimpan bank soal, dan JSON untuk menyimpan data leaderboard.

## Fitur

### 1. Pengelolaan Bank Soal

Administrator dapat menambahkan soal pilihan ganda (A-D) ke dalam bank soal menggunakan command `!pq addsoal`.

- Soal dikelompokkan berdasarkan mata kuliah.
- Setiap soal memiliki empat pilihan jawaban dan satu kunci jawaban.
- Command hanya dapat digunakan oleh pengguna dengan izin Administrator.
- Pesan command akan otomatis dihapus untuk mencegah kunci jawaban terlihat oleh pengguna lain.

**Format penggunaan:**

```text
!pq addsoal <matkul> | <pertanyaan> | <opsi A> | <opsi B> | <opsi C> | <opsi D> | <A/B/C/D>
```

**Contoh:**

```text
!pq addsoal DDP | Fungsi untuk mencetak teks di Python? | print | echo | printf | cout | A
```

### 2. Daftar Mata Kuliah

Pengguna dapat melihat daftar mata kuliah beserta jumlah soal yang tersedia di dalam bank soal.

**Command:**
- `!pq listmatkul`
- `!pq matkul` (alias)

Bank soal juga dilengkapi dengan 20 soal awal yang mencakup mata kuliah DDP1, Kalkulus, Matdis, dan PSD.

### 3. Sistem Penilaian

PacilQuest menggunakan sistem penilaian berdasarkan kecepatan menjawab yang diimplementasikan dalam `src/scoring.py`.

- Jawaban benar memperoleh 500 poin dasar.
- Bonus kecepatan diberikan hingga 500 poin tambahan.
- Jawaban salah atau waktu menjawab yang melewati batas mendapatkan 0 poin.

Semakin cepat pemain menjawab dengan benar, semakin besar poin yang dapat diperoleh.

### 4. Leaderboard

Leaderboard menampilkan 10 pemain dengan skor tertinggi dalam satu server Discord. Pengguna dapat melihat peringkat secara keseluruhan maupun berdasarkan mata kuliah tertentu.

**Command:**
- `!pq leaderboard`
- `!pq leaderboard [matkul]`
- `!pq lb` (alias)

Data leaderboard disimpan dalam `data/leaderboard.json`.

### 5. Pengatur Waktu

Modul `src/timer.py` menyediakan fungsi pengatur waktu untuk ronde kuis, meliputi:

- Pencatatan waktu yang telah berjalan.
- Perhitungan sisa waktu.
- Countdown otomatis menggunakan timestamp Discord.
- Fungsi asinkron untuk menunggu respons pemain atau hingga waktu ronde habis.

Durasi default setiap ronde adalah 15 detik.

## Struktur Project

```text
pacilquest/
├── data/
│   ├── pacilquest.db
│   └── leaderboard.json
├── src/
│   ├── config.py
│   ├── leaderboard.py
│   ├── main.py
│   ├── scoring.py
│   ├── soal.py
│   ├── storage.py
│   ├── timer.py
│   └── utils.py
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

### Penjelasan Modul

| File | Fungsi |
|---|---|
| `main.py` | Menginisialisasi bot Discord dan menghubungkan seluruh modul. |
| `config.py` | Memuat konfigurasi dan token bot dari environment variable. |
| `soal.py` | Mengelola command yang berkaitan dengan soal. |
| `storage.py` | Mengelola penyimpanan bank soal menggunakan SQLite. |
| `scoring.py` | Menghitung poin dan bonus kecepatan pemain. |
| `leaderboard.py` | Mengelola dan menampilkan papan peringkat. |
| `timer.py` | Menyediakan fungsi pengatur waktu ronde kuis. |
| `utils.py` | Menyediakan command dan fungsi utilitas bot. |

## Teknologi yang Digunakan

- **Python** — Bahasa pemrograman utama.
- **discord.py** — Library untuk pengembangan bot Discord.
- **SQLite** — Database untuk menyimpan bank soal.
- **JSON** — Format penyimpanan data leaderboard.
- **python-dotenv** — Mengelola environment variable.

## Cara Menjalankan Project

### 1. Persiapan Discord Developer Portal

1. Buka [Discord Developer Portal](https://discord.com/developers/applications).
2. Buat atau pilih aplikasi PacilQuest yang sudah tersedia.
3. Masuk ke menu **Bot**.
4. Dapatkan token bot Discord.
5. Aktifkan **Message Content Intent** pada pengaturan bot.

### 2. Clone Repository

```bash
git clone https://github.com/Kemtan/pacilquest.git
cd pacilquest
```

### 3. Konfigurasi Environment

Salin file template environment:

```bash
cp .env.example .env
```

Buka file `.env`, kemudian masukkan token bot Discord:

```env
DISCORD_TOKEN=your_token_here
```

**Jangan membagikan token bot atau mengunggah file `.env` ke repository publik.**

### 4. Membuat Virtual Environment dan Menginstal Dependencies

Buat virtual environment:

```bash
python3 -m venv .venv
```

Aktifkan virtual environment:

```bash
source .venv/bin/activate
```

Instal seluruh dependencies:

```bash
pip install -r requirements.txt
```

### 5. Menjalankan Bot

```bash
cd src
python3 main.py
```

Jika konfigurasi berhasil, bot akan terhubung ke Discord.

## Sistem Penyimpanan Data

PacilQuest menggunakan dua sistem penyimpanan yang berbeda:

- **SQLite (`data/pacilquest.db`)** digunakan untuk menyimpan data soal, pilihan jawaban, dan kunci jawaban.
- **JSON (`data/leaderboard.json`)** digunakan untuk menyimpan skor pemain, baik secara keseluruhan maupun berdasarkan mata kuliah.

Database akan dibuat secara otomatis ketika fungsi inisialisasi dijalankan.

## Pengembangan Selanjutnya

Beberapa pengembangan yang direncanakan untuk meningkatkan pengalaman pengguna PacilQuest:

- **Alur Kuis yang Lebih Praktis** — Soal langsung ditampilkan ketika ronde kuis dimulai tanpa perlu menekan tombol tambahan.
- **Hasil Jawaban Tersembunyi** — Jawaban dan hasil masing-masing pemain tidak ditampilkan secara terbuka kepada peserta lain.
- **Impor Soal Massal** — Memungkinkan administrator menambahkan banyak soal sekaligus.
- **Impor Soal melalui GUI** — Menyediakan antarmuka visual untuk menambahkan dan mengelola soal.
- **Slash Command** — Mendukung penggunaan slash command Discord dengan fitur autocomplete agar interaksi lebih mudah.