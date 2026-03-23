import telebot
from telebot import types
import sqlite3
import os
from datetime import datetime

# --- CONFIGURATION ---
API_TOKEN = '8409089481:AAFc-8I3Eox_dXi2SW54ZPCiQkuqAqNfnwg'
ADMIN_ID = 5006774678 
DB_NAME = 'pro_bot.db'
MIN_WITHDRAW = 50

bot = telebot.TeleBot(API_TOKEN)

# --- DATABASE SETUP ---
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY, 
        username TEXT, 
        first_name TEXT,
        balance REAL DEFAULT 0.0
    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY, 
        value TEXT
    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS withdraws (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        user_id INTEGER, 
        amount REAL, 
        method TEXT, 
        number TEXT, 
        status TEXT DEFAULT 'pending'
    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS submissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        file_id TEXT,
        file_type TEXT,
        status TEXT DEFAULT 'pending',
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS reports (
        user_id INTEGER PRIMARY KEY,
        file_id TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS help_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        message_id TEXT,
        message_type TEXT,
        text_content TEXT,
        status TEXT DEFAULT 'unread',
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Default Settings
    cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('prices', 'এখনো কোনো প্রাইজ সেট করা হয়নি।')")
    cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('bkash_status', 'ON')")
    cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('rocket_status', 'ON')")
    
    conn.commit()
    conn.close()

def get_user(user_id=None, username=None):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    if user_id:
        cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    elif username:
        username = username.replace('@', '').lower()
        cursor.execute("SELECT * FROM users WHERE LOWER(username) = ?", (username,))
    user = cursor.fetchone()
    conn.close()
    return user

def add_user(user_id, username, first_name):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    username = username.lower() if username else "nousername"
    cursor.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,))
    exists = cursor.fetchone()
    cursor.execute("INSERT OR IGNORE INTO users (user_id, username, first_name) VALUES (?, ?, ?)", (user_id, username, first_name))
    cursor.execute("UPDATE users SET username = ?, first_name = ? WHERE user_id = ?", (username, first_name, user_id))
    conn.commit()
    conn.close()
    return not exists

def update_balance(user_id, amount):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

def set_balance(user_id, amount):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET balance = ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

def get_setting(key):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None

def set_setting(key, value):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE settings SET value = ? WHERE key = ?", (value, key))
    conn.commit()
    conn.close()

def add_withdraw(user_id, amount, method, number):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO withdraws (user_id, amount, method, number) VALUES (?, ?, ?, ?)", (user_id, amount, method, number))
    conn.commit()
    conn.close()

def get_all_users():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()
    conn.close()
    return users

def get_pending_withdraws():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM withdraws WHERE status = 'pending'")
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_user_withdraws(user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT amount, method, number, status FROM withdraws WHERE user_id = ? ORDER BY id DESC", (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_total_withdrawn(user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT SUM(amount) FROM withdraws WHERE user_id = ? AND status = 'success'", (user_id,))
    total = cursor.fetchone()[0]
    conn.close()
    return total if total else 0.0

