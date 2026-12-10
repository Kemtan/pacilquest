import asyncio
import discord
from discord import app_commands
import db


async def matkul_autocomplete(interaction: discord.Interaction, current: str):
    matkuls = await asyncio.to_thread(db.list_matkul)
    needle = current.lower()
    return [
        app_commands.Choice(name=m, value=m)
        for m in sorted(matkuls)
        if len(m) <= 100 and needle in m.lower()
    ][:25]


def make_paket_autocomplete(include_all: bool = False):
    async def _autocomplete(interaction: discord.Interaction, current: str):
        matkul = getattr(interaction.namespace, "matkul", None)
        if not matkul:
            return []
        tree = await asyncio.to_thread(db.list_tree)
        pakets = []
        for m_name, p_dict in tree.items():
            if m_name.lower() == matkul.strip().lower():
                pakets = sorted(p_dict.keys())
                break
        needle = current.lower()
        choices = [
            app_commands.Choice(name=p, value=p)
            for p in pakets
            if len(p) <= 100 and needle in p.lower()
        ]
        if include_all and (not current or "all".startswith(needle) or "semua".startswith(needle)):
            choices.insert(0, app_commands.Choice(name="all (Semua paket)", value="all"))
        return choices[:25]

    return _autocomplete


def setup(bot):
    #!pqtest
    @bot.hybrid_command(description="Cek apakah bot sedang berjalan.")
    async def test(ctx):
        await ctx.send("Bot running.")
