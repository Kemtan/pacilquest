import asyncio
from typing import Optional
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


class SoalModal(discord.ui.Modal):
    """Form pop-up untuk menambah soal. Matkul/paket/nomor dikirim dari slash command."""

    def __init__(self, matkul: str, paket: str, nomor: Optional[int]):
        super().__init__(title=f"Soal: {matkul} › {paket}"[:45])
        self.matkul = matkul
        self.paket = paket
        self.nomor = nomor

        self.pertanyaan = discord.ui.TextInput(
            label="Pertanyaan",
            style=discord.TextStyle.paragraph,
            max_length=1500,
            placeholder="Fungsi untuk mencetak di Python?",
        )
        self.opsi = discord.ui.TextInput(
            label="Opsi A-D (satu per baris)",
            style=discord.TextStyle.paragraph,
            max_length=800,
            placeholder="print\necho\nprintf\ncout",
        )
        self.jawaban = discord.ui.TextInput(
            label="Kunci jawaban (A/B/C/D)",
            min_length=1,
            max_length=1,
            placeholder="A",
        )
        for item in (self.pertanyaan, self.opsi, self.jawaban):
            self.add_item(item)

    async def on_submit(self, interaction: discord.Interaction):
        baris = [b.strip() for b in self.opsi.value.splitlines() if b.strip()]
        if len(baris) != 4:
            await interaction.response.send_message(
                f"❌ Harus ada tepat 4 opsi (satu per baris), kamu mengisi {len(baris)}.",
                ephemeral=True,
            )
            return

        opsi = dict(zip("ABCD", baris))
        _, msg = await _simpan_soal(
            self.matkul, self.paket, self.nomor,
            self.pertanyaan.value, opsi, self.jawaban.value, interaction.user,
        )
        await interaction.response.send_message(msg, ephemeral=True)

    async def on_error(self, interaction: discord.Interaction, error: Exception):
        msg = "❌ Terjadi kesalahan saat menyimpan soal."
        if interaction.response.is_done():
            await interaction.followup.send(msg, ephemeral=True)
        else:
            await interaction.response.send_message(msg, ephemeral=True)


def setup(bot):
    # /addsoal -> pilih matkul/paket (autocomplete), lalu isi soal lewat form pop-up
    @bot.tree.command(
        name="addsoal",
        description="Tambah soal baru ke bank soal (form pop-up).",
    )
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(
        matkul="Nama mata kuliah (misal: DDP)",
        paket="Nama paket soal (misal: UAS 2023)",
        nomor="Nomor soal (kosongkan untuk otomatis nomor berikutnya)",
    )
    async def addsoal_slash(
        interaction: discord.Interaction,
        matkul: str,
        paket: str,
        nomor: Optional[app_commands.Range[int, 1]] = None,
    ):
        if not matkul.strip() or not paket.strip():
            await interaction.response.send_message(
                "❌ Matkul dan paket tidak boleh kosong.", ephemeral=True
            )
            return
        await interaction.response.send_modal(SoalModal(matkul.strip(), paket.strip(), nomor))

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