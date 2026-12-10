import asyncio
import random
import re
import time
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

import config
import db
import leaderboard
import scoring
import utils

LETTERS = "ABCD"
MENTION_RE = re.compile(r"<@[!&]?\d+>")
MEDALS = ["🥇", "🥈", "🥉", "4️⃣"]

USAGE = (
    "Pakai:\n"
    "`!pq play <matkul> [| <paket|all> [| <jumlah soal>]] @lawan1 @lawan2 ...`\n"
    "Contoh: `!pq play DDP | UAS 2023 | 10 @budi @sari`\n"
    "Tanpa tag = latihan sendiri. Maksimal "
    f"{config.MAX_PLAYERS} pemain termasuk kamu."
)

games = {}         # channel_id -> Game
busy_users = set() # user yang sedang ada di sesi


async def record_results(guild_id, players, matkul=None):
    for uid, p in players.items():
        if p.score > 0:
            await asyncio.to_thread(
                leaderboard.tambah_poin, guild_id, uid, p.score, matkul
            )


class Player:
    def __init__(self, member):
        self.member = member
        self.score = 0
        self.correct = 0


class Game:
    def __init__(self, host_id):
        self.host_id = host_id
        self.cancelled = False
        self.round = None


# ---------- undangan ----------
class InviteView(discord.ui.View):
    def __init__(self, host, invited):
        super().__init__(timeout=config.INVITE_TIMEOUT)
        self.host = host
        self.invited = {m.id: m for m in invited}
        self.accepted = {}
        self.declined = set()
        self.done = asyncio.Event()
        self.message = None
        self.expires = int(time.time()) + config.INVITE_TIMEOUT

    def embed(self):
        lines = []
        for uid, m in self.invited.items():
            if uid in self.accepted:
                status = "✅"
            elif uid in self.declined:
                status = "❌"
            else:
                status = "⏳"
            lines.append(f"{status} {m.mention}")
        return discord.Embed(
            title="Undangan Versus Quiz",
            description=(
                f"{self.host.mention} mengajak kamu main!\n\n"
                + "\n".join(lines)
                + f"\n\nBerakhir <t:{self.expires}:R>"
            ),
            color=discord.Color.blurple(),
        )

    async def _respond(self, interaction, accept):
        uid = interaction.user.id
        if uid not in self.invited:
            await interaction.response.send_message(
                "Undangan ini bukan untukmu.", ephemeral=True
            )
            return

        if accept:
            self.accepted[uid] = self.invited[uid]
            self.declined.discard(uid)
        else:
            self.declined.add(uid)
            self.accepted.pop(uid, None)

        await interaction.response.edit_message(embed=self.embed())
        if len(self.accepted) + len(self.declined) == len(self.invited):
            self.done.set()

    @discord.ui.button(label="Terima", style=discord.ButtonStyle.success)
    async def accept(self, interaction, button):
        await self._respond(interaction, True)

    @discord.ui.button(label="Tolak", style=discord.ButtonStyle.danger)
    async def decline(self, interaction, button):
        await self._respond(interaction, False)

    async def on_timeout(self):
        self.done.set()