def get_total_received_files(user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM submissions WHERE user_id = ? AND status = 'received'", (user_id,))
    count = cursor.fetchone()[0]
    conn.close()
    return count if count else 0

def update_withdraw_status(wd_id, status):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE withdraws SET status = ? WHERE id = ?", (status, wd_id))
    conn.commit()
    conn.close()

def save_submission(user_id, file_id, file_type):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO submissions (user_id, file_id, file_type) VALUES (?, ?, ?)", (user_id, file_id, file_type))
    conn.commit()
    conn.close()

def get_user_submissions(user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT file_id, file_type, timestamp, status FROM submissions WHERE user_id = ? ORDER BY id DESC LIMIT 5", (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_pending_submissions():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id, user_id, file_id, file_type, timestamp FROM submissions WHERE status = 'pending'")
    rows = cursor.fetchall()
    conn.close()
    return rows

def update_submission_status(sub_id, status):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE submissions SET status = ? WHERE id = ?", (status, sub_id))
    conn.commit()
    conn.close()

def save_report(user_id, file_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO reports (user_id, file_id, timestamp) VALUES (?, ?, CURRENT_TIMESTAMP)", (user_id, file_id))
    conn.commit()
    conn.close()

def get_report(user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT file_id FROM reports WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None

def save_help_message(user_id, message_id, message_type, text_content=None):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO help_messages (user_id, message_id, message_type, text_content) VALUES (?, ?, ?, ?)", (user_id, message_id, message_type, text_content))
    conn.commit()
    conn.close()

def get_unread_help_messages():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id, user_id, message_id, message_type, text_content, timestamp FROM help_messages WHERE status = 'unread'")
    rows = cursor.fetchall()
    conn.close()
    return rows

def mark_help_message_read(msg_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE help_messages SET status = 'read' WHERE id = ?", (msg_id,))
    conn.commit()
    conn.close()

# --- UI DESIGN ---
def main_menu(user_id):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn1 = types.KeyboardButton("💎 প্রাইজ লিস্ট")
    btn2 = types.KeyboardButton("👤 আমার প্রোফাইল")
    btn3 = types.KeyboardButton("📤 ফাইল জমা দিন")
    btn4 = types.KeyboardButton("💸 টাকা উত্তোলন")
    btn5 = types.KeyboardButton("📊 রিপোর্ট দেখুন")
    btn6 = types.KeyboardButton("📜 পেমেন্ট হিস্টরি")
    btn7 = types.KeyboardButton("⏳ পেন্ডিং ফাইল")
    btn8 = types.KeyboardButton("📞 এডমিন হেল্প")
    markup.add(btn1, btn2, btn3, btn4, btn5, btn6, btn7, btn8)
    if user_id == ADMIN_ID:
        btn_admin = types.KeyboardButton("🛠 এডমিন প্যানেল")
        markup.add(btn_admin)
    return markup

def admin_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn1 = types.KeyboardButton("💳 পেমেন্ট রিকোয়েস্ট")
    btn2 = types.KeyboardButton("📝 প্রাইজ সেট করুন")
    btn3 = types.KeyboardButton("👤 ইউজার কন্ট্রোল")
    btn4 = types.KeyboardButton("👥 সকল ইউজার দেখুন")
    btn5 = types.KeyboardButton("📩 মেসেজ পাঠান")
    btn6 = types.KeyboardButton("🖼 রিপোর্ট পাঠান (ছবি)")
    btn7 = types.KeyboardButton("📢 সকল ইউজারকে বার্তা")
    btn8 = types.KeyboardButton("⚙️ মেথড কন্ট্রোল")
    btn9 = types.KeyboardButton("📁 জমা দেওয়া ফাইল")
    btn10 = types.KeyboardButton("⏰ টাইম ফাইল জমা বার্তা")
    btn11 = types.KeyboardButton("💬 ইউজার মেসেজ")
    btn_add_bal = types.KeyboardButton("➕ ব্যালেন্স যোগ করুন")
    btn_back = types.KeyboardButton("🔙 প্রধান মেনু")
    markup.add(btn1, btn2, btn3, btn4, btn5, btn6, btn7, btn8, btn9, btn10, btn11, btn_add_bal, btn_back)
    return markup

def back_button():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("🔙 প্রধান মেনু"))
    return markup

# --- BOT LOGIC ---
init_db()
user_states = {}

@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    username = message.from_user.username if message.from_user.username else "NoUsername"
    first_name = message.from_user.first_name if message.from_user.first_name else "NoName"
    is_new = add_user(user_id, username, first_name)
    user_states[user_id] = None
    
    if is_new:
        admin_notify = (
            f"🆕 **নতুন ইউজার জয়েন করেছে!**\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 নাম: **{first_name}**\n"
            f"🆔 আইডি: `{user_id}`\n"
            f"🔗 ইউজারনেম: @{username}\n"
            f"━━━━━━━━━━━━━━━━━━━━"
        )
        try:
            bot.send_message(ADMIN_ID, admin_notify, parse_mode="Markdown")
        except: pass

    welcome_text = (
        f"🌟 **স্বাগতম, {first_name}!** 🌟\n\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "🚀 **আমাদের প্রিমিয়াম সার্ভিসে আপনাকে স্বাগতম।**\n"
        "এখানে আপনি আপনার ফাইল জমা দিয়ে আয় করতে পারেন এবং দ্রুত পেমেন্ট নিতে পারেন।\n\n"
        "👇 **নিচের মেনু থেকে আপনার প্রয়োজনীয় অপশনটি বেছে নিন:**\n"
        "━━━━━━━━━━━━━━━━━━━━"
    )
    welcome_image = "https://i.ibb.co/LzN9XzZ/welcome-banner.jpg"
    try:
        bot.send_photo(message.chat.id, welcome_image, caption=welcome_text, reply_markup=main_menu(user_id), parse_mode="Markdown")
    except:
        bot.send_message(message.chat.id, welcome_text, reply_markup=main_menu(user_id), parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "🔙 প্রধান মেনু")
def go_home(message):
    user_id = message.from_user.id
    user_states[user_id] = None
    bot.send_message(message.chat.id, "🏠 **আপনি এখন প্রধান মেনুতে আছেন।**", reply_markup=main_menu(user_id), parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "💎 প্রাইজ লিস্ট")
def show_prices(message):
    prices = get_setting('prices')
    text = (
        "💎 **বর্তমান প্রাইজ লিস্ট** 💎\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        f"✨ {prices}\n\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "📢 *প্রাইজ যেকোনো সময় পরিবর্তন হতে পারে।*"
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=back_button())

@bot.message_handler(func=lambda message: message.text == "👤 আমার প্রোফাইল")
def show_balance(message):
    user_id = message.from_user.id
    user = get_user(user_id=user_id)
    if user:
        balance = user[3]
        first_name = user[2]
        total_withdrawn = get_total_withdrawn(user_id)
        total_received_files = get_total_received_files(user_id)
        
        text = (
            "👤 **আপনার প্রোফাইল ডিটেইলস**\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 **নাম:** {first_name}\n"
            f"🆔 **আইডি:** `{user_id}`\n\n"
            f"💰 **বর্তমান ব্যালেন্স:**\n"
            f"┏━━━━━━━━━━━━━━━━━━┓\n"
            f"┃  💵 **{balance:.2f} টাকা**\n"
            f"┗━━━━━━━━━━━━━━━━━━┛\n\n"
            f"💸 **মোট উত্তোলন:** {total_withdrawn:.2f} টাকা\n"
            f"📁 **রিসিভ করা ফাইল:** {total_received_files} টি\n"
            "━━━━━━━━━━━━━━━━━━━━"
        )
        bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=back_button())

@bot.message_handler(func=lambda message: message.text == "📤 ফাইল জমা দিন")
def submit_file_start(message):
    user_states[message.from_user.id] = 'awaiting_file'
    bot.send_message(message.chat.id, "📤 **আপনার ফাইলটি (ছবি/ভিডিও/ডকুমেন্ট) এখানে পাঠান:**", reply_markup=back_button(), parse_mode="Markdown")

@bot.message_handler(content_types=['photo', 'video', 'document'], func=lambda message: user_states.get(message.from_user.id) == 'awaiting_file')
def handle_file_submission(message):
    user_id = message.from_user.id
    file_id = None
    file_type = None
    if message.photo:
        file_id = message.photo[-1].file_id
        file_type = 'photo'
    elif message.video:
        file_id = message.video.file_id
        file_type = 'video'
    elif message.document:
        file_id = message.document.file_id
        file_type = 'document'
    if file_id:
        save_submission(user_id, file_id, file_type)
        bot.send_message(message.chat.id, "✅ **আপনার ফাইলটি সফলভাবে জমা হয়েছে!**\nএডমিন চেক করার পর আপনার ব্যালেন্স যোগ করে দেওয়া হবে।", reply_markup=main_menu(user_id), parse_mode="Markdown")
        user_states[user_id] = None
        admin_text = f"📩 **নতুন ফাইল জমা পড়েছে!**\n👤 ইউজার: {message.from_user.first_name}\n🆔 আইডি: `{user_id}`"
        bot.send_message(ADMIN_ID, admin_text, parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "📞 এডমিন হেল্প")
def admin_help_start(message):
    user_states[message.from_user.id] = 'awaiting_help_msg'
    bot.send_message(message.chat.id, "📞 **এডমিনকে বার্তা পাঠান:**\n\nআপনি এখানে আপনার সমস্যা লিখে পাঠাতে পারেন অথবা ভয়েস মেসেজ দিতে পারেন। এডমিন আপনার মেসেজটি দেখে রিপ্লাই দিবে।", reply_markup=back_button(), parse_mode="Markdown")

@bot.message_handler(content_types=['text', 'voice'], func=lambda message: user_states.get(message.from_user.id) == 'awaiting_help_msg')
def handle_help_message(message):
    user_id = message.from_user.id
    if message.text == "🔙 প্রধান মেনু":
        go_home(message)
        return
    
    if message.content_type == 'text':
        save_help_message(user_id, None, 'text', message.text)
    elif message.content_type == 'voice':
        save_help_message(user_id, message.voice.file_id, 'voice', None)
    
    bot.send_message(message.chat.id, "✅ **আপনার মেসেজটি এডমিনের কাছে পাঠানো হয়েছে।**\nএডমিন ফ্রি হয়ে আপনাকে রিপ্লাই দিবে।", reply_markup=main_menu(user_id), parse_mode="Markdown")
    user_states[user_id] = None
    
    # Notify Admin
    admin_text = f"💬 **নতুন হেল্প মেসেজ এসেছে!**\n👤 ইউজার: {message.from_user.first_name}\n🆔 আইডি: `{user_id}`"
    bot.send_message(ADMIN_ID, admin_text, parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "💸 টাকা উত্তোলন")
def withdraw_start(message):
    user = get_user(user_id=message.from_user.id)
    if user[3] < MIN_WITHDRAW:
        bot.send_message(message.chat.id, f"❌ আপনার ব্যালেন্স পর্যাপ্ত নয়। সর্বনিম্ন উত্তোলন **{MIN_WITHDRAW} টাকা**।", parse_mode="Markdown")
        return
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    bkash = get_setting('bkash_status')
    rocket = get_setting('rocket_status')
    if bkash == 'ON': markup.add(types.KeyboardButton("bKash"))
    if rocket == 'ON': markup.add(types.KeyboardButton("Rocket"))
    markup.add(types.KeyboardButton("🔙 প্রধান মেনু"))
    user_states[message.from_user.id] = 'awaiting_withdraw_method'
    bot.send_message(message.chat.id, "🏦 **টাকা উত্তোলনের মেথড বেছে নিন:**", reply_markup=markup, parse_mode="Markdown")

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id) == 'awaiting_withdraw_method')
def withdraw_method(message):
    if message.text in ["bKash", "Rocket"]:
        user_states[message.from_user.id] = f'awaiting_withdraw_amount_{message.text}'
        bot.send_message(message.chat.id, f"💰 কত টাকা উত্তোলন করতে চান লিখুন (সর্বনিম্ন {MIN_WITHDRAW}):", reply_markup=back_button())
    else:
        bot.send_message(message.chat.id, "❌ সঠিক মেথড বেছে নিন।")

