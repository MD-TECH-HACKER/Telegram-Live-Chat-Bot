import telebot
import sqlite3
import time
import sys
import os
import platform
import json
from telebot import types
from datetime import datetime

# ==============================
# CONFIGURATION (Environment Variables)
# ==============================
API_TOKEN = os.environ.get("BOT_TOKEN", "")
OWNER_ID = int(os.environ.get("OWNER_ID", 0))
CHANNEL_USERNAME = os.environ.get("CHANNEL_USERNAME", "")
WELCOME_VIDEO = os.environ.get("WELCOME_VIDEO_URL", "")
DB_NAME = os.environ.get("DB_NAME", "bot_data.db")

bot = telebot.TeleBot(API_TOKEN, parse_mode='Markdown')

MAINTENANCE_MODE = False
BROADCAST_STATE = {}

# ==============================
# DATABASE
# ==============================
class DatabaseManager:
    def __init__(self, db_name):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.create_tables()

    def create_tables(self):
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY, username TEXT,
            join_date TEXT, is_banned INTEGER DEFAULT 0)''')
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY, value TEXT)''')
        self.conn.commit()

    def add_user(self, user_id, username):
        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            self.cursor.execute('INSERT OR IGNORE INTO users (user_id, username, join_date) VALUES (?, ?, ?)',
                (user_id, username, date))
            self.conn.commit()
        except Exception as e:
            print(f"[DB Error] Add User: {e}")

    def get_all_users(self):
        self.cursor.execute('SELECT user_id FROM users')
        return [row[0] for row in self.cursor.fetchall()]

    def ban_user(self, user_id):
        self.cursor.execute('UPDATE users SET is_banned = 1 WHERE user_id = ?', (user_id,))
        self.conn.commit()

    def unban_user(self, user_id):
        self.cursor.execute('UPDATE users SET is_banned = 0 WHERE user_id = ?', (user_id,))
        self.conn.commit()

    def is_banned(self, user_id):
        self.cursor.execute('SELECT is_banned FROM users WHERE user_id = ?', (user_id,))
        result = self.cursor.fetchone()
        return result and result[0] == 1

    def count_users(self):
        self.cursor.execute('SELECT COUNT(*) FROM users')
        return self.cursor.fetchone()[0]

    def count_banned(self):
        self.cursor.execute('SELECT COUNT(*) FROM users WHERE is_banned = 1')
        return self.cursor.fetchone()[0]

db = DatabaseManager(DB_NAME)

# ==============================
# HELPERS
# ==============================
def is_subscribed(user_id):
    if not CHANNEL_USERNAME:
        return True
    try:
        member = bot.get_chat_member(CHANNEL_USERNAME, user_id)
        return member.status in ['creator', 'administrator', 'member']
    except:
        return False

def get_system_status():
    uptime = time.process_time()
    sys_os = platform.system() + " " + platform.release()
    py_ver = sys.version.split()[0]
    return f"🖥 **OS:** `{sys_os}`\n🐍 **Python:** `{py_ver}`\n⏱ **Uptime:** `{uptime:.2f}s`"

def get_readable_time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ==============================
# MAIN KEYBOARD (Color themed)
# ==============================
def get_main_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton("📊 Stats"),
        types.KeyboardButton("ℹ️ My Info"),
        types.KeyboardButton("📢 Channel"),
        types.KeyboardButton("❓ Help")
    )
    return markup

def get_admin_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton("📊 Stats"),
        types.KeyboardButton("ℹ️ My Info"),
        types.KeyboardButton("📡 Broadcast"),
        types.KeyboardButton("🔧 Admin Panel")
    )
    return markup

