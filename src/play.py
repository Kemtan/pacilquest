import asyncio
import logging
import math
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

log = logging.getLogger(__name__)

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

WAIT_TEXT = (
    "✅ Kamu masuk! Soal akan muncul di sini dan hanya kamu yang bisa melihatnya.\n"
    "Menunggu pemain lain…"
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


# ---------- pesan privat (ephemeral) per pemain ----------
class Endpoint:
    """Satu pesan ephemeral milik satu pemain; diedit terus selama sesi (soal -> hasil -> soal ...)."""

    def __init__(self, interaction, message):
        self.interaction = interaction
        self.message = message
        self.last_error = None

    async def show(self, **kwargs):
        """Ganti isi pesan. Kalau pesan sudah ditutup pemain, kirim pesan privat baru."""
        try:
            self.message = await self.message.edit(**kwargs)
            return True
        except Exception as e:
            log.warning("edit pesan privat gagal: %r", e)
            self.last_error = e
        try:
            fresh = {k: v for k, v in kwargs.items() if v is not None}
            self.message = await self.interaction.followup.send(
                ephemeral=True, wait=True, **fresh
            )
            return True
        except Exception as e:
            log.error("kirim pesan privat baru gagal: %r", e)
            self.last_error = e
            return False  # token habis (15 menit) atau pesan tidak bisa dikirim


async def make_endpoint(interaction, text=WAIT_TEXT):
    msg = await interaction.followup.send(text, ephemeral=True, wait=True)
    return Endpoint(interaction, msg)


# ---------- undangan ----------
class InviteView(discord.ui.View):
    def __init__(self, host, invited, host_has_interaction):
        super().__init__(timeout=config.INVITE_TIMEOUT)
        self.host = host
        self.invited = {m.id: m for m in invited}
        self.everyone = {host.id: host, **self.invited}
        self.accepted = {}
        self.declined = set()
        self.endpoints = {}
        self.required = set(self.invited)
        if host_has_interaction:
            self.accepted[host.id] = host   # slash: host sudah punya kanal privat
        else:
            self.required.add(host.id)      # !pq play: host juga harus menekan Terima
        self.done = asyncio.Event()
        self.message = None
        self.expires = int(time.time()) + config.INVITE_TIMEOUT
        self.state = "pending"   # pending -> running -> ended, atau pending -> ended (batal)
        self.ended_at = None

    def embed(self):
        lines = []
        for uid, m in self.everyone.items():
            if uid in self.accepted:
                status = "✅"
            elif uid in self.declined:
                status = "❌"
            else:
                status = "⏳"
            lines.append(f"{status} {m.mention}")

        if self.invited:
            title = "Undangan Versus Quiz"
            intro = (f"{self.host.mention} mengajak kamu main!\n"
                     "Semua pemain (termasuk host) tekan **Terima** untuk mulai.")
        else:
            title = "Latihan Solo"
            intro = f"{self.host.mention} siap latihan sendiri. Tekan **Terima** untuk mulai."

        if self.state == "pending":
            footer = f"\nBerakhir <t:{self.expires}:R>"      # "dalam x detik"
        elif self.state == "ended" and self.ended_at:
            footer = f"\nBerakhir <t:{self.ended_at}:R>"     # "x detik yang lalu"
        else:
            footer = ""                                       # kuis sedang berjalan

        return discord.Embed(
            title=title,
            description=(
                f"{intro}\n\n"
                + "\n".join(lines)
                + footer
            ),
            color=discord.Color.blurple(),
        )

    async def _respond(self, interaction, accept):
        uid = interaction.user.id
        if uid not in self.required:
            await interaction.response.send_message(
                "Undangan ini bukan untukmu.", ephemeral=True
            )
            return
        if accept and uid in self.accepted:
            await interaction.response.send_message(
                "Kamu sudah menerima.", ephemeral=True
            )
            return

        if accept:
            self.accepted[uid] = self.everyone[uid]
            self.declined.discard(uid)
        else:
            self.declined.add(uid)
            self.accepted.pop(uid, None)
            self.endpoints.pop(uid, None)

        await interaction.response.edit_message(embed=self.embed())

        if accept:
            # pesan privat pertama: nanti diedit jadi soal
            try:
                endpoint = await make_endpoint(interaction)
            except Exception as e:
                log.error("gagal membuat pesan privat untuk %s: %r", uid, e)
                endpoint = None
            if uid in self.accepted:          # bisa saja dia sudah menolak sambil menunggu
                if endpoint is not None:
                    self.endpoints[uid] = endpoint
                else:
                    self.accepted.pop(uid, None)
                    self.declined.add(uid)

        # cek SETELAH pesan privat dibuat, supaya pemain yang baru menekan Terima
        # tidak ikut terbuang karena orang lain menolak di waktu yang hampir sama
        self._check_finished()

    def _check_finished(self):
        if self.done.is_set():
            return
        # host menolak -> batal
        if self.host.id in self.declined:
            self.done.set()
            return
        # semua lawan menolak -> batal (tidak perlu menunggu host)
        if self.invited and set(self.invited) <= self.declined:
            self.done.set()
            return
        # semua sudah merespons, dan yang menerima sudah punya pesan privat
        if self.required <= (set(self.endpoints) | self.declined):
            self.done.set()

    @discord.ui.button(label="Terima", style=discord.ButtonStyle.success)
    async def accept(self, interaction, button):
        await self._respond(interaction, True)

    @discord.ui.button(label="Tolak", style=discord.ButtonStyle.danger)
    async def decline(self, interaction, button):
        await self._respond(interaction, False)

    async def on_timeout(self):
        self.done.set()

    async def set_state(self, state):
        """Perbarui baris 'Berakhir' di pesan undangan (dan hapus tombol)."""
        self.state = state
        if state == "ended":
            self.ended_at = int(time.time())
        try:
            await self.message.edit(embed=self.embed(), view=None)
        except Exception as e:
            log.warning("edit pesan undangan gagal: %r", e)


# ---------- satu ronde ----------
class Round:
    def __init__(self, soal, players, index, total):
        self.soal = soal
        self.players = players          # user_id -> Player
        self.index = index
        self.total = total
        self.opened = {}                # user_id -> monotonic saat soal tampil
        self.opened_wall = {}           # user_id -> epoch (untuk countdown Discord)
        self.answers = {}               # user_id -> (huruf | None, poin)
        self.expected = None            # user_id yang soalnya berhasil terkirim
        self.deadline = None            # epoch (detik bulat) saat waktu habis, sama untuk semua
        self.time_limit = config.QUESTION_TIME  # detik dari awal ronde sampai deadline
        self.closed = False
        self.done = asyncio.Event()

    def check_done(self):
        if self.expected is not None and self.expected <= set(self.answers):
            self.done.set()

    def _correct_text(self):
        s = self.soal
        c = s["jawaban"]
        return f"Jawaban benar: **{c}. {s['opsi_' + c.lower()]}**"

    def question_embed(self, uid):
        s = self.soal
        deadline = self.deadline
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

    def own_embed(self, uid):
        """Ditampilkan privat tepat setelah pemain menjawab."""
        letter, pts = self.answers[uid]
        if letter is None:
            hasil = "⏰ Waktu habis."
        elif pts > 0:
            hasil = f"✅ Benar! **+{pts}**"
        else:
            hasil = f"❌ Kamu memilih {letter}."

        embed = discord.Embed(
            title=f"Soal {self.index}/{self.total} selesai",
            description=f"{self.soal['pertanyaan']}\n\n{self._correct_text()}",
            color=discord.Color.green(),
        )
        embed.add_field(name="Hasilmu", value=hasil, inline=False)
        if len(self.players) > 1:
            embed.set_footer(text="Menunggu pemain lain…")
        return embed

    async def submit(self, interaction, letter):
        uid = interaction.user.id
        if uid not in self.opened:
            await interaction.response.defer()
            return
        if uid in self.answers:
            await interaction.response.defer()
            return

        elapsed = time.monotonic() - self.opened[uid]
        if self.closed or elapsed > self.time_limit:
            self.answers[uid] = (None, 0)
        else:
            pts = scoring.hitung_poin(
                letter == self.soal["jawaban"],
                min(elapsed, config.QUESTION_TIME),
                config.QUESTION_TIME,
            )
            self.answers[uid] = (letter, pts)

        # pesan privat berubah jadi "Soal x/x selesai" (hanya dia yang lihat)
        await interaction.response.edit_message(
            content=None, embed=self.own_embed(uid), view=None
        )
        self.check_done()

    def result_embed(self):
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
            description=f"{self.soal['pertanyaan']}\n\n{self._correct_text()}",
            color=discord.Color.green(),
        )
        embed.add_field(name="Hasil ronde", value="\n".join(lines), inline=False)
        embed.add_field(
            name="Klasemen sementara",
            value=standings_text(self.players),
            inline=False,
        )
        return embed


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