@bot.message_handler(func=lambda message: str(user_states.get(message.from_user.id)).startswith('awaiting_withdraw_amount_'))
def withdraw_amount(message):
    try:
        amount = float(message.text)
        user = get_user(user_id=message.from_user.id)
        if amount < MIN_WITHDRAW:
            bot.send_message(message.chat.id, f"❌ সর্বনিম্ন উত্তোলন {MIN_WITHDRAW} টাকা।")
            return
        if amount > user[3]:
            bot.send_message(message.chat.id, "❌ আপনার ব্যালেন্স পর্যাপ্ত নয়।")
            return
        method = user_states[message.from_user.id].split('_')[-1]
        user_states[message.from_user.id] = f'awaiting_withdraw_number_{method}_{amount}'
        bot.send_message(message.chat.id, f"📱 আপনার {method} নাম্বারটি দিন:", reply_markup=back_button())
    except ValueError:
        bot.send_message(message.chat.id, "❌ সঠিক সংখ্যা লিখুন।")

@bot.message_handler(func=lambda message: str(user_states.get(message.from_user.id)).startswith('awaiting_withdraw_number_'))
def withdraw_final(message):
    state_parts = user_states[message.from_user.id].split('_')
    method = state_parts[3]
    amount = float(state_parts[4])
    number = message.text
    user_id = message.from_user.id
    user_name = message.from_user.first_name
    update_balance(user_id, -amount)
    add_withdraw(user_id, amount, method, number)
    bot.send_message(message.chat.id, "✅ **আপনার উইথড্র রিকোয়েস্টটি সফলভাবে জমা হয়েছে!**\nখুব শীঘ্রই পেমেন্ট করা হবে।", reply_markup=main_menu(user_id), parse_mode="Markdown")
    user_states[user_id] = None
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM withdraws WHERE user_id = ? ORDER BY id DESC LIMIT 1", (user_id,))
    wd_id = cursor.fetchone()[0]
    conn.close()
    markup = types.InlineKeyboardMarkup()
    btn_yes = types.InlineKeyboardButton("✅ সাকসেস", callback_data=f"wd_yes_{user_id}_{amount}_{wd_id}")
    btn_no = types.InlineKeyboardButton("❌ বাতিল", callback_data=f"wd_no_{user_id}_{amount}_{wd_id}")
    markup.add(btn_yes, btn_no)
    text = (
        f"💰 **পেমেন্ট রিকোয়েস্ট**\n"
        f"━━━━━━━━━━━━━━━\n"
        f"👤 নাম: **{user_name}**\n"
        f"🆔 আইডি: `{user_id}`\n"
        f"💵 পরিমাণ: **{amount} টাকা**\n"
        f"🏦 মেথড: {method}\n"
        f"📱 নাম্বার: `{number}`\n"
        f"━━━━━━━━━━━━━━━"
    )
    bot.send_message(ADMIN_ID, text, reply_markup=markup, parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "📊 রিপোর্ট দেখুন")
