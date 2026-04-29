<p align="center">
  <img src="assets/banner.png" alt="Live Chat Bot Banner" width="700"/>
</p>

<h1 align="center">💬 Telegram Live Chat Bot</h1>

<p align="center">
  <b>A powerful Telegram feedback bot — users message you, you reply through the bot</b>
</p>

<p align="center">
  <a href="#features">Features</a> •
  <a href="#deploy-to-heroku">Heroku</a> •
  <a href="#deploy-on-vps--rdp">VPS/RDP</a> •
  <a href="#docker">Docker</a> •
  <a href="#commands">Commands</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11+-blue?style=for-the-badge&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/pyTelegramBotAPI-4.18-orange?style=for-the-badge&logo=telegram&logoColor=white"/>
  <img src="https://img.shields.io/badge/Deploy-Heroku-purple?style=for-the-badge&logo=heroku&logoColor=white"/>
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge"/>
</p>

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 💬 **Live Chat** | Users send messages → forwarded to admin → admin replies back |
| 📡 **3 Broadcast Modes** | Text only, with media, or with inline URL buttons |
| 🔘 **Inline Buttons in Broadcast** | Add custom URL buttons to broadcast messages |
| 🎨 **Reply Keyboard** | Themed main keyboard buttons for users & admin |
| 🚫 **Ban / Unban** | Ban users from bot via command or inline quick-ban button |
| 📢 **Force Join** | Require users to join your channel before using the bot |
| 🚧 **Maintenance Mode** | Toggle maintenance mode from admin panel |
| 📊 **Statistics** | View total users, banned count, and system info |
| 🔐 **Admin Panel** | Full GUI admin panel with inline buttons |
| ⚡ **Quick Actions** | Ban or view user info directly from incoming message notifications |

---

## 🔧 Prerequisites

| Item | Where to Get |
|------|-------------|
| `BOT_TOKEN` | [@BotFather](https://t.me/BotFather) on Telegram |
| `OWNER_ID` | Your Telegram user ID ([@userinfobot](https://t.me/userinfobot)) |
| `CHANNEL_USERNAME` | Your channel username with `@` (optional) |

---

## 🚀 Deploy to Heroku

[![Deploy to Heroku](https://www.herokucdn.com/deploy/button.svg)](https://heroku.com/deploy?template=https://github.com/MD-TECH-HACKER/Telegram-Live-Chat-Bot)

> **After deploy:** Go to **Resources** tab → disable `web` dyno → enable `worker` dyno.

### Manual Heroku

```bash
git clone https://github.com/MD-TECH-HACKER/Telegram-Live-Chat-Bot.git
cd Telegram-Live-Chat-Bot
heroku login
heroku create your-app-name
heroku config:set BOT_TOKEN=your_bot_token
heroku config:set OWNER_ID=123456789
heroku config:set CHANNEL_USERNAME=@YourChannel
git push heroku main
heroku ps:scale worker=1
```

---

## 🖥️ Deploy on VPS / RDP

```bash
git clone https://github.com/MD-TECH-HACKER/Telegram-Live-Chat-Bot.git
cd Telegram-Live-Chat-Bot
pip install -r requirements.txt
cp .env.example .env
nano .env   # Fill in your values
export $(cat .env | xargs) && python bot.py
```

### Run in Background

```bash
# Using screen
screen -S chatbot
export $(cat .env | xargs) && python bot.py
# Ctrl+A then D to detach

# Using systemd
sudo nano /etc/systemd/system/chatbot.service
```

```ini
[Unit]
Description=Telegram Live Chat Bot
After=network.target

[Service]
Type=simple
WorkingDirectory=/root/Telegram-Live-Chat-Bot
EnvironmentFile=/root/Telegram-Live-Chat-Bot/.env
ExecStart=/usr/bin/python3 bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable chatbot
sudo systemctl start chatbot
```

---

## 🐳 Docker

```bash
git clone https://github.com/MD-TECH-HACKER/Telegram-Live-Chat-Bot.git
cd Telegram-Live-Chat-Bot
docker build -t live-chat-bot .
docker run -d --name live-chat-bot \
  -e BOT_TOKEN=your_token \
  -e OWNER_ID=123456789 \
  -e CHANNEL_USERNAME=@YourChannel \
  live-chat-bot
```

---

## 🔄 Updating

```bash
cd Telegram-Live-Chat-Bot
git pull origin main
pip install -r requirements.txt
# Restart your bot
```

---

## 📋 Commands

| Command | Description | Access |
|---------|-------------|--------|
| `/start` | Start the bot | Everyone |
| `/id` | Get your user info | Everyone |
| `/admin` | Open admin panel | Owner only |
| `/ban <id>` | Ban a user | Owner only |
| `/unban <id>` | Unban a user | Owner only |

### Keyboard Buttons

**Users:** 📊 Stats, ℹ️ My Info, 📢 Channel, ❓ Help

**Admin:** 📊 Stats, ℹ️ My Info, 📡 Broadcast, 🔧 Admin Panel

### Admin Panel Actions

| Action | Description |
|--------|-------------|
| 📡 Broadcast Text | Send text message to all users |
| 📸 Broadcast Media | Send photo/video/doc to all users |
| 🔘 Broadcast + Buttons | Send message with custom inline URL buttons |
| 🚫 Ban / ✅ Unban | Ban or unban users from the panel |
| 🚧 Maintenance | Toggle maintenance mode |

### Broadcast with Inline Buttons

When using **Broadcast + Buttons**, send button definitions like:

```
Visit Website - https://example.com
Join Channel - https://t.me/yourchannel
Download App - https://play.google.com/store/apps/details?id=com.app
```

Format: `Button Text - URL` (one per line)

---

## ⚙️ Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `BOT_TOKEN` | ✅ | Bot token from BotFather |
| `OWNER_ID` | ✅ | Your Telegram user ID |
| `CHANNEL_USERNAME` | ❌ | Channel with @ for force join |
| `WELCOME_VIDEO_URL` | ❌ | Welcome video URL |
| `DB_NAME` | ❌ | Database filename (default: `bot_data.db`) |

---

## 📁 Project Structure

```
Telegram-Live-Chat-Bot/
├── bot.py              # Main bot code
├── requirements.txt    # Dependencies
├── Procfile            # Heroku worker
├── runtime.txt         # Python version
├── Dockerfile          # Docker config
├── app.json            # Heroku deploy config
├── .env.example        # Env template
├── .gitignore          # Git ignore
├── LICENSE             # MIT License
└── assets/
    └── banner.png      # Repo banner
```

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).

---

<p align="center"><b>⭐ Star this repo if you found it useful!</b></p>
