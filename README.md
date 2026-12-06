# PacilQuest

## Soal Commands

### `!pqaddsoal` (Admin Only)
Menambahkan soal baru ke bank soal. Hanya bisa dipakai oleh user dengan permission `Administrator`. Pesan command otomatis dihapus agar jawaban tidak terlihat di chat.

Format:
```
!pqaddsoal <matkul> | <pertanyaan> | <jawaban>
```

Contoh:
```
!pqaddsoal SDA | Struktur data prinsip LIFO? | stack
```

### `!pqlistmatkul` (alias: `!pqmatkul`)
Menampilkan daftar matkul beserta jumlah soal yang tersedia.

## Scoring
Penilaian dihitung berdasarkan kecepatan menjawab (`src/scoring.py`):
- Jawaban benar: `500` poin dasar + bonus kecepatan hingga `+500` poin sesuai sisa waktu.
- Jawaban salah atau melewati batas waktu: `0` poin.

## Leaderboard

### `!pq leaderboard [matkul]` (alias: `!pq lb`)
Menampilkan top 10 skor pemain di server (keseluruhan atau per matkul tertentu). Data skor disimpan di `data/leaderboard.json` melalui `src/leaderboard.py`.
