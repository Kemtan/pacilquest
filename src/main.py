from discord.ext import commands, tasks
import discord
import config
import utils

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!pq", intents=intents)

utils.setup(bot)

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandError):
        await ctx.send(f"❌ {error}")
    else:
        raise error

bot.run(config.DISCORD_TOKEN)
