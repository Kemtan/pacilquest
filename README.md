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