# ---------- satu ronde ----------
class Round:
    def __init__(self, soal, players, index, total):
        self.soal = soal
        self.players = players          # user_id -> Player
        self.index = index
        self.total = total
        self.opened = {}                # user_id -> monotonic saat membuka
        self.opened_wall = {}           # user_id -> epoch (untuk countdown Discord)
        self.answers = {}               # user_id -> (huruf | None, poin)
        self.closed = False
        self.done = asyncio.Event()

    def question_embed(self, uid):
        s = self.soal
        deadline = int(self.opened_wall[uid] + config.QUESTION_TIME)
        options = "\n".join(
            f"**{l}.** {s['opsi_' + l.lower()]}" for l in LETTERS
        )
        embed = discord.Embed(
            title=f"Soal {self.index}/{self.total}",
            description=f"{s['pertanyaan']}\n\n{options}",
            color=discord.Color.blurple(),
        )
        embed.add_field(name="Waktu", value=f"Habis <t:{deadline}:R>")
        return embed

    async def submit(self, interaction, letter):
        uid = interaction.user.id
        if uid not in self.opened:
            await interaction.response.send_message(
                "Buka soal lewat tombol di channel dulu.", ephemeral=True
            )
            return
        if uid in self.answers:
            await interaction.response.edit_message(view=None)
            return

        elapsed = time.monotonic() - self.opened[uid]
        if self.closed or elapsed > config.QUESTION_TIME:
            self.answers[uid] = (None, 0)
            text = "⏰ Waktu habis."
        else:
            pts = scoring.hitung_poin(
                letter == self.soal["jawaban"], elapsed, config.QUESTION_TIME
            )
            self.answers[uid] = (letter, pts)
            text = f"🔒 Jawaban **{letter}** terkirim. Hasil muncul setelah ronde selesai."

        await interaction.response.edit_message(content=text, view=None)
        if len(self.answers) == len(self.players):
            self.done.set()

    def result_embed(self):
        s = self.soal
        correct = s["jawaban"]
        lines = []
        for uid, p in self.players.items():
            letter, pts = self.answers.get(uid, (None, 0))
            name = p.member.display_name
            if letter is None:
                lines.append(f"💤 {name}: tidak menjawab")
            elif pts > 0:
                lines.append(f"✅ {name}: **+{pts}**")
            else:
                lines.append(f"❌ {name}: memilih {letter}")

        embed = discord.Embed(
            title=f"Soal {self.index}/{self.total} selesai",
            description=(
                f"{s['pertanyaan']}\n\n"
                f"Jawaban benar: **{correct}. {s['opsi_' + correct.lower()]}**"
            ),
            color=discord.Color.green(),
        )
        embed.add_field(name="Hasil ronde", value="\n".join(lines), inline=False)
        embed.add_field(
            name="Klasemen sementara",
            value=standings_text(self.players),
            inline=False,
        )
        return embed


class OpenView(discord.ui.View):
    """Tombol publik di channel. Soal sendiri baru muncul privat (ephemeral)."""

    def __init__(self, rnd):
        super().__init__(timeout=None)  # dikontrol oleh game loop
        self.rnd = rnd

    @discord.ui.button(label="📖 Lihat soal", style=discord.ButtonStyle.primary)
    async def open_question(self, interaction, button):
        rnd = self.rnd
        uid = interaction.user.id

        if uid not in rnd.players:
            await interaction.response.send_message(
                "Kamu bukan peserta sesi ini.", ephemeral=True
            )
            return
        if rnd.closed:
            await interaction.response.send_message(
                "Ronde ini sudah selesai.", ephemeral=True
            )
            return
        if uid in rnd.answers:
            await interaction.response.send_message(
                "Kamu sudah menjawab soal ini.", ephemeral=True
            )
            return

        # timer pemain mulai saat pertama kali membuka soal
        if uid not in rnd.opened:
            rnd.opened[uid] = time.monotonic()
            rnd.opened_wall[uid] = time.time()

        await interaction.response.send_message(
            embed=rnd.question_embed(uid),
            view=AnswerView(rnd),
            ephemeral=True,
        )


class AnswerView(discord.ui.View):
    def __init__(self, rnd):
        super().__init__(timeout=config.QUESTION_TIME + 10)
        self.rnd = rnd
        for letter in LETTERS:
            button = discord.ui.Button(
                label=letter, style=discord.ButtonStyle.secondary
            )
            button.callback = self._make_callback(letter)
            self.add_item(button)

    def _make_callback(self, letter):
        async def callback(interaction):
            await self.rnd.submit(interaction, letter)

        return callback


# ---------- util tampilan ----------
def standings_text(players):
    ranked = sorted(players.values(), key=lambda p: p.score, reverse=True)
    lines = []
    for i, p in enumerate(ranked):
        medal = MEDALS[i] if i < len(MEDALS) else f"{i + 1}."
        lines.append(f"{medal} {p.member.display_name}: **{p.score}** ({p.correct} benar)")
    return "\n".join(lines)


