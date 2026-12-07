# PacilQuest

## Soal Commands

### `!pq addsoal` (Admin Only)
Menambahkan soal pilihan ganda (A-D) ke bank soal. Hanya bisa dipakai oleh user dengan permission `Administrator`. Pesan command otomatis dihapus agar jawaban tidak terlihat di chat.

Format:
```
!pq addsoal <matkul> | <pertanyaan> | <opsi A> | <opsi B> | <opsi C> | <opsi D> | <A/B/C/D>
```

Contoh:
```
!pq addsoal DDP | __("hello world!"), fungsi cetak? | print | echo | printf | cout | A
```

### `!pq listmatkul` (alias: `!pq matkul`)
Menampilkan daftar matkul beserta jumlah soal yang tersedia.

## Scoring
Penilaian dihitung berdasarkan kecepatan menjawab (`src/scoring.py`):
- Jawaban benar: `500` poin dasar + bonus kecepatan hingga `+500` poin sesuai sisa waktu.
- Jawaban salah atau melewati batas waktu: `0` poin.

## Leaderboard

### `!pq leaderboard [matkul]` (alias: `!pq lb`)
Menampilkan top 10 skor pemain di server (keseluruhan atau per matkul tertentu). Data skor disimpan di `data/leaderboard.json` melalui `src/leaderboard.py`.

## Timer
Pengatur waktu tiap ronde kuis ada di `src/timer.py`:
- `RoundTimer` mencatat waktu jawab pemain, sisa waktu, dan countdown otomatis Discord (`<t:...:R>`).
- `tunggu_selesai` menunggu sampai semua pemain menjawab atau waktu ronde habis.
