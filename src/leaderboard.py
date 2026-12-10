import asyncio
from typing import Optional
import discord
from discord import app_commands
from discord.ext import commands
import db
import utils

MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}


def tambah_poin(guild_id, user_id, poin, matkul=None):
    db.tambah_poin(guild_id, user_id, poin, matkul=matkul)


def ambil_peringkat(guild_id, matkul=None, limit=10):
    return db.ambil_peringkat(guild_id, matkul=matkul, limit=limit)


def setup(bot):
    # !pq leaderboard [matkul]
    @bot.hybrid_command(aliases=["lb"], description="Lihat leaderboard PacilQuest.")
    @commands.guild_only()
    @app_commands.describe(matkul="Nama mata kuliah (kosongkan untuk semua matkul)")
    async def leaderboard(ctx, *, matkul: Optional[str] = None):
        label, ranking = await asyncio.to_thread(
            ambil_peringkat, ctx.guild.id, matkul=matkul, limit=10
        )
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

    leaderboard.autocomplete("matkul")(utils.matkul_autocomplete)