async def run_game(channel, game, participants, soal_list):
    players = {m.id: Player(m) for m in participants}
    total = len(soal_list)

    for i, soal in enumerate(soal_list, 1):
        if game.cancelled:
            break

        rnd = Round(soal, players, i, total)
        game.round = rnd
        view = OpenView(rnd)
        intro = discord.Embed(
            title=f"Soal {i}/{total}",
            description=(
                f"**{soal['matkul']}** › {soal['paket']} › no {soal['nomor']}\n\n"
                f"Klik **Lihat soal** untuk membuka soalmu secara privat. "
                f"Waktumu {config.QUESTION_TIME} detik sejak soal dibuka."
            ),
            color=discord.Color.blurple(),
        )
        msg = await channel.send(embed=intro, view=view)

        try:
            await asyncio.wait_for(
                rnd.done.wait(), timeout=config.VIEW_WINDOW + config.QUESTION_TIME
            )
        except asyncio.TimeoutError:
            pass

        rnd.closed = True
        view.stop()

        if game.cancelled:
            await msg.edit(view=None)
            break

        for uid, p in players.items():
            letter, pts = rnd.answers.get(uid, (None, 0))
            if pts > 0:
                p.score += pts
                p.correct += 1

        await msg.edit(embed=rnd.result_embed(), view=None)
        if i < total:
            await asyncio.sleep(config.BETWEEN_ROUNDS)

    game.round = None

    # hasil akhir
    ranked = sorted(players.values(), key=lambda p: p.score, reverse=True)
    if game.cancelled:
        title, color = "Kuis dihentikan", discord.Color.orange()
    else:
        title, color = "Kuis selesai!", discord.Color.gold()

    description = standings_text(players)
    if not game.cancelled and len(ranked) > 1:
        if ranked[0].score == ranked[1].score:
            description += "\n\n🤝 Hasil seri!"
        else:
            description += f"\n\n🏆 Pemenang: **{ranked[0].member.display_name}**"

    await channel.send(embed=discord.Embed(title=title, description=description, color=color))

    if not game.cancelled:
        matkul = soal_list[0]["matkul"] if soal_list else None
        await record_results(channel.guild.id, players, matkul)


async def _start_quiz(channel, host, matkul, paket, jumlah, invited, send_error, send_initial):
    if channel.id in games:
        await send_error("Masih ada kuis yang berjalan di channel ini.")
        return

    if len(invited) + 1 > config.MAX_PLAYERS:
        await send_error(f"Maksimal {config.MAX_PLAYERS} pemain termasuk kamu.")
        return

    soal_list = await asyncio.to_thread(db.get_soal, matkul, paket)
    if not soal_list:
        where = f"**{matkul}**" + (f" › **{paket}**" if paket else "")
        await send_error(f"Tidak ada soal untuk {where}. Cek `!pq tree` atau `/tree` untuk daftar soal.")
        return
    random.shuffle(soal_list)
    soal_list = soal_list[:jumlah]

    everyone = [host] + invited
    if any(m.id in busy_users for m in everyone):
        await send_error("Ada pemain yang masih berada di sesi kuis lain.")
        return

    game = Game(host.id)
    games[channel.id] = game
    busy_users.update(m.id for m in everyone)

    try:
        participants = [host]

        if invited:
            invite = InviteView(host, invited)
            invite.message = await send_initial(embed=invite.embed(), view=invite)
            await invite.done.wait()
            invite.stop()
            await invite.message.edit(view=None)
            participants += list(invite.accepted.values())

            if len(participants) < 2:
                await channel.send("Tidak ada yang menerima undangan, kuis dibatalkan.")
                return

        if game.cancelled:
            return

        names = ", ".join(m.display_name for m in participants)
        start_text = f"🎮 Kuis dimulai! **{len(soal_list)}** soal. Pemain: {names}"
        if invited:
            await channel.send(start_text)
        else:
            await send_initial(content=start_text)

        await run_game(channel, game, participants, soal_list)
    finally:
        games.pop(channel.id, None)
        busy_users.difference_update(m.id for m in everyone)


