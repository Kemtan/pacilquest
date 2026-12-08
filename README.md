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

## How to deploy
### 1. Discord Developer Portal Setup
1. Log in to the [Discord Developer Portal](https://discord.com/developers/applications).
2. Create or select your application.
3. Go to the **Bot** tab and copy your **Bot Token**.

### 2. Environment Setup
Copy the environment template and paste your token inside:

```bash
cp .env.example .env
```

Open `.env` and insert your token:
```env
DISCORD_TOKEN=your_token_here
```

### 3. Virtual Environment & Run

```bash
# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate

# Install requirements
pip install -r requirements.txt

# Start the bot
cd src/ && python main.py
```
