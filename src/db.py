from pathlib import Path
import sqlite3
from contextlib import closing

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "pq.db"


def _connect():
    db_path_str = str(DB_PATH)
    if db_path_str != ":memory:" and not db_path_str.startswith("file:"):
        Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")  # off by default in SQLite, needed for CASCADE
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init():
    with closing(_connect()) as conn, conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS matkul (
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                nama  TEXT NOT NULL UNIQUE COLLATE NOCASE
            );

            CREATE TABLE IF NOT EXISTS paket (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                matkul_id  INTEGER NOT NULL REFERENCES matkul(id) ON DELETE CASCADE,
                nama       TEXT NOT NULL COLLATE NOCASE,
                UNIQUE (matkul_id, nama)
            );

            CREATE TABLE IF NOT EXISTS soal (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                paket_id    INTEGER NOT NULL REFERENCES paket(id) ON DELETE CASCADE,
                nomor       INTEGER NOT NULL,
                pertanyaan  TEXT NOT NULL,
                opsi_a      TEXT NOT NULL,
                opsi_b      TEXT NOT NULL,
                opsi_c      TEXT NOT NULL,
                opsi_d      TEXT NOT NULL,
                jawaban     TEXT NOT NULL CHECK (jawaban IN ('A','B','C','D')),
                added_by    INTEGER,
                created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (paket_id, nomor)
            );

            CREATE INDEX IF NOT EXISTS idx_paket_matkul ON paket(matkul_id);

            CREATE TABLE IF NOT EXISTS leaderboard_total (
                guild_id  TEXT NOT NULL,
                user_id   TEXT NOT NULL,
                poin      INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (guild_id, user_id)
            );

            CREATE TABLE IF NOT EXISTS leaderboard_matkul (
                guild_id  TEXT NOT NULL,
                user_id   TEXT NOT NULL,
                matkul    TEXT NOT NULL COLLATE NOCASE,
                poin      INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (guild_id, user_id, matkul)
            );

            CREATE INDEX IF NOT EXISTS idx_lb_total_rank
                ON leaderboard_total(guild_id, poin DESC);
            CREATE INDEX IF NOT EXISTS idx_lb_matkul_rank
                ON leaderboard_matkul(guild_id, matkul, poin DESC);
            """
        )


def addsoal(matkul, paket, nomor, pertanyaan, opsi, jawaban, added_by=None):
    """Tambah soal. matkul & paket dibuat otomatis kalau belum ada.

    nomor=None -> otomatis MAX(nomor)+1 di paket itu.
    Raise ValueError kalau nomor sudah dipakai.
    """
    with closing(_connect()) as conn, conn:
        conn.execute("INSERT OR IGNORE INTO matkul (nama) VALUES (?)", (matkul,))
        m = conn.execute(
            "SELECT id, nama FROM matkul WHERE nama = ?", (matkul,)
        ).fetchone()

        conn.execute(
            "INSERT OR IGNORE INTO paket (matkul_id, nama) VALUES (?, ?)",
            (m["id"], paket),
        )
        p = conn.execute(
            "SELECT id, nama FROM paket WHERE matkul_id = ? AND nama = ?",
            (m["id"], paket),
        ).fetchone()

        if nomor is None:
            nomor = conn.execute(
                "SELECT COALESCE(MAX(nomor), 0) + 1 FROM soal WHERE paket_id = ?",
                (p["id"],),
            ).fetchone()[0]

        try:
            cur = conn.execute(
                """
                INSERT INTO soal
                    (paket_id, nomor, pertanyaan, opsi_a, opsi_b, opsi_c, opsi_d, jawaban, added_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    p["id"], nomor, pertanyaan,
                    opsi["A"], opsi["B"], opsi["C"], opsi["D"],
                    jawaban, added_by,
                ),
            )
        except sqlite3.IntegrityError:
            # exception keluar dari `with conn` -> rollback, matkul/paket baru ikut batal
            raise ValueError(f"Nomor {nomor} sudah ada di {m['nama']} / {p['nama']}.")

        return {
            "id": cur.lastrowid,
            "matkul": m["nama"],
            "paket": p["nama"],
            "nomor": nomor,
        }


