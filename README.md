# PacilQuest

**An Interactive Discord Quiz Bot for University Students**

PacilQuest is a Discord-based quiz bot designed to support university students in learning and practicing through interactive multiple-choice quizzes.

The bot organizes questions by course, provides a scoring system based on answer accuracy and response speed, and features a leaderboard to track players' achievements.

## Gambaran Umum

PacilQuest dikembangkan sebagai sarana pembelajaran interaktif yang dapat digunakan langsung melalui server Discord. Pengguna dapat mengakses soal berdasarkan mata kuliah, sementara administrator dapat menambahkan soal baru untuk memperkaya bank soal.

Project ini menggunakan Python sebagai bahasa pemrograman utama dan SQLite sebagai sistem penyimpanan untuk bank soal serta data leaderboard.

## Features

| Feature | Description |
|---|---|
| Course-Based Question Bank | Organizes multiple-choice questions by course, allowing students to practice specific subjects. |
| Scoring System | Awards points based on answer correctness and response speed. |
| Leaderboard | Tracks player scores and displays rankings to encourage friendly competition. |
| Quiz Timer | Provides countdown functionality to manage time during quiz rounds. |

### Modules

| File | Fungsi |
|---|---|
| `main.py` | Main file, run the bot from here |
| `config.py` | config and environment variables |
| `soal.py` | question logic |
| `scoring.py` | scoring logic |
| `leaderboard.py` | leaderboard logic |
| `timer.py` | timer logic |
| `utils.py` | utils command for testing |

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language used to develop the bot. |
| discord.py | Python library for interacting with the Discord API and handling bot commands. |
| SQLite | Lightweight relational database for storing quiz questions and leaderboard data. |
| python-dotenv | Loads environment variables from the `.env` file. |

## How to deploy
### 1. Discord Developer Portal Setup
1. Log in to the [Discord Developer Portal](https://discord.com/developers/applications).
2. Create or select your application.
3. Go to the **Bot** tab and copy your **Bot Token**.

### 2. Environment Setup
Copy the environment template and paste your token inside:

```bash
cp .env.example .env
```

Open `.env` and insert your token:
```env
DISCORD_TOKEN=your_token_here
```

### 3. Virtual Environment & Run

```bash
# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate

# Install requirements
pip install -r requirements.txt

# Start the bot
cd src/ && python main.py
```

## Future Improvements

The following features are planned for future development to improve PacilQuest's functionality and user experience:

- [ ] **Improved Quiz Flow** - Display questions immediately when a quiz round starts, eliminating the need for additional button interactions.
- [ ] **Private Answer Results** - Keep individual answers and results hidden from other participants.
- [ ] **Bulk Question Import** - Allow administrators to import multiple questions at once.
- [ ] **GUI-Based Question Management** - Provide a graphical interface for adding and managing quiz questions.
- [ ] **Slash Commands** - Introduce Discord slash commands with autocomplete support for easier interaction.