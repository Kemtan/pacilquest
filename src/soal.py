import discord
from discord.ext import commands
import storage

VALID_ANSWERS = {"A", "B", "C", "D"}


def setup(bot):
    # !pq addsoal <matkul> | <pertanyaan> | <opsi A> | <opsi B> | <opsi C> | <opsi D> | <A/B/C/D>
    @bot.command()
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def addsoal(ctx, *, args=None):
        if not args or args.count("|") != 6:
            await ctx.send(
                "Format salah. Pakai:\n"
                "`!pq addsoal <matkul> | <pertanyaan> | <opsi A> | <opsi B> | <opsi C> | <opsi D> | <A/B/C/D>`\n"
                "Contoh: `!pq addsoal DDP | __(\"hello world!\"), fungsi cetak? | print | echo | printf | cout | A`"
            )
            return

        parts = [p.strip() for p in args.split("|")]
        matkul, pertanyaan = parts[0], parts[1]
        opsi = {
            "A": parts[2],
            "B": parts[3],
            "C": parts[4],
            "D": parts[5],
        }
        jawaban = parts[6].upper()

        if not matkul or not pertanyaan or any(not v for v in opsi.values()):
            await ctx.send("Matkul, pertanyaan, dan semua opsi A-D tidak boleh kosong.")
            return

        if jawaban not in VALID_ANSWERS:
            await ctx.send("Kunci jawaban harus salah satu dari A, B, C, atau D.")
            return

        # hapus pesan admin biar jawaban tidak bocor di chat
        try:
            await ctx.message.delete()
        except (discord.Forbidden, discord.NotFound):
            pass

        baru = storage.add_soal(matkul, pertanyaan, opsi, jawaban, added_by=ctx.author.id)
        await ctx.send(
            f"✅ Soal **#{baru['id']}** ditambahkan ke matkul **{baru['matkul']}** "
            f"oleh {ctx.author.mention}."
        )

    # !pq listmatkul
    @bot.command(aliases=["matkul"])
    async def listmatkul(ctx):
        counts = storage.list_matkul()
        if not counts:
            await ctx.send("Belum ada soal di bank soal.")
            return

        lines = [f"- **{nama}** ({jumlah} soal)" for nama, jumlah in sorted(counts.items())]
        embed = discord.Embed(
            title="Daftar Matkul",
            description="\n".join(lines),
            color=discord.Color.blurple(),
        )
        await ctx.send(embed=embed)