def show_report(message):
    file_id = get_report(message.from_user.id)
    if file_id:
        bot.send_photo(message.chat.id, file_id, caption="📊 **আপনার বর্তমান রিপোর্ট**", parse_mode="Markdown")
    else:
        bot.send_message(message.chat.id, "❌ আপনার কোনো রিপোর্ট এখনো জমা হয়নি।")

@bot.message_handler(func=lambda message: message.text == "📜 পেমেন্ট হিস্টরি")
def show_history(message):
    rows = get_user_withdraws(message.from_user.id)
    if not rows:
        bot.send_message(message.chat.id, "❌ আপনার কোনো পেমেন্ট হিস্টরি নেই।")
        return
    text = "📜 **আপনার সকল পেমেন্ট হিস্টরি:**\n\n"
    for r in rows:
        status_icon = "✅" if r[3] == 'success' else "⏳" if r[3] == 'pending' else "❌"
        text += f"{status_icon} {r[0]} টাকা ({r[1]}) - {r[3].capitalize()}\n"
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "⏳ পেন্ডিং ফাইল")
def show_pending_files(message):
    rows = get_user_submissions(message.from_user.id)
    if not rows:
        bot.send_message(message.chat.id, "❌ আপনার কোনো পেন্ডিং ফাইল নেই।")
        return
    text = "⏳ **আপনার শেষ ৫টি ফাইলের অবস্থা:**\n\n"
    for r in rows:
        status_icon = "✅" if r[3] == 'received' else "⏳" if r[3] == 'pending' else "❌"
        text += f"{status_icon} {r[1].capitalize()} - {r[2]} - {r[3].capitalize()}\n"
    bot.send_message(message.chat.id, text, parse_mode="Markdown")

# --- ADMIN PANEL ---
@bot.message_handler(func=lambda message: message.text == "🛠 এডমিন প্যানেল" and message.from_user.id == ADMIN_ID)
def admin_panel(message):
    bot.send_message(ADMIN_ID, "🛠 **এডমিন প্যানেলে স্বাগতম:**", reply_markup=admin_menu(), parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "💳 পেমেন্ট রিকোয়েস্ট" and message.from_user.id == ADMIN_ID)
def admin_view_withdraws(message):
    rows = get_pending_withdraws()
    if not rows:
        bot.send_message(ADMIN_ID, "✅ কোনো পেন্ডিং পেমেন্ট রিকোয়েস্ট নেই।")
        return
    for r in rows:
        wd_id, user_id, amount, method, number, status = r
        markup = types.InlineKeyboardMarkup()
        btn_yes = types.InlineKeyboardButton("✅ সাকসেস", callback_data=f"wd_yes_{user_id}_{amount}_{wd_id}")
        btn_no = types.InlineKeyboardButton("❌ বাতিল", callback_data=f"wd_no_{user_id}_{amount}_{wd_id}")
        markup.add(btn_yes, btn_no)
        text = f"💰 আইডি: `{wd_id}`\n👤 ইউজার: `{user_id}`\n💵 পরিমাণ: {amount}\n🏦 মেথড: {method}\n📱 নাম্বার: `{number}`"
        bot.send_message(ADMIN_ID, text, reply_markup=markup, parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "📁 জমা দেওয়া ফাইল" and message.from_user.id == ADMIN_ID)