def list_matkul():
    """{nama_matkul: jumlah_soal}"""
    with closing(_connect()) as conn:
        rows = conn.execute(
            """
            SELECT m.nama AS nama, COUNT(s.id) AS jumlah
            FROM matkul m
            LEFT JOIN paket p ON p.matkul_id = m.id
            LEFT JOIN soal s ON s.paket_id = p.id
            GROUP BY m.id
            """
        ).fetchall()
        return {r["nama"]: r["jumlah"] for r in rows}


def list_tree():
    """{matkul: {paket: [nomor, ...]}} -- tampilan ala folder."""
    with closing(_connect()) as conn:
        rows = conn.execute(
            """
            SELECT m.nama AS matkul, p.nama AS paket, s.nomor AS nomor
            FROM soal s
            JOIN paket p ON p.id = s.paket_id
            JOIN matkul m ON m.id = p.matkul_id
            ORDER BY m.nama, p.nama, s.nomor
            """
        ).fetchall()

    tree = {}
    for r in rows:
        tree.setdefault(r["matkul"], {}).setdefault(r["paket"], []).append(r["nomor"])
    return tree


def get_soal(matkul, paket=None):
    """Ambil soal untuk kuis. paket=None -> semua paket di matkul itu."""
    query = """
        SELECT s.id, m.nama AS matkul, p.nama AS paket, s.nomor, s.pertanyaan,
               s.opsi_a, s.opsi_b, s.opsi_c, s.opsi_d, s.jawaban
        FROM soal s
        JOIN paket p ON p.id = s.paket_id
        JOIN matkul m ON m.id = p.matkul_id
        WHERE m.nama = ?
    """
    params = [matkul]
    if paket is not None:
        query += " AND p.nama = ?"
        params.append(paket)
    query += " ORDER BY p.nama, s.nomor"

    with closing(_connect()) as conn:
        return [dict(r) for r in conn.execute(query, params).fetchall()]


def _run_with_init(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except sqlite3.OperationalError as e:
        if "no such table" not in str(e).lower():
            raise
        init()
        return fn(*args, **kwargs)


def _tambah_poin(guild_id, user_id, poin, matkul=None):
    gid = str(guild_id)
    uid = str(user_id)
    poin_int = int(poin)

    with closing(_connect()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            """
            INSERT INTO leaderboard_total (guild_id, user_id, poin)
            VALUES (?, ?, ?)
            ON CONFLICT(guild_id, user_id) DO UPDATE SET poin = poin + excluded.poin
            """,
            (gid, uid, poin_int),
        )

        if matkul and matkul.strip():
            nama = matkul.strip()
            existing = conn.execute(
                "SELECT matkul FROM leaderboard_matkul WHERE guild_id = ? AND matkul = ? LIMIT 1",
                (gid, nama),
            ).fetchone()
            if existing:
                nama = existing["matkul"]

            conn.execute(
                """
                INSERT INTO leaderboard_matkul (guild_id, user_id, matkul, poin)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(guild_id, user_id, matkul) DO UPDATE SET poin = poin + excluded.poin
                """,
                (gid, uid, nama, poin_int),
            )


def tambah_poin(guild_id, user_id, poin, matkul=None):
    """Tambahkan poin leaderboard untuk guild/user (dan matkul jika diisi)."""
    if poin <= 0:
        return
    _run_with_init(_tambah_poin, guild_id, user_id, poin, matkul=matkul)


def _ambil_peringkat(guild_id, matkul=None, limit=10):
    gid = str(guild_id)

    with closing(_connect()) as conn:
        if matkul and matkul.strip():
            target = matkul.strip()
            rows = conn.execute(
                """
                SELECT user_id, poin, matkul
                FROM leaderboard_matkul
                WHERE guild_id = ? AND matkul = ?
                ORDER BY poin DESC, user_id ASC
                LIMIT ?
                """,
                (gid, target, limit),
            ).fetchall()
            if not rows:
                return target, []
            return rows[0]["matkul"], [(r["user_id"], r["poin"]) for r in rows]

        rows = conn.execute(
            """
            SELECT user_id, poin
            FROM leaderboard_total
            WHERE guild_id = ?
            ORDER BY poin DESC, user_id ASC
            LIMIT ?
            """,
            (gid, limit),
        ).fetchall()
        return "Semua Matkul", [(r["user_id"], r["poin"]) for r in rows]


def ambil_peringkat(guild_id, matkul=None, limit=10):
    """Ambil (label, [(user_id, poin), ...]) terurut dari skor tertinggi."""
    return _run_with_init(_ambil_peringkat, guild_id, matkul=matkul, limit=limit)