# ==============================
# /start
# ==============================
@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_id = message.from_user.id

    if MAINTENANCE_MODE and user_id != OWNER_ID:
        bot.reply_to(message, "🚧 **Bot is under maintenance.**\nPlease try again later.")
        return

    if db.is_banned(user_id):
        bot.reply_to(message, "🚫 **You are banned from using this bot.**")
        return

    if not is_subscribed(user_id) and user_id != OWNER_ID:
        markup = types.InlineKeyboardMarkup()
        ch = CHANNEL_USERNAME.replace('@', '')
        markup.add(types.InlineKeyboardButton("📢 Join Channel", url=f"https://t.me/{ch}"))
        markup.add(types.InlineKeyboardButton("✅ I Joined - Verify", callback_data="check_join"))
        bot.reply_to(message, f"⚠️ **Access Denied!**\n\nJoin our channel first:\n👉 {CHANNEL_USERNAME}", reply_markup=markup)
        return

    db.add_user(user_id, message.from_user.username)

    kb = get_admin_keyboard() if user_id == OWNER_ID else get_main_keyboard()
    welcome_text = (
        f"👋 **Hello {message.from_user.first_name}!**\n\n"
        "💬 **Live Chat Bot**\n\n"
        "**⚡ Features:**\n"
        "• Send messages directly to admin\n"
        "• Get replies from admin instantly\n"
        "• Secure & fast communication\n\n"
        "**📋 How to Use:**\n"
        "• Send any message/file here\n"
        "• It will be forwarded to admin\n"
        "• Wait for admin reply\n"
    )

    try:
        if WELCOME_VIDEO:
            bot.send_video(message.chat.id, WELCOME_VIDEO, caption=welcome_text, reply_markup=kb)
        else:
            bot.send_message(message.chat.id, welcome_text, reply_markup=kb)
    except:
        bot.send_message(message.chat.id, welcome_text, reply_markup=kb)

# ==============================
# VERIFY JOIN CALLBACK
# ==============================
@bot.callback_query_handler(func=lambda call: call.data == "check_join")
def check_join_cb(call):
    if is_subscribed(call.from_user.id):
        bot.answer_callback_query(call.id, "✅ Verified! Send /start again.")
        bot.delete_message(call.message.chat.id, call.message.message_id)
        db.add_user(call.from_user.id, call.from_user.username)
    else:
        bot.answer_callback_query(call.id, "❌ You haven't joined yet!", show_alert=True)

# ==============================
# KEYBOARD BUTTON HANDLERS
# ==============================
@bot.message_handler(func=lambda m: m.text == "📊 Stats")
def stats_button(message):
    u_count = db.count_users()
    b_count = db.count_banned()
    text = f"📊 **Bot Statistics**\n\n👤 **Users:** `{u_count}`\n🚫 **Banned:** `{b_count}`"
    if message.from_user.id == OWNER_ID:
        text += f"\n\n{get_system_status()}"
    bot.reply_to(message, text)

@bot.message_handler(func=lambda m: m.text == "ℹ️ My Info")
def info_button(message):
    u = message.from_user
    text = (f"🆔 **User Info**\n\n👤 Name: `{u.first_name}`\n"
            f"🔖 ID: `{u.id}`\n🔗 Username: @{u.username if u.username else 'None'}\n"
            f"📅 Date: {get_readable_time()}")
    bot.reply_to(message, text)

@bot.message_handler(func=lambda m: m.text == "📢 Channel")
def channel_button(message):
    if CHANNEL_USERNAME:
        ch = CHANNEL_USERNAME.replace('@', '')
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("📢 Join Channel", url=f"https://t.me/{ch}"))
        bot.reply_to(message, f"Join our channel: {CHANNEL_USERNAME}", reply_markup=markup)
    else:
        bot.reply_to(message, "No channel configured.")

@bot.message_handler(func=lambda m: m.text == "❓ Help")
def help_button(message):
    bot.reply_to(message,
        "💬 **How to use this bot:**\n\n"
        "1️⃣ Send any message (text, photo, video, file)\n"
        "2️⃣ Your message goes directly to admin\n"
        "3️⃣ Admin will reply back through the bot\n\n"
        "**Commands:**\n"
        "• /start - Restart the bot\n"
        "• /id - Get your user info\n")