def admin_view_submissions(message):
    rows = get_pending_submissions()
    if not rows:
        bot.send_message(ADMIN_ID, "✅ কোনো পেন্ডিং ফাইল নেই।")
        return
    for r in rows:
        sub_id, user_id, file_id, file_type, timestamp = r
        markup = types.InlineKeyboardMarkup()
        btn_yes = types.InlineKeyboardButton("✅ রিসিভ", callback_data=f"sub_yes_{user_id}_{sub_id}")
        btn_no = types.InlineKeyboardButton("❌ রিজেক্ট", callback_data=f"sub_no_{user_id}_{sub_id}")
        markup.add(btn_yes, btn_no)
        caption = f"📁 ফাইল আইডি: `{sub_id}`\n👤 ইউজার: `{user_id}`\n⏰ সময়: {timestamp}"
        if file_type == 'photo':
            bot.send_photo(ADMIN_ID, file_id, caption=caption, reply_markup=markup, parse_mode="Markdown")
        elif file_type == 'video':
            bot.send_video(ADMIN_ID, file_id, caption=caption, reply_markup=markup, parse_mode="Markdown")
        elif file_type == 'document':
            bot.send_document(ADMIN_ID, file_id, caption=caption, reply_markup=markup, parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "💬 ইউজার মেসেজ" and message.from_user.id == ADMIN_ID)
def admin_view_help_messages(message):
    rows = get_unread_help_messages()
    if not rows:
        bot.send_message(ADMIN_ID, "✅ কোনো নতুন মেসেজ নেই।")
        return
    for r in rows:
        msg_id, user_id, file_id, msg_type, text_content, timestamp = r
        user = get_user(user_id=user_id)
        user_name = user[2] if user else "Unknown"
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("✅ পড়া হয়েছে", callback_data=f"help_read_{msg_id}"))
        markup.add(types.InlineKeyboardButton(f"📩 রিপ্লাই দিন ({user_name})", callback_data=f"reply_file_{user_id}"))
        
        info_text = f"💬 **ইউজার মেসেজ**\n👤 নাম: **{user_name}**\n🆔 আইডি: `{user_id}`\n⏰ সময়: {timestamp}\n━━━━━━━━━━━━━━━\n"
        if msg_type == 'text':
            bot.send_message(ADMIN_ID, info_text + f"📝 বার্তা: {text_content}", reply_markup=markup, parse_mode="Markdown")
        elif msg_type == 'voice':
            bot.send_message(ADMIN_ID, info_text + "🎤 ভয়েস মেসেজ:", parse_mode="Markdown")
            bot.send_voice(ADMIN_ID, file_id, reply_markup=markup)

@bot.message_handler(func=lambda message: message.text == "⏰ টাইম ফাইল জমা বার্তা" and message.from_user.id == ADMIN_ID)
def admin_set_time_msg(message):
    user_states[ADMIN_ID] = 'admin_input_time'
    bot.send_message(ADMIN_ID, "⏰ **ফাইল জমা দেওয়ার সময়টি লিখে পাঠান:**\n(যেমন: রাত ১০টা)", reply_markup=back_button(), parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "⚙️ মেথড কন্ট্রোল" and message.from_user.id == ADMIN_ID)
def admin_method_control(message):
    bkash = get_setting('bkash_status')
    rocket = get_setting('rocket_status')
    markup = types.InlineKeyboardMarkup(row_width=1)
    btn_bkash = types.InlineKeyboardButton(f"bKash: {bkash} (ক্লিক করুন)", callback_data="toggle_bkash")
    btn_rocket = types.InlineKeyboardButton(f"Rocket: {rocket} (ক্লিক করুন)", callback_data="toggle_rocket")
    markup.add(btn_bkash, btn_rocket)
    bot.send_message(ADMIN_ID, "⚙️ **পেমেন্ট মেথড অন/অফ করুন:**", reply_markup=markup, parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "📝 প্রাইজ সেট করুন" and message.from_user.id == ADMIN_ID)
def admin_set_price_start(message):
    user_states[ADMIN_ID] = 'admin_setting_price'
    bot.send_message(message.chat.id, "⌨️ নতুন প্রাইজ লিস্টটি লিখে পাঠান:", reply_markup=back_button())

@bot.message_handler(func=lambda message: message.text == "👤 ইউজার কন্ট্রোল" and message.from_user.id == ADMIN_ID)
def admin_user_control_start(message):
    user_states[ADMIN_ID] = 'admin_input_username_or_id'
    bot.send_message(message.chat.id, "🔍 ইউজারের **টেলিগ্রাম ইউজারনেম** (যেমন: @username) অথবা **আইডি** দিন:", reply_markup=back_button())

@bot.message_handler(func=lambda message: message.text == "📩 মেসেজ পাঠান" and message.from_user.id == ADMIN_ID)
def admin_send_message_start(message):
    user_states[ADMIN_ID] = 'admin_msg_input_id'
    bot.send_message(message.chat.id, "🆔 যে ইউজারকে মেসেজ পাঠাতে চান তার **আইডি** দিন:", reply_markup=back_button())

@bot.message_handler(func=lambda message: message.text == "🖼 রিপোর্ট পাঠান (ছবি)" and message.from_user.id == ADMIN_ID)
def admin_send_report_start(message):
    user_states[ADMIN_ID] = 'admin_report_input_id'
    bot.send_message(message.chat.id, "🆔 যে ইউজারকে রিপোর্ট (ছবি) পাঠাতে চান তার **আইডি** দিন:", reply_markup=back_button())