def setup(bot):
    # !pq play <matkul> [| <paket|all> [| <jumlah>]] @lawan ...
    @bot.command()
    @commands.guild_only()
    async def play(ctx, *, args=None):
        if not args:
            await ctx.send(USAGE)
            return

        # lawan = semua orang yang di-tag (bukan bot, bukan diri sendiri), tanpa duplikat
        invited = []
        for m in ctx.message.mentions:
            if m.bot or m.id == ctx.author.id or m in invited:
                continue
            invited.append(m)

        parts = [p.strip() for p in MENTION_RE.sub("", args).split("|")]
        matkul = parts[0]
        paket = None
        if len(parts) > 1 and parts[1] and parts[1].lower() not in ("all", "semua"):
            paket = parts[1]
        jumlah = config.DEFAULT_QUESTIONS
        if len(parts) > 2 and parts[2]:
            try:
                jumlah = max(1, min(int(parts[2]), config.MAX_QUESTIONS))
            except ValueError:
                await ctx.send("Jumlah soal harus berupa angka.")
                return

        if not matkul:
            await ctx.send(USAGE)
            return

        await _start_quiz(
            ctx.channel,
            ctx.author,
            matkul,
            paket,
            jumlah,
            invited,
            send_error=ctx.send,
            send_initial=ctx.send,
        )

    @bot.tree.command(name="play", description="Mulai sesi kuis solo atau versus.")
    @app_commands.guild_only()
    @app_commands.describe(
        matkul="Nama mata kuliah",
        paket="Nama paket soal (kosongkan atau 'all' untuk semua paket)",
        jumlah=f"Jumlah soal (1-{config.MAX_QUESTIONS}, default {config.DEFAULT_QUESTIONS})",
        lawan1="Lawan ke-1 (opsional, kosongkan untuk latihan sendiri)",
        lawan2="Lawan ke-2 (opsional)",
        lawan3="Lawan ke-3 (opsional)",
    )
    async def play_slash(
        interaction: discord.Interaction,
        matkul: str,
        paket: Optional[str] = None,
        jumlah: Optional[app_commands.Range[int, 1, config.MAX_QUESTIONS]] = None,
        lawan1: Optional[discord.Member] = None,
        lawan2: Optional[discord.Member] = None,
        lawan3: Optional[discord.Member] = None,
    ):
        invited = []
        for m in (lawan1, lawan2, lawan3):
            if m is None or m.bot or m.id == interaction.user.id or m in invited:
                continue
            invited.append(m)

        matkul_clean = matkul.strip()
        if not matkul_clean:
            await interaction.response.send_message(USAGE, ephemeral=True)
            return

        paket_clean = None
        if paket and paket.strip() and paket.strip().lower() not in ("all", "semua"):
            paket_clean = paket.strip()

        jumlah_final = config.DEFAULT_QUESTIONS if jumlah is None else jumlah

        async def send_error(msg):
            await interaction.response.send_message(msg, ephemeral=True)

        async def send_initial(**kwargs):
            await interaction.response.send_message(**kwargs)
            return await interaction.original_response()

        await _start_quiz(
            interaction.channel,
            interaction.user,
            matkul_clean,
            paket_clean,
            jumlah_final,
            invited,
            send_error=send_error,
            send_initial=send_initial,
        )

    play_slash.autocomplete("matkul")(utils.matkul_autocomplete)
    play_slash.autocomplete("paket")(utils.make_paket_autocomplete(include_all=True))

    # !pq stopquiz  (host atau admin)
    @bot.hybrid_command(description="Hentikan kuis yang sedang berjalan di channel ini.")
    @commands.guild_only()
    async def stopquiz(ctx):
        game = games.get(ctx.channel.id)
        if not game:
            await ctx.send("Tidak ada kuis yang berjalan di channel ini.")
            return
        if ctx.author.id != game.host_id and not ctx.author.guild_permissions.administrator:
            await ctx.send("Hanya host atau admin yang bisa menghentikan kuis.")
            return

        game.cancelled = True
        if game.round:
            game.round.done.set()
        await ctx.send("Kuis akan dihentikan.")