# ==============================
# ADMIN PANEL
# ==============================
@bot.message_handler(func=lambda m: m.text == "🔧 Admin Panel" and m.from_user.id == OWNER_ID)
def admin_panel_btn(message):
    admin_panel(message)

@bot.message_handler(commands=['admin', 'panel'])
def admin_panel(message):
    if message.from_user.id != OWNER_ID:
        return
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("📡 Broadcast Text", callback_data='bc_text'),
        types.InlineKeyboardButton("📸 Broadcast Media", callback_data='bc_media'),
        types.InlineKeyboardButton("🔘 Broadcast + Buttons", callback_data='bc_buttons'),
        types.InlineKeyboardButton("📊 Stats", callback_data='panel_stats'),
        types.InlineKeyboardButton("🚫 Ban User", callback_data='panel_ban'),
        types.InlineKeyboardButton("✅ Unban User", callback_data='panel_unban'),
        types.InlineKeyboardButton("🚧 Maintenance", callback_data='panel_maint'),
        types.InlineKeyboardButton("❌ Close", callback_data='panel_close')
    )
    bot.reply_to(message,
        f"🔐 **ADMIN CONTROL PANEL**\n\n📅 **Time:** `{get_readable_time()}`\n\nSelect an action:",
        reply_markup=markup)

# ==============================
# BROADCAST - TEXT ONLY
# ==============================
@bot.callback_query_handler(func=lambda call: call.data == 'bc_text')
def bc_text_start(call):
    if call.from_user.id != OWNER_ID: return
    msg = bot.send_message(call.message.chat.id, "📨 **Text Broadcast**\n\nSend me the text message to broadcast.\n\nType /cancel to stop.")
    bot.register_next_step_handler(msg, bc_text_confirm)

def bc_text_confirm(message):
    if message.text == '/cancel':
        bot.reply_to(message, "❌ Cancelled.")
        return
    BROADCAST_STATE['type'] = 'text'
    BROADCAST_STATE['msg_id'] = message.message_id
    BROADCAST_STATE['chat_id'] = message.chat.id
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🚀 Send Now", callback_data='broadcast_go'),
               types.InlineKeyboardButton("❌ Cancel", callback_data='panel_close'))
    bot.reply_to(message, "👀 **Preview received!**\n\nSend to ALL users?", reply_markup=markup)

# ==============================
# BROADCAST - MEDIA
# ==============================
@bot.callback_query_handler(func=lambda call: call.data == 'bc_media')
def bc_media_start(call):
    if call.from_user.id != OWNER_ID: return
    msg = bot.send_message(call.message.chat.id, "📸 **Media Broadcast**\n\nSend me photo/video/document with optional caption.\n\nType /cancel to stop.")
    bot.register_next_step_handler(msg, bc_media_confirm)

def bc_media_confirm(message):
    if message.text == '/cancel':
        bot.reply_to(message, "❌ Cancelled.")
        return
    BROADCAST_STATE['type'] = 'media'
    BROADCAST_STATE['msg_id'] = message.message_id
    BROADCAST_STATE['chat_id'] = message.chat.id
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🚀 Send Now", callback_data='broadcast_go'),
               types.InlineKeyboardButton("❌ Cancel", callback_data='panel_close'))
    bot.reply_to(message, "👀 **Preview received!**\n\nSend to ALL users?", reply_markup=markup)

# ==============================
# BROADCAST - WITH INLINE BUTTONS
# ==============================
@bot.callback_query_handler(func=lambda call: call.data == 'bc_buttons')
def bc_buttons_start(call):
    if call.from_user.id != OWNER_ID: return
    msg = bot.send_message(call.message.chat.id,
        "🔘 **Broadcast with Buttons**\n\n"
        "Send me the message (text/photo/video) first.\n\n"
        "Type /cancel to stop.")
    bot.register_next_step_handler(msg, bc_buttons_get_msg)