@bot.message_handler(func=lambda message: message.text == "📢 সকল ইউজারকে বার্তা" and message.from_user.id == ADMIN_ID)
def admin_broadcast_start(message):
    user_states[ADMIN_ID] = 'admin_broadcast_input'
    bot.send_message(message.chat.id, "📢 সকল ইউজারকে কি বার্তা পাঠাতে চান তা পাঠান (টেক্সট/ছবি/ভয়েস/ভিডিও):", reply_markup=back_button())

@bot.message_handler(func=lambda message: message.text == "➕ ব্যালেন্স যোগ করুন" and message.from_user.id == ADMIN_ID)
def admin_direct_add_balance_start(message):
    user_states[ADMIN_ID] = 'admin_direct_add_bal_id'
    bot.send_message(message.chat.id, "🆔 যে ইউজারের ব্যালেন্স অ্যাড করতে চান তার **আইডি** দিন:", reply_markup=back_button(), parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "👥 সকল ইউজার দেখুন" and message.from_user.id == ADMIN_ID)
def admin_view_all_users(message):
    users = get_all_users()
    if not users:
        bot.send_message(ADMIN_ID, "❌ কোনো ইউজার পাওয়া যায়নি।")
        return
    for u in users:
        user_id, username, first_name, balance = u[0], u[1], u[2], u[3]
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton(text=f"➕ ব্যালেন্স যোগ করুন ({first_name})", callback_data=f"add_bal_{user_id}"))
        text = f"👤 নাম: **{first_name}**\n🆔 আইডি: `{user_id}`\n💰 ব্যালেন্স: {balance} টাকা\n━━━━━━━━━━━━━━━"
        bot.send_message(ADMIN_ID, text, reply_markup=markup, parse_mode="Markdown")
    bot.send_message(ADMIN_ID, "✅ সকল ইউজার দেখানো হয়েছে।", reply_markup=admin_menu())

@bot.callback_query_handler(func=lambda call: True)
def callback_query(call):
    if call.data == "toggle_bkash":
        current = get_setting('bkash_status')
        new = 'OFF' if current == 'ON' else 'ON'
        set_setting('bkash_status', new)
        bot.answer_callback_query(call.id, f"bKash {new} করা হয়েছে।")
        admin_method_control(call.message)
        bot.delete_message(ADMIN_ID, call.message.message_id)
    elif call.data == "toggle_rocket":
        current = get_setting('rocket_status')
        new = 'OFF' if current == 'ON' else 'ON'
        set_setting('rocket_status', new)
        bot.answer_callback_query(call.id, f"Rocket {new} করা হয়েছে।")
        admin_method_control(call.message)
        bot.delete_message(ADMIN_ID, call.message.message_id)
    elif call.data.startswith("sub_yes_"):
        parts = call.data.split('_')
        target_id, sub_id = parts[2], parts[3]
        update_submission_status(sub_id, 'received')
        bot.send_message(target_id, "✅ **আপনার ফাইলটি রিসিভ করা হয়েছে।**")
        bot.edit_message_caption(f"✅ ইউজার `{target_id}` এর ফাইলটি রিসিভ করা হয়েছে।", ADMIN_ID, call.message.message_id)
        bot.answer_callback_query(call.id, "ফাইল রিসিভ করা হয়েছে")
    elif call.data.startswith("sub_no_"):
        parts = call.data.split('_')
        target_id, sub_id = parts[2], parts[3]
        update_submission_status(sub_id, 'rejected')
        bot.send_message(target_id, "❌ **আপনার ফাইলটি রিসিভ করা হয়নি।**")
        bot.edit_message_caption(f"❌ ইউজার `{target_id}` এর ফাইলটি রিজেক্ট করা হয়েছে।", ADMIN_ID, call.message.message_id)
        bot.answer_callback_query(call.id, "ফাইল রিজেক্ট করা হয়েছে")
    elif call.data.startswith("help_read_"):
        msg_id = call.data.split('_')[2]
        mark_help_message_read(msg_id)
        bot.answer_callback_query(call.id, "মেসেজটি পড়া হয়েছে হিসেবে চিহ্নিত করা হয়েছে।")
        bot.delete_message(ADMIN_ID, call.message.message_id)
    elif call.data.startswith("ctrl_user_"):
        target_id = call.data.split('_')[2]
        user = get_user(user_id=target_id)
        user_name = user[2] if user else "Unknown"
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(
            types.InlineKeyboardButton("➕ ব্যালেন্স যোগ (Add)", callback_data=f"add_bal_{target_id}"),
            types.InlineKeyboardButton("➖ ব্যালেন্স কমান (Cut)", callback_data=f"sub_bal_{target_id}"),
            types.InlineKeyboardButton("✏️ ব্যালেন্স সেট (Set)", callback_data=f"set_bal_{target_id}"),
            types.InlineKeyboardButton("📤 রিপোর্ট পাঠান (ফাইল)", callback_data=f"reply_file_{target_id}")
        )
        bot.send_message(ADMIN_ID, f"⚙️ ইউজার **{user_name}** (`{target_id}`) এর জন্য কি করতে চান?", reply_markup=markup, parse_mode="Markdown")
    elif call.data.startswith("add_bal_") or call.data.startswith("sub_bal_") or call.data.startswith("set_bal_"):
        action = "add" if "add_bal_" in call.data else "sub" if "sub_bal_" in call.data else "set"
        target_id = call.data.split('_')[2]
        user_states[ADMIN_ID] = f'admin_input_balance_{action}_{target_id}'
        msg = "💰 নতুন ব্যালেন্স কত টাকা সেট করতে চান লিখুন:" if action == "set" else "💰 কত টাকা **যোগ** করতে চান লিখুন:" if action == "add" else "💰 কত টাকা **কেটে নিতে** চান লিখুন:"
        bot.send_message(ADMIN_ID, msg, reply_markup=back_button(), parse_mode="Markdown")
    elif call.data.startswith("reply_file_"):
        target_id = call.data.split('_')[2]
        user_states[ADMIN_ID] = f'admin_replying_file_{target_id}'
        bot.send_message(ADMIN_ID, f"✍️ ইউজার `{target_id}` কে কি জানাতে চান?", reply_markup=back_button())
    elif call.data.startswith("wd_yes_"):
        parts = call.data.split('_')
        target_id, amount, wd_id = parts[2], parts[3], parts[4]
        update_withdraw_status(wd_id, 'success')
        bot.send_message(target_id, f"✅ **অভিনন্দন!** আপনার `{amount} টাকা` পেমেন্ট সফলভাবে সম্পন্ন হয়েছে।")
        bot.edit_message_text(f"✅ ইউজার `{target_id}` এর {amount} টাকার পেমেন্ট সাকসেসফুল করা হয়েছে।", ADMIN_ID, call.message.message_id)
        bot.answer_callback_query(call.id, "পেমেন্ট সাকসেস")
    elif call.data.startswith("wd_no_"):
        parts = call.data.split('_')
        target_id, amount, wd_id = parts[2], float(parts[3]), parts[4]
        update_withdraw_status(wd_id, 'rejected')
        update_balance(target_id, amount)
        bot.send_message(target_id, f"❌ **দুঃখিত!** আপনার `{amount} টাকা` পেমেন্ট রিকোয়েস্টটি বাতিল করা হয়েছে এবং ব্যালেন্স ফেরত দেওয়া হয়েছে।")
        bot.edit_message_text(f"❌ ইউজার `{target_id}` এর {amount} টাকার রিকোয়েস্ট ক্যানসেল করা হয়েছে।", ADMIN_ID, call.message.message_id)
        bot.answer_callback_query(call.id, "পেমেন্ট ক্যানসেল")

