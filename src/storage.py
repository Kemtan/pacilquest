import random
import sqlite3
from pathlib import Path

DB_FILE = Path(__file__).resolve().parent.parent / "data" / "pacilquest.db"

STARTER_SOAL = [
    # DDP1 (Quiz 07)
    ("DDP1", "Which expression evaluates to an empty set in Python?", "{ }", "set()", "{2} & {2, 3}", "{3} - {2}", "B"),
    ("DDP1", "Recursion that goes too deep can cause computer memory to run out. This situation is caused by...", "stack underflow", "index out of range", "memory allocation failure", "stack overflow", "D"),
    ("DDP1", "Which type is immutable in Python?", "str", "list", "set", "dict", "A"),
    ("DDP1", "Fill in the missing part so that type({}) == ... is True:", "set", "'dict'", "'set'", "dict", "D"),
    ("DDP1", "The type of (3,) in Python is...", "list", "int", "float", "tuple", "D"),
    # Kalkulus (Kuis 1 & Kuis 3)
    ("Kalkulus", "Hitung nilai lim (x->0) (cos(6x) - 1) / (x * tan(3x)):", "-3", "-6", "6", "0", "B"),
    ("Kalkulus", "Pada bukti formal lim (x->4) (1/2 x + 3) = 5, pilihan delta yang tepat untuk setiap epsilon > 0 adalah:", "delta = epsilon / 2", "delta = epsilon", "delta = 2 * epsilon", "delta = 4 * epsilon", "C"),
    ("Kalkulus", "Diketahui f(x) = 1/(x+2) untuk x > -2 dan f(x) = 0 untuk x <= -2. Jenis diskontinuitas di x = -2 adalah:", "Removable", "Nonremovable", "Kontinu", "Kontinu kanan", "B"),
    ("Kalkulus", "Diketahui y = 1 / (1 + x). Pola umum turunan ke-n (d^n y / dx^n) adalah:", "(-1)^n * n! * (1 + x)^(-(n+1))", "n! * (1 + x)^(-n)", "(-1)^(n+1) * n! * (1 + x)^(-n)", "(-1)^n * (n+1)! * (1 + x)^(-n)", "A"),
    ("Kalkulus", "Diketahui g(x) = 2x^2 - 7x, h(x) = f(g(x)), k(x) = g(f(x)). Jika h'(3) = 15 dan k'(-3) = 27, nilai f(-3) adalah:", "3", "4", "5", "9", "B"),
    # Matdis (Post-Class Quiz 01)
    ("Matdis", "Manakah kalimat berikut yang merupakan proposisi?", "x^2 = x + 1", "Silakan pilih satu mahasiswa sebagai ketua kelas.", "Apakah Anda suka menonton sepakbola?", "Jumlah mahasiswa di kelas MD 1 A adalah 70 orang.", "D"),
    ("Matdis", 'Negasi yang tepat dari proposisi "Budi lebih tinggi dari Iwan." adalah:', "Budi lebih pendek dari Iwan.", "Budi sama tinggi dengan Iwan.", "Budi TIDAK lebih tinggi dari Iwan.", "Iwan lebih pendek dari Budi.", "C"),
    ("Matdis", 'Misal p: Ada kuis MD 1, q: Ada deadline DDP 1. FLP dari "Ada kuis MD 1 atau deadline DDP 1, namun tidak keduanya":', "p ∧ q", "p ∨ q", "p ⊕ q", "p → q", "C"),
    ("Matdis", 'Misal p: nilai UAS >= 85, r: meraih nilai A. FLP dari "Salah satu syarat perlu meraih nilai A adalah nilai UAS >= 85":', "p → r", "r → p", "p ↔ r", "¬p → r", "B"),
    ("Matdis", "Formula Logika Proposisi (p → q) ∨ (p → r) ekivalen dengan:", "p → (q ∨ r)", "p → (q ∧ r)", "(p ∨ q) → r", "p ∧ (q ∨ r)", "A"),
    # PSD (Quiz 1)
    ("PSD", "Berapa banyak nilai yang dapat direpresentasikan menggunakan 8-digit binary?", "512", "1024", "256", "2048", "C"),
    ("PSD", "Hasil dari 16_16 + 30_8 dalam basis desimal (basis 10) adalah:", "46", "44", "52", "38", "A"),
    ("PSD", "Hasil penjumlahan bilangan heksadesimal 12C_16 + 25_16 adalah:", "141_16", "151_16", "14B_16", "15B_16", "B"),
    ("PSD", "Berapakah bobot dari angka 7 dalam bilangan oktal (267)_8?", "8", "0", "7", "1", "D"),
    ("PSD", "Hasil konversi bilangan desimal (1930)_10 ke heksadesimal adalah:", "78A", "79A", "78B", "68A", "A"),
]


def _connect():
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS soal (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                matkul TEXT NOT NULL,
                pertanyaan TEXT NOT NULL,
                opsi_a TEXT NOT NULL,
                opsi_b TEXT NOT NULL,
                opsi_c TEXT NOT NULL,
                opsi_d TEXT NOT NULL,
                jawaban TEXT NOT NULL,
                added_by INTEGER
            )
            """
        )
        count = conn.execute("SELECT COUNT(*) FROM soal").fetchone()[0]
        if count == 0:
            conn.executemany(
                """
                INSERT INTO soal (matkul, pertanyaan, opsi_a, opsi_b, opsi_c, opsi_d, jawaban)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                STARTER_SOAL,
            )


def _row_to_dict(row):
    return {
        "id": row["id"],
        "matkul": row["matkul"],
        "pertanyaan": row["pertanyaan"],
        "opsi": {
            "A": row["opsi_a"],
            "B": row["opsi_b"],
            "C": row["opsi_c"],
            "D": row["opsi_d"],
        },
        "jawaban": row["jawaban"],
        "added_by": row["added_by"],
    }


def add_soal(matkul, pertanyaan, opsi, jawaban, added_by=None):
    init_db()
    matkul_clean = matkul.strip()
    with _connect() as conn:
        existing = conn.execute(
            "SELECT matkul FROM soal WHERE LOWER(matkul) = LOWER(?) LIMIT 1",
            (matkul_clean,),
        ).fetchone()
        if existing:
            matkul_clean = existing["matkul"]

        cur = conn.execute(
            """
            INSERT INTO soal (matkul, pertanyaan, opsi_a, opsi_b, opsi_c, opsi_d, jawaban, added_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                matkul_clean,
                pertanyaan.strip(),
                opsi["A"].strip(),
                opsi["B"].strip(),
                opsi["C"].strip(),
                opsi["D"].strip(),
                jawaban.strip().upper(),
                added_by,
            ),
        )
        row = conn.execute("SELECT * FROM soal WHERE id = ?", (cur.lastrowid,)).fetchone()
        return _row_to_dict(row)


def get_random_soal(matkul=None, exclude_ids=None):
    init_db()
    with _connect() as conn:
        if matkul and matkul.strip():
            rows = conn.execute(
                "SELECT * FROM soal WHERE LOWER(matkul) = LOWER(?)",
                (matkul.strip(),),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM soal").fetchall()

    if not rows:
        return None

    if exclude_ids:
        belum_dipakai = [r for r in rows if r["id"] not in exclude_ids]
        if belum_dipakai:
            rows = belum_dipakai

    return _row_to_dict(random.choice(rows))


def list_matkul():
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            "SELECT matkul, COUNT(*) AS total FROM soal GROUP BY matkul ORDER BY matkul"
        ).fetchall()
    return {row["matkul"]: row["total"] for row in rows}