def bc_buttons_get_msg(message):
    if message.text == '/cancel':
        bot.reply_to(message, "❌ Cancelled.")
        return
    BROADCAST_STATE['type'] = 'buttons'
    BROADCAST_STATE['msg_id'] = message.message_id
    BROADCAST_STATE['chat_id'] = message.chat.id
    msg = bot.send_message(message.chat.id,
        "🔘 **Now send inline buttons**\n\n"
        "Format: `Button Text - URL`\n"
        "One button per line. Example:\n\n"
        "`Visit Site - https://example.com`\n"
        "`Join Channel - https://t.me/channel`\n\n"
        "Type /cancel to stop.")
    bot.register_next_step_handler(msg, bc_buttons_parse)

def bc_buttons_parse(message):
    if message.text == '/cancel':
        bot.reply_to(message, "❌ Cancelled.")
        return
    try:
        markup = types.InlineKeyboardMarkup()
        lines = message.text.strip().split('\n')
        for line in lines:
            parts = line.split(' - ', 1)
            if len(parts) == 2:
                btn_text = parts[0].strip()
                btn_url = parts[1].strip()
                markup.add(types.InlineKeyboardButton(btn_text, url=btn_url))
        BROADCAST_STATE['buttons'] = markup
        confirm_markup = types.InlineKeyboardMarkup()
        confirm_markup.add(
            types.InlineKeyboardButton("🚀 Send Now", callback_data='broadcast_go'),
            types.InlineKeyboardButton("❌ Cancel", callback_data='panel_close'))
        bot.reply_to(message, f"✅ **{len(lines)} button(s) added!**\n\nSend to ALL users?", reply_markup=confirm_markup)
    except Exception as e:
        bot.reply_to(message, f"❌ Error parsing buttons: {e}\n\nUse format: `Button Text - URL`")

# ==============================
# BROADCAST EXECUTOR
# ==============================
@bot.callback_query_handler(func=lambda call: call.data == 'broadcast_go')
def broadcast_execute(call):
    if call.from_user.id != OWNER_ID: return
    bot.delete_message(call.message.chat.id, call.message.message_id)
    status_msg = bot.send_message(call.message.chat.id, "⏳ **Broadcasting...**")

    users = db.get_all_users()
    total = len(users)
    sent = 0
    failed = 0
    src_chat = BROADCAST_STATE.get('chat_id')
    src_msg = BROADCAST_STATE.get('msg_id')
    bc_type = BROADCAST_STATE.get('type', 'text')
    buttons = BROADCAST_STATE.get('buttons', None)

    for user_id in users:
        try:
            if bc_type == 'buttons' and buttons:
                bot.copy_message(user_id, src_chat, src_msg, reply_markup=buttons)
            else:
                bot.copy_message(user_id, src_chat, src_msg)
            sent += 1
            time.sleep(0.05)
        except:
            failed += 1

    bot.edit_message_text(
        f"✅ **Broadcast Complete**\n\n👥 Total: `{total}`\n📨 Sent: `{sent}`\n❌ Failed: `{failed}`",
        chat_id=status_msg.chat.id, message_id=status_msg.message_id)
    BROADCAST_STATE.clear()

# ==============================
# BROADCAST KEYBOARD BUTTON
# ==============================
@bot.message_handler(func=lambda m: m.text == "📡 Broadcast" and m.from_user.id == OWNER_ID)
def broadcast_kb_btn(message):
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("📝 Text Only", callback_data='bc_text'),
        types.InlineKeyboardButton("📸 With Media", callback_data='bc_media'),
        types.InlineKeyboardButton("🔘 With Inline Buttons", callback_data='bc_buttons'),
        types.InlineKeyboardButton("❌ Cancel", callback_data='panel_close')
    )
    bot.reply_to(message, "📡 **Choose Broadcast Type:**", reply_markup=markup)