async def run_game(channel, game, participants, endpoints, soal_list):
    players = {m.id: Player(m) for m in participants}
    total = len(soal_list)
    warned = False

    for i, soal in enumerate(soal_list, 1):
        if game.cancelled:
            break

        rnd = Round(soal, players, i, total)
        game.round = rnd

        # satu titik awal untuk semua: countdown di Discord, batas jawab, dan penutupan ronde
        # memakai waktu yang sama, jadi timer tidak lewat dari 0 sebelum ronde ditutup
        round_start = time.monotonic()
        wall_start = time.time()
        # Discord hanya menerima timestamp detik bulat. Dibulatkan ke ATAS lalu ronde ditutup
        # tepat di detik itu, supaya countdown berhenti di 0 (bukan "1 detik yang lalu").
        rnd.deadline = math.ceil(wall_start + config.QUESTION_TIME)
        rnd.time_limit = rnd.deadline - wall_start

        async def deliver(uid):
            rnd.opened_wall[uid] = wall_start
            ok = await endpoints[uid].show(
                content=None, embed=rnd.question_embed(uid), view=AnswerView(rnd)
            )
            if ok:
                rnd.opened[uid] = round_start

        # soal langsung muncul privat di pesan masing-masing pemain
        await asyncio.gather(*(deliver(uid) for uid in players))
        rnd.expected = set(rnd.opened)
        rnd.check_done()

        failed = [uid for uid in players if uid not in rnd.opened]
        if failed and not warned:
            warned = True
            detail = "; ".join(
                f"{players[u].member.display_name} ({endpoints[u].last_error!r})" for u in failed
            )
            await channel.send(f"⚠️ Soal gagal dikirim ke: {detail}")

        if rnd.expected:
            remaining = rnd.time_limit - (time.monotonic() - round_start)
            try:
                await asyncio.wait_for(rnd.done.wait(), timeout=max(0, remaining))
            except asyncio.TimeoutError:
                pass
        rnd.closed = True

        if game.cancelled:
            await asyncio.gather(*(
                endpoints[uid].show(content="Kuis dihentikan.", embed=None, view=None)
                for uid in players
            ))
            break

        for uid, p in players.items():
            letter, pts = rnd.answers.get(uid, (None, 0))
            if pts > 0:
                p.score += pts
                p.correct += 1

        # hasil lengkap ronde, tetap privat per pemain
        result = rnd.result_embed()
        await asyncio.gather(*(
            endpoints[uid].show(content=None, embed=result, view=None)
            for uid in players
        ))
        if i < total:
            await asyncio.sleep(config.BETWEEN_ROUNDS)

    game.round = None

    # hasil akhir (publik)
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


