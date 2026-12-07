import os
from dotenv import load_dotenv

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")

# pengaturan kuis (play.py & scoring.py)
MAX_PLAYERS = 4          # termasuk host
DEFAULT_QUESTIONS = 10
MAX_QUESTIONS = 50
INVITE_TIMEOUT = 60      # detik untuk menerima undangan
VIEW_WINDOW = 15         # detik untuk klik "Lihat soal" setelah soal diposting
QUESTION_TIME = 20       # detik untuk menjawab, dihitung sejak pemain membuka soal
MAX_POINTS = 1000        # jawab benar secepat kilat
MIN_POINTS = 500         # jawab benar di detik terakhir
BETWEEN_ROUNDS = 4       # jeda antar soal