# ==============================
# PANEL CALLBACKS
# ==============================
@bot.callback_query_handler(func=lambda call: call.data.startswith('panel_'))
def panel_callbacks(call):
    if call.from_user.id != OWNER_ID: return

    if call.data == 'panel_close':
        bot.delete_message(call.message.chat.id, call.message.message_id)

    elif call.data == 'panel_stats':
        u_count = db.count_users()
        b_count = db.count_banned()
        sys_info = get_system_status()
        text = (f"📊 **LIVE STATISTICS**\n\n👤 **Total Users:** `{u_count}`\n"
                f"🚫 **Banned:** `{b_count}`\n--------------------------\n{sys_info}")
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode="Markdown")

    elif call.data == 'panel_maint':
        global MAINTENANCE_MODE
        MAINTENANCE_MODE = not MAINTENANCE_MODE
        status = "ON 🔴" if MAINTENANCE_MODE else "OFF 🟢"
        bot.answer_callback_query(call.id, f"Maintenance is now {status}")
        bot.send_message(OWNER_ID, f"⚠️ **Maintenance Mode:** {status}")

    elif call.data == 'panel_ban':
        msg = bot.send_message(call.message.chat.id, "🚫 Send the User ID to ban:")
        bot.register_next_step_handler(msg, do_ban)

    elif call.data == 'panel_unban':
        msg = bot.send_message(call.message.chat.id, "✅ Send the User ID to unban:")
        bot.register_next_step_handler(msg, do_unban)

def do_ban(message):
    try:
        target_id = int(message.text.strip())
        db.ban_user(target_id)
        bot.reply_to(message, f"🚫 User `{target_id}` **BANNED**.")
        try: bot.send_message(target_id, "🚫 **You have been banned.**")
        except: pass
    except:
        bot.reply_to(message, "⚠️ Invalid user ID.")

def do_unban(message):
    try:
        target_id = int(message.text.strip())
        db.unban_user(target_id)
        bot.reply_to(message, f"✅ User `{target_id}` **UNBANNED**.")
        try: bot.send_message(target_id, "✅ **You have been unbanned!**")
        except: pass
    except:
        bot.reply_to(message, "⚠️ Invalid user ID.")

# ==============================
# BAN/UNBAN COMMANDS
# ==============================
@bot.message_handler(commands=['ban'])
def ban_command(message):
    if message.from_user.id != OWNER_ID: return
    try:
        target_id = int(message.text.split()[1])
        db.ban_user(target_id)
        bot.reply_to(message, f"🚫 User `{target_id}` has been **BANNED**.")
        try: bot.send_message(target_id, "🚫 **You have been banned from using this bot.**")
        except: pass
    except:
        bot.reply_to(message, "⚠️ Usage: `/ban 123456789`")

@bot.message_handler(commands=['unban'])
def unban_command(message):
    if message.from_user.id != OWNER_ID: return
    try:
        target_id = int(message.text.split()[1])
        db.unban_user(target_id)
        bot.reply_to(message, f"✅ User `{target_id}` has been **UNBANNED**.")
        try: bot.send_message(target_id, "✅ **You have been unbanned!**")
        except: pass
    except:
        bot.reply_to(message, "⚠️ Usage: `/unban 123456789`")

# ==============================
# /id command
# ==============================
@bot.message_handler(commands=['id', 'info'])
def user_info_cmd(message):
    u = message.from_user
    text = (f"🆔 **User Info**\n\n👤 Name: `{u.first_name}`\n"
            f"🔖 ID: `{u.id}`\n🔗 Username: @{u.username if u.username else 'None'}\n"
            f"📅 Date: {get_readable_time()}")
    bot.reply_to(message, text)

# ==============================
# ADMIN REPLY TO USER
# ==============================
@bot.message_handler(func=lambda m: m.from_user.id == OWNER_ID and m.reply_to_message,
                     content_types=['text','photo','video','document','voice','sticker','audio','video_note','animation'])