@bot.message_handler(func=lambda message: message.from_user.id == ADMIN_ID, content_types=['text', 'photo', 'video', 'voice', 'audio', 'document'])
def admin_inputs(message):
    state = user_states.get(ADMIN_ID)
    if not state: return
    if state == 'admin_setting_price':
        set_setting('prices', message.text)
        bot.send_message(ADMIN_ID, "✅ প্রাইজ আপডেট সফল!", reply_markup=admin_menu())
        user_states[ADMIN_ID] = None
    elif state == 'admin_input_time':
        time_val = message.text
        users = get_all_users()
        broadcast_text = (
            f"📢 **ফাইল জমা দেওয়ার সময় হয়ে গেছে!**\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"⏰ সময়: **{time_val}**\n\n"
            f"🚀 আপনারা সকলে দ্রুত ফাইল জমা দিন। টাইম ওভার হলে ফাইলটি রিসিভ করা হবে না।\n"
            f"━━━━━━━━━━━━━━━━━━━━"
        )
        count = 0
        for u in users:
            try:
                bot.send_message(u[0], broadcast_text, parse_mode="Markdown")
                count += 1
            except: pass
        bot.send_message(ADMIN_ID, f"✅ সফলভাবে {count} জন ইউজারকে টাইম মেসেজ পাঠানো হয়েছে।", reply_markup=admin_menu())
        user_states[ADMIN_ID] = None
    elif state == 'admin_input_username_or_id':
        target = message.text
        user = get_user(user_id=int(target)) if target.isdigit() else get_user(username=target)
        if user:
            target_id = user[0]
            user_name = user[2]
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton(f"🎮 কন্ট্রোল ইউজার ({user_name})", callback_data=f"ctrl_user_{target_id}"))
            bot.send_message(ADMIN_ID, f"👤 **ইউজার পাওয়া গেছে!**\n👤 নাম: **{user_name}**\n🆔 আইডি: `{target_id}`\n💰 ব্যালেন্স: {user[3]} টাকা", reply_markup=markup, parse_mode="Markdown")
            user_states[ADMIN_ID] = None
        else:
            bot.send_message(ADMIN_ID, "❌ ইউজার খুঁজে পাওয়া যায়নি।")
    elif state == 'admin_msg_input_id':
        if message.text and message.text.isdigit():
            target_id = int(message.text)
            if get_user(user_id=target_id):
                user_states[ADMIN_ID] = f'admin_msg_input_text_{target_id}'
                bot.send_message(ADMIN_ID, f"✍️ ইউজার `{target_id}` কে কি মেসেজ পাঠাতে চান তা লিখুন:", reply_markup=back_button())
            else:
                bot.send_message(ADMIN_ID, "❌ এই আইডি দিয়ে কোনো ইউজার পাওয়া যায়নি।")
        else:
            bot.send_message(ADMIN_ID, "❌ দয়া করে সঠিক আইডি দিন।")
    elif str(state).startswith('admin_msg_input_text_'):
        target_id = state.split('_')[-1]
        try:
            bot.send_message(target_id, f"📩 **এডমিনের পক্ষ থেকে নতুন মেসেজ:**\n\n{message.text}", parse_mode="Markdown")
            bot.send_message(ADMIN_ID, "✅ মেসেজ পাঠানো হয়েছে।", reply_markup=admin_menu())
            user_states[ADMIN_ID] = None
        except:
            bot.send_message(ADMIN_ID, "❌ মেসেজ পাঠানো যায়নি।")
    elif state == 'admin_report_input_id':
        if message.text and message.text.isdigit():
            target_id = int(message.text)
            if get_user(user_id=target_id):
                user_states[ADMIN_ID] = f'admin_report_input_photo_{target_id}'
                bot.send_message(ADMIN_ID, f"🖼 ইউজার `{target_id}` এর জন্য রিপোর্ট হিসেবে একটি **ছবি** পাঠান:", reply_markup=back_button())
            else:
                bot.send_message(ADMIN_ID, "❌ এই আইডি দিয়ে কোনো ইউজার পাওয়া যায়নি।")
        else:
            bot.send_message(ADMIN_ID, "❌ দয়া করে সঠিক আইডি দিন।")
    elif str(state).startswith('admin_report_input_photo_'):
        if message.photo:
            target_id = state.split('_')[-1]
            save_report(target_id, message.photo[-1].file_id)
            bot.send_message(ADMIN_ID, "✅ রিপোর্ট সেভ করা হয়েছে।", reply_markup=admin_menu())
            bot.send_message(target_id, "🔔 **আপনার জন্য একটি নতুন রিপোর্ট জমা হয়েছে।**", parse_mode="Markdown")
            user_states[ADMIN_ID] = None
        else:
            bot.send_message(ADMIN_ID, "❌ দয়া করে একটি ছবি পাঠান।")
    elif state == 'admin_broadcast_input':
        users = get_all_users()
        count = 0
        for u in users:
            try:
                if message.content_type == 'text':
                    bot.send_message(u[0], f"📢 **বটের পক্ষ থেকে নতুন ঘোষণা:**\n\n{message.text}", parse_mode="Markdown")
                elif message.content_type == 'photo':
                    bot.send_photo(u[0], message.photo[-1].file_id, caption=message.caption)
                elif message.content_type == 'video':
                    bot.send_video(u[0], message.video.file_id, caption=message.caption)
                elif message.content_type == 'voice':
                    bot.send_voice(u[0], message.voice.file_id)
                elif message.content_type == 'audio':
                    bot.send_audio(u[0], message.audio.file_id)
                elif message.content_type == 'document':
                    bot.send_document(u[0], message.document.file_id, caption=message.caption)
                count += 1
            except: pass
        bot.send_message(ADMIN_ID, f"✅ সফলভাবে {count} জন ইউজারকে বার্তা পাঠানো হয়েছে।", reply_markup=admin_menu())
        user_states[ADMIN_ID] = None
    elif state == 'admin_direct_add_bal_id':
        if message.text and message.text.isdigit():
            target_id = int(message.text)
            user = get_user(user_id=target_id)
            if user:
                user_states[ADMIN_ID] = f'admin_direct_add_bal_amount_{target_id}'
                bot.send_message(ADMIN_ID, f"👤 ইউজার: {user[2]}\n💰 বর্তমান ব্যালেন্স: {user[3]} টাকা\n\n💰 কত টাকা যোগ করতে চান লিখুন:", reply_markup=back_button())
            else:
                bot.send_message(ADMIN_ID, "❌ ইউজার পাওয়া যায়নি।")
        else:
            bot.send_message(ADMIN_ID, "❌ সঠিক আইডি দিন।")
    elif str(state).startswith('admin_direct_add_bal_amount_'):
        target_id = state.split('_')[-1]
        try:
            amount = float(message.text)
            update_balance(target_id, amount)
            bot.send_message(ADMIN_ID, f"✅ ইউজার `{target_id}` এর ব্যালেন্সে {amount} টাকা যোগ করা হয়েছে।", reply_markup=admin_menu())
            bot.send_message(target_id, f"💰 আপনার ব্যালেন্সে **{amount} টাকা** যোগ করা হয়েছে।", parse_mode="Markdown")
            user_states[ADMIN_ID] = None
        except:
            bot.send_message(ADMIN_ID, "❌ সঠিক সংখ্যা লিখুন।")
    elif str(state).startswith('admin_input_balance_'):
        parts = state.split('_')
        action, target_id = parts[3], parts[4]
        try:
            amount = float(message.text)
            if action == 'add': update_balance(target_id, amount)
            elif action == 'sub': update_balance(target_id, -amount)
            elif action == 'set': set_balance(target_id, amount)
            bot.send_message(ADMIN_ID, f"✅ ব্যালেন্স আপডেট সফল!", reply_markup=admin_menu())
            bot.send_message(target_id, f"💰 আপনার ব্যালেন্স আপডেট করা হয়েছে।", parse_mode="Markdown")
            user_states[ADMIN_ID] = None
        except:
            bot.send_message(ADMIN_ID, "❌ সঠিক সংখ্যা লিখুন।")
    elif str(state).startswith('admin_replying_file_'):
        target_id = state.split('_')[-1]
        bot.send_message(target_id, f"📩 **এডমিনের পক্ষ থেকে বার্তা:**\n\n{message.text}", parse_mode="Markdown")
        bot.send_message(ADMIN_ID, "✅ বার্তা পাঠানো হয়েছে।", reply_markup=admin_menu())
        user_states[ADMIN_ID] = None

print("Pro Premium Bot is starting...")
bot.infinity_polling()
