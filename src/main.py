import discord
from discord import app_commands
from discord.ext import commands
import config
import utils
import leaderboard
import soal
import db
import play


class PacilQuestBot(commands.Bot):
    async def setup_hook(self):
        synced = await self.tree.sync()
        print(f"Synced {len(synced)} slash command(s)")


intents = discord.Intents.default()
intents.message_content = True

bot = PacilQuestBot(command_prefix=["!pq ", "!pq"], intents=intents)

db.init()
utils.setup(bot)
leaderboard.setup(bot)
soal.setup(bot)
play.setup(bot)


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")


@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandError):
        await ctx.send(f"❌ {error}")
    else:
        raise error


@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    msg = f"❌ {error}"
    if interaction.response.is_done():
        await interaction.followup.send(msg, ephemeral=True)
    else:
        await interaction.response.send_message(msg, ephemeral=True)


bot.run(config.DISCORD_TOKEN)
