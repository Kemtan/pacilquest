import asyncio
from typing import Literal, Optional
import discord
from discord import app_commands
from discord.ext import commands
import db
import utils

VALID_ANSWERS = {"A", "B", "C", "D"}


async def _simpan_soal(matkul, paket, nomor, pertanyaan, opsi, jawaban, author):
    """Validasi dan simpan soal ke database. Mengembalikan (ok, pesan)."""
    matkul = matkul.strip()
    paket = paket.strip()
    pertanyaan = pertanyaan.strip()
    opsi = {k: v.strip() for k, v in opsi.items()}
    jawaban = jawaban.strip().upper()

    if not matkul or not paket or not pertanyaan or any(not v for v in opsi.values()):
        return False, "Matkul, paket, pertanyaan, dan semua opsi A-D tidak boleh kosong."

    if nomor is not None and nomor < 1:
        return False, "Nomor harus angka positif (atau kosong/`auto`)."

    if jawaban not in VALID_ANSWERS:
        return False, "Kunci jawaban harus salah satu dari A, B, C, atau D."

    try:
        baru = await asyncio.to_thread(
            db.addsoal, matkul, paket, nomor, pertanyaan, opsi, jawaban, author.id
        )
    except ValueError as e:
        return False, f"❌ {e}"

    return True, (
        f"✅ Soal **#{baru['id']}** ditambahkan: **{baru['matkul']}** › "
        f"**{baru['paket']}** › no {baru['nomor']} oleh {author.mention}."
    )


async def _build_soaltree_embed():
    tree = await asyncio.to_thread(db.list_tree)
    if not tree:
        return None

    blocks = []
    for matkul, pakets in sorted(tree.items()):
        lines = [f"**{matkul}**"]
        for paket, nomors in sorted(pakets.items()):
            daftar = ", ".join(str(n) for n in nomors)
            lines.append(f"└ {paket} ({len(nomors)} soal: no {daftar})")
        blocks.append("\n".join(lines))

    text = "\n\n".join(blocks)
    if len(text) > 4000:
        text = text[:3990] + "\n..."

    return discord.Embed(
        title="Bank Soal",
        description=text,
        color=discord.Color.blurple(),
    )


def setup(bot):
    # !pq addsoal <matkul> | <paket> | <nomor> | <pertanyaan> | <A> | <B> | <C> | <D> | <A/B/C/D>
    # <nomor> boleh dikosongkan atau "auto" -> otomatis nomor berikutnya
    @bot.command()
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def addsoal(ctx, *, args=None):
        if not args or args.count("|") != 8:
            await ctx.send(
                "Format salah. Pakai:\n"
                "`!pq addsoal <matkul> | <paket> | <nomor> | <pertanyaan> | <opsi A> | <opsi B> | <opsi C> | <opsi D> | <A/B/C/D>`\n"
                "Contoh: `!pq addsoal DDP | UAS 2023 | 1 | Fungsi untuk mencetak di Python? | print | echo | printf | cout | A`\n"
                "Nomor boleh dikosongkan (atau `auto`) untuk nomor otomatis."
            )
            return

        parts = [p.strip() for p in args.split("|")]
        matkul, paket, nomor_raw, pertanyaan = parts[0], parts[1], parts[2], parts[3]
        opsi = {"A": parts[4], "B": parts[5], "C": parts[6], "D": parts[7]}
        jawaban = parts[8].upper()

        if nomor_raw == "" or nomor_raw.lower() == "auto":
            nomor = None
        else:
            try:
                nomor = int(nomor_raw)
            except ValueError:
                nomor = 0

        # hapus pesan admin biar jawaban tidak bocor di chat
        try:
            await ctx.message.delete()
        except (discord.Forbidden, discord.NotFound):
            pass

        _, msg = await _simpan_soal(
            matkul, paket, nomor, pertanyaan, opsi, jawaban, ctx.author
        )
        await ctx.send(msg)

    @bot.tree.command(name="addsoal", description="Tambah soal baru ke bank soal.")
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(
        matkul="Nama mata kuliah (misal: DDP)",
        paket="Nama paket soal (misal: UAS 2023)",
        pertanyaan="Teks pertanyaan",
        opsi_a="Pilihan A",
        opsi_b="Pilihan B",
        opsi_c="Pilihan C",
        opsi_d="Pilihan D",
        jawaban="Kunci jawaban benar (A/B/C/D)",
        nomor="Nomor soal (kosongkan untuk otomatis nomor berikutnya)",
    )
    async def addsoal_slash(
        interaction: discord.Interaction,
        matkul: str,
        paket: str,
        pertanyaan: str,
        opsi_a: str,
        opsi_b: str,
        opsi_c: str,
        opsi_d: str,
        jawaban: Literal["A", "B", "C", "D"],
        nomor: Optional[app_commands.Range[int, 1]] = None,
    ):
        opsi = {"A": opsi_a, "B": opsi_b, "C": opsi_c, "D": opsi_d}
        _, msg = await _simpan_soal(
            matkul, paket, nomor, pertanyaan, opsi, jawaban, interaction.user
        )
        await interaction.response.send_message(msg, ephemeral=True)

    addsoal_slash.autocomplete("matkul")(utils.matkul_autocomplete)
    addsoal_slash.autocomplete("paket")(utils.make_paket_autocomplete(include_all=False))

    # !pq tree
    @bot.hybrid_command(
        aliases=["tree", "listsoal"],
        description="Lihat daftar mata kuliah dan paket soal.",
    )
    async def soaltree(ctx):
        embed = await _build_soaltree_embed()
        if embed is None:
            await ctx.send("Belum ada soal di bank soal.")
            return
        await ctx.send(embed=embed)

    @bot.tree.command(name="tree", description="Lihat daftar mata kuliah dan paket soal.")
    async def tree_slash(interaction: discord.Interaction):
        embed = await _build_soaltree_embed()
        if embed is None:
            await interaction.response.send_message("Belum ada soal di bank soal.")
            return
        await interaction.response.send_message(embed=embed)