async def _start_quiz(channel, host, matkul, paket, jumlah, invited, send_error, send_initial,
                      host_interaction=None):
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
    invite = None

    try:
        # versi slash tanpa lawan tidak perlu undangan; versi !pq selalu butuh satu klik
        # supaya host punya pesan privat (prefix command tidak punya interaction)
        need_invite = bool(invited) or host_interaction is None

        if need_invite:
            # Semua pemain (termasuk host) menekan Terima: pesan privat hanya bisa dikirim
            # lewat interaction yang masih baru, jadi tiap pemain butuh klik sendiri.
            invite = InviteView(host, invited, host_has_interaction=False)
            invite.message = await send_initial(embed=invite.embed(), view=invite)

            await invite.done.wait()
            invite.stop()

            participants = [
                m for uid, m in invite.accepted.items() if uid in invite.endpoints
            ]
            if host.id not in invite.endpoints:
                await channel.send("Kuis dibatalkan.")
                return
            participants.sort(key=lambda m: m.id != host.id)  # host pertama
            if invited and len(participants) < 2:
                await channel.send("Tidak ada yang menerima undangan, kuis dibatalkan.")
                return
            endpoints = invite.endpoints
        else:
            participants = [host]
            endpoints = None  # dibuat setelah pesan publik terkirim

        if game.cancelled:
            return

        if invite:
            # diterima: sembunyikan "Berakhir" sampai kuis selesai
            await invite.set_state("running")

        names = ", ".join(m.display_name for m in participants)
        start_text = (
            f"🎮 Kuis dimulai! **{len(soal_list)}** soal. Pemain: {names}\n"
            "Soal dikirim privat ke masing-masing pemain."
        )
        if need_invite:
            await channel.send(start_text)
        else:
            await send_initial(content=start_text)
            endpoints = {host.id: await make_endpoint(host_interaction)}

        await run_game(channel, game, participants, endpoints, soal_list)
    finally:
        if invite and invite.message and invite.state != "ended":
            # ditolak / dibatalkan / kuis selesai -> "Berakhir x detik yang lalu"
            await invite.set_state("ended")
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
            host_interaction=interaction,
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