# PacilQuest

**An Interactive Discord Quiz Bot for University Students**

PacilQuest is a Discord-based quiz bot designed to support university students in learning and practicing through interactive multiple-choice quizzes.

The bot organizes questions by course, provides a scoring system based on answer accuracy and response speed, and features a leaderboard to track players' achievements.

## Gambaran Umum

PacilQuest dikembangkan sebagai sarana pembelajaran interaktif yang dapat digunakan langsung melalui server Discord. Pengguna dapat mengakses soal berdasarkan mata kuliah, sementara administrator dapat menambahkan soal baru untuk memperkaya bank soal.

Project ini menggunakan Python sebagai bahasa pemrograman utama dan SQLite sebagai sistem penyimpanan untuk bank soal serta data leaderboard.

## Features

1. Folder based Question Bank
2. Scoring System
3. Leaderboard
4. Timer
5. and much more

## Bot Invite
[Invite PacilQuest to Your Discord Server](https://discord.com/oauth2/authorize?client_id=1578777871281954986&permissions=8&integration_type=0&scope=bot)

## Modules

| File | Fungsi |
|---|---|
| `main.py` | Main file, run the bot from here |
| `config.py` | config and environment variables |
| `soal.py` | question logic |
| `scoring.py` | scoring logic |
| `leaderboard.py` | leaderboard logic |
| `timer.py` | timer logic |
| `utils.py` | utils command for testing |
| `db.py` | Database management |
| `play.py` | Quiz session management |

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language used to develop the bot. |
| discord.py | Python library for interacting with the Discord API and handling bot commands. |
| SQLite | Lightweight relational database for storing quiz questions and leaderboard data. |
| python-dotenv | Loads environment variables from the `.env` file. |

## Technology Choices and Rationale

The technologies used in PacilQuest were selected to support the development of an interactive, lightweight, and responsive Discord quiz bot.

### 1. discord.py

PacilQuest uses `discord.py` as its primary library for interacting with the Discord API. It allows the bot to receive commands, respond to user interactions, send messages, and create interactive components such as buttons and embeds.

This library was chosen because it provides the functionality needed to build an interactive quiz experience directly within Discord, without requiring users to install an additional application.

### 2. SQLite

SQLite is used as the database management system to store quiz questions and leaderboard records. It organizes data into relational tables, making it easier to manage questions by course and package, as well as maintain player scores.

SQLite was chosen because it is lightweight, does not require a separate database server, and is sufficient for the data storage needs of PacilQuest.

### 3. asyncio

Python's `asyncio` library is used to handle asynchronous operations throughout the bot. It allows PacilQuest to manage multiple interactions, such as player invitations, answer submissions, and timed quiz rounds, without unnecessarily blocking other bot activities.

For example, `asyncio.wait_for()` is used to manage time limits during quiz rounds, while `asyncio.sleep()` handles the delay between rounds. The bot also uses `asyncio.to_thread()` to execute synchronous SQLite operations in a separate thread, preventing those database operations from blocking the main asynchronous event loop.

### 4. python-dotenv

PacilQuest uses `python-dotenv` to load environment variables from a `.env` file. This allows sensitive configuration values, such as the Discord bot token, to be stored separately from the source code.

It was chosen to simplify environment configuration and help keep sensitive credentials out of the main application code.

## How to deploy
### 1. Discord Developer Portal Setup
1. Log in to the [Discord Developer Portal](https://discord.com/developers/applications).
2. Create or select your application.
3. Go to the **Bot** tab and copy your **Bot Token**.

### 2. Environment Setup
Clone the repository and prepare env:

```bash
git clone https://github.com/Kemtan/pacilquest.git
cd pacilquest/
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