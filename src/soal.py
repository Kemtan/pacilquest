import discord
from discord.ext import commands
import storage


def setup(bot):
    # !pqaddsoal <matkul> | <pertanyaan> | <jawaban>
    @bot.command()
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def addsoal(ctx, *, args=None):
        if not args or args.count("|") < 2:
            await ctx.send(
                "Format salah. Pakai:\n`!pqaddsoal <matkul> | <pertanyaan> | <jawaban>`\n"
                "Contoh: `!pqaddsoal SDA | Struktur data prinsip LIFO? | stack`"
            )
            return

        parts = [p.strip() for p in args.split("|", 2)]
        matkul, pertanyaan, jawaban = parts[0], parts[1], parts[2]

        if not matkul or not pertanyaan or not jawaban:
            await ctx.send("Matkul, pertanyaan, dan jawaban tidak boleh kosong.")
            return

        # hapus pesan admin biar jawaban tidak bocor di chat
        try:
            await ctx.message.delete()
        except (discord.Forbidden, discord.NotFound):
            pass

        baru = storage.add_soal(matkul, pertanyaan, jawaban, added_by=ctx.author.id)
        await ctx.send(
            f"✅ Soal **#{baru['id']}** ditambahkan ke matkul **{baru['matkul']}** "
            f"oleh {ctx.author.mention}."
        )

    # !pqlistmatkul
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