def admin_reply_handler(message):
    try:
        original_text = message.reply_to_message.text or message.reply_to_message.caption or ""
        if "🆔 User ID:" in original_text:
            target_id = int(original_text.split("🆔 User ID: ")[1].split("\n")[0].strip().replace('`',''))
            bot.copy_message(target_id, message.chat.id, message.message_id)
            bot.reply_to(message, "✅ **Reply sent!**")
        else:
            bot.reply_to(message, "⚠️ Reply to a message that contains 'User ID'.")
    except Exception as e:
        bot.reply_to(message, f"❌ Failed: {e}")

# ==============================
# USER MESSAGE -> FORWARD TO ADMIN
# ==============================
@bot.message_handler(func=lambda m: m.chat.type == 'private' and m.from_user.id != OWNER_ID,
                     content_types=['text','photo','video','document','voice','sticker','audio','video_note','animation'])
def forward_to_admin(message):
    user_id = message.chat.id

    if MAINTENANCE_MODE:
        bot.reply_to(message, "🚧 **Maintenance Mode is ON.**")
        return
    if db.is_banned(user_id):
        return

    if not is_subscribed(user_id):
        bot.reply_to(message, f"📢 Please join {CHANNEL_USERNAME} to use this bot.")
        return

    db.add_user(user_id, message.from_user.username)

    try:
        bot.forward_message(OWNER_ID, user_id, message.message_id)

        username = message.from_user.username
        if username:
            clean_username = username.replace("_", "\\_")
            username_display = f"@{clean_username}"
        else:
            username_display = "❌ No Username"

        user_link = f"[{message.from_user.first_name}](tg://user?id={user_id})"

        info_text = (
            f"📩 **INCOMING MESSAGE**\n\n"
            f"👤 **Name:** {user_link}\n"
            f"📛 **Username:** {username_display}\n"
            f"🆔 **User ID:** `{user_id}`\n"
            f"📎 **Type:** `{message.content_type}`\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"↩️ _Reply to THIS message to respond._"
        )

        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("🚫 Ban User", callback_data=f"qban_{user_id}"),
            types.InlineKeyboardButton("ℹ️ User Info", callback_data=f"qinfo_{user_id}")
        )
        bot.send_message(OWNER_ID, info_text, parse_mode="Markdown",
                        disable_web_page_preview=True, reply_markup=markup)

        bot.reply_to(message, "✅ **Message sent to admin!**")
    except Exception as e:
        print(f"Forwarding Error: {e}")

# ==============================
# QUICK ACTION CALLBACKS
# ==============================
@bot.callback_query_handler(func=lambda call: call.data.startswith('qban_'))
def quick_ban(call):
    if call.from_user.id != OWNER_ID: return
    target_id = int(call.data.split('_')[1])
    db.ban_user(target_id)
    bot.answer_callback_query(call.id, f"User {target_id} BANNED!")
    try: bot.send_message(target_id, "🚫 **You have been banned.**")
    except: pass

@bot.callback_query_handler(func=lambda call: call.data.startswith('qinfo_'))
def quick_info(call):
    if call.from_user.id != OWNER_ID: return
    target_id = int(call.data.split('_')[1])
    try:
        chat = bot.get_chat(target_id)
        text = (f"ℹ️ **User Details**\n\n"
                f"👤 Name: `{chat.first_name}`\n"
                f"🔖 ID: `{chat.id}`\n"
                f"🔗 Username: @{chat.username if chat.username else 'None'}")
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, text)
    except:
        bot.answer_callback_query(call.id, "Could not fetch user info.")

# ==============================
# BOT STARTUP
# ==============================
def start_bot():
    print("--------------------------------------")
    print(f"   Live Chat Bot ONLINE")
    print(f"   Owner ID: {OWNER_ID}")
    print("--------------------------------------")

    try:
        bot.send_message(OWNER_ID, "🟢 **Bot is now ONLINE!**")
    except:
        print("Could not notify owner.")

    while True:
        try:
            bot.infinity_polling(timeout=10, long_polling_timeout=5)
        except Exception as e:
            print(f"Connection Error: {e}")
            time.sleep(5)

if __name__ == '__main__':
    start_bot()
