import asyncio
import discord
from discord.ext import commands
import db

VALID_ANSWERS = {"A", "B", "C", "D"}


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

        if not matkul or not paket or not pertanyaan or any(not v for v in opsi.values()):
            await ctx.send("Matkul, paket, pertanyaan, dan semua opsi A-D tidak boleh kosong.")
            return

        if nomor_raw == "" or nomor_raw.lower() == "auto":
            nomor = None
        else:
            try:
                nomor = int(nomor_raw)
            except ValueError:
                nomor = 0
            if nomor < 1:
                await ctx.send("Nomor harus angka positif (atau kosong/`auto`).")
                return

        if jawaban not in VALID_ANSWERS:
            await ctx.send("Kunci jawaban harus salah satu dari A, B, C, atau D.")
            return

        # hapus pesan admin biar jawaban tidak bocor di chat
        try:
            await ctx.message.delete()
        except (discord.Forbidden, discord.NotFound):
            pass

        try:
            baru = await asyncio.to_thread(
                db.addsoal, matkul, paket, nomor, pertanyaan, opsi, jawaban, ctx.author.id
            )
        except ValueError as e:
            await ctx.send(f"❌ {e}")
            return

        await ctx.send(
            f"✅ Soal **#{baru['id']}** ditambahkan: **{baru['matkul']}** › "
            f"**{baru['paket']}** › no {baru['nomor']} oleh {ctx.author.mention}."
        )

    # !pq tree
    @bot.command(aliases=["tree", "listsoal"])
    async def soaltree(ctx):
        tree = await asyncio.to_thread(db.list_tree)
        if not tree:
            await ctx.send("Belum ada soal di bank soal.")
            return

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

        embed = discord.Embed(
            title="Bank Soal",
            description=text,
            color=discord.Color.blurple(),
        )
        await ctx.send(embed=embed)