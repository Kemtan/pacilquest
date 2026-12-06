import json
from pathlib import Path
import discord
from discord.ext import commands
import scoring

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "leaderboard.json"
MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}


def load_leaderboard():
    if not DATA_FILE.exists():
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        DATA_FILE.write_text("{}", encoding="utf-8")
        return {}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_leaderboard(data):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def tambah_poin(guild_id, user_id, poin, matkul=None):
    if poin <= 0:
        return

    data = load_leaderboard()
    gid = str(guild_id)
    uid = str(user_id)

    server = data.setdefault(gid, {"total": {}, "matkul": {}})
    server["total"][uid] = server["total"].get(uid, 0) + int(poin)

    if matkul and matkul.strip():
        nama = matkul.strip()
        for existing in server["matkul"]:
            if existing.lower() == nama.lower():
                nama = existing
                break
        bucket = server["matkul"].setdefault(nama, {})
        bucket[uid] = bucket.get(uid, 0) + int(poin)

    save_leaderboard(data)


def ambil_peringkat(guild_id, matkul=None, limit=10):
    data = load_leaderboard()
    server = data.get(str(guild_id))
    if not server:
        return (matkul.strip() if matkul else "Semua Matkul"), []

    if matkul and matkul.strip():
        target = matkul.strip().lower()
        for nama, skor in server.get("matkul", {}).items():
            if nama.lower() == target:
                return nama, scoring.urutkan_skor(skor)[:limit]
        return matkul.strip(), []

    return "Semua Matkul", scoring.urutkan_skor(server.get("total", {}))[:limit]


def setup(bot):
    # !pq leaderboard [matkul]
    @bot.command(aliases=["lb"])
    @commands.guild_only()
    async def leaderboard(ctx, *, matkul=None):
        label, ranking = ambil_peringkat(ctx.guild.id, matkul=matkul, limit=10)
        if not ranking:
            await ctx.send(f"Belum ada skor di leaderboard untuk **{label}**.")
            return

        lines = []
        for idx, (uid, poin) in enumerate(ranking, start=1):
            prefix = MEDALS.get(idx, f"{idx}.")
            lines.append(f"{prefix} <@{uid}> — **{poin} poin**")

        embed = discord.Embed(
            title=f"Leaderboard PacilQuest — {label}",
            description="\n".join(lines),
            color=discord.Color.gold(),
        )
        await ctx.send(embed=embed)
