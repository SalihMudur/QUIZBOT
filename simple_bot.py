#!/usr/bin/env python3
"""
Salikh - Telegram Quiz Bot
"""

import logging
import os
import json
import random
import sqlite3
import requests
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Bot configuration
BOT_TOKEN = os.getenv("BOT_TOKEN")
API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"
DATABASE_PATH = "salikh_bot.db"

# Load questions
def load_questions():
    try:
        with open('questions.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading questions: {e}")
        return None

questions_data = load_questions()

# Database functions
def init_database():
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            score INTEGER DEFAULT 0,
            questions_answered INTEGER DEFAULT 0,
            correct_answers INTEGER DEFAULT 0
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS groups (
            group_id INTEGER PRIMARY KEY,
            group_name TEXT,
            active_question_id INTEGER,
            active_question_text TEXT,
            active_question_answer TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS games (
            game_id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER,
            current_round INTEGER DEFAULT 1,
            questions_in_round INTEGER DEFAULT 0,
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS game_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            game_id INTEGER,
            question_id INTEGER,
            round_number INTEGER,
            FOREIGN KEY (game_id) REFERENCES games(game_id)
        )
    ''')
    
    conn.commit()
    conn.close()

def add_user(user_id, username=None, first_name=None):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO users (user_id, username, first_name)
        VALUES (?, ?, ?)
    ''', (user_id, username, first_name))
    conn.commit()
    conn.close()

def update_user_score(user_id, points):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE users 
        SET score = score + ?, 
            questions_answered = questions_answered + 1,
            correct_answers = correct_answers + 1
        WHERE user_id = ?
    ''', (points, user_id))
    conn.commit()
    conn.close()

def get_user_stats(user_id):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT score, questions_answered, correct_answers FROM users WHERE user_id = ?', (user_id,))
    result = cursor.fetchone()
    conn.close()
    return result

def set_active_question(group_id, question_id, question_text, answer):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO groups (group_id, active_question_id, active_question_text, active_question_answer)
        VALUES (?, ?, ?, ?)
    ''', (group_id, question_id, question_text, answer))
    conn.commit()
    conn.close()

def get_active_question(group_id):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT active_question_id, active_question_text, active_question_answer 
        FROM groups WHERE group_id = ?
    ''', (group_id,))
    result = cursor.fetchone()
    conn.close()
    return result

def clear_active_question(group_id):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE groups 
        SET active_question_id = NULL, active_question_text = NULL, active_question_answer = NULL
        WHERE group_id = ?
    ''', (group_id,))
    conn.commit()
    conn.close()

def get_leaderboard(limit=10):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT first_name, username, score, correct_answers, questions_answered
        FROM users
        WHERE score > 0
        ORDER BY score DESC, correct_answers DESC
        LIMIT ?
    ''', (limit,))
    result = cursor.fetchall()
    conn.close()
    return result

# Game management functions
def start_new_game(group_id):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # End any existing active game
    cursor.execute('UPDATE games SET is_active = 0 WHERE group_id = ? AND is_active = 1', (group_id,))
    
    # Start new game
    cursor.execute('''
        INSERT INTO games (group_id, current_round, questions_in_round, is_active)
        VALUES (?, 1, 0, 1)
    ''', (group_id,))
    
    game_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return game_id

def get_active_game(group_id):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT game_id, current_round, questions_in_round 
        FROM games 
        WHERE group_id = ? AND is_active = 1
    ''', (group_id,))
    result = cursor.fetchone()
    conn.close()
    return result

def get_used_questions(game_id):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT question_id FROM game_questions WHERE game_id = ?', (game_id,))
    result = [row[0] for row in cursor.fetchall()]
    conn.close()
    return result

def add_game_question(game_id, question_id, round_number):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO game_questions (game_id, question_id, round_number)
        VALUES (?, ?, ?)
    ''', (game_id, question_id, round_number))
    conn.commit()
    conn.close()

def update_game_progress(game_id, questions_in_round, current_round=None):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    if current_round:
        cursor.execute('''
            UPDATE games 
            SET questions_in_round = ?, current_round = ?
            WHERE game_id = ?
        ''', (questions_in_round, current_round, game_id))
    else:
        cursor.execute('''
            UPDATE games 
            SET questions_in_round = ?
            WHERE game_id = ?
        ''', (questions_in_round, game_id))
    
    conn.commit()
    conn.close()

def finish_game(game_id):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute('UPDATE games SET is_active = 0 WHERE game_id = ?', (game_id,))
    conn.commit()
    conn.close()

def get_random_unused_question(game_id):
    if not questions_data or "logical_questions" not in questions_data:
        return None
    
    used_questions = get_used_questions(game_id)
    available_questions = [q for q in questions_data["logical_questions"] if q["id"] not in used_questions]
    
    if not available_questions:
        return None
    
    return random.choice(available_questions)

# Telegram API functions
def send_message(chat_id, text, parse_mode="Markdown"):
    url = f"{API_URL}/sendMessage"
    data = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": parse_mode
    }
    try:
        response = requests.post(url, json=data)
        return response.json()
    except Exception as e:
        logger.error(f"Error sending message: {e}")
        return None

def get_updates(offset=None):
    url = f"{API_URL}/getUpdates"
    params = {"timeout": 30}
    if offset:
        params["offset"] = offset
    
    try:
        response = requests.get(url, params=params)
        return response.json()
    except Exception as e:
        logger.error(f"Error getting updates: {e}")
        return None

# Message handlers
def handle_start(chat_id, user_id, username, first_name):
    add_user(user_id, username, first_name)
    welcome_msg = ("🧠 Салом! Мен Салих - мантиқий саволлар ва топишмоқлар бериш учун яратилган ботман!\n\n"
                   "Командалар:\n"
                   "/start_game - Янги ўйинни бошлаш (3 раунд х 3 савол)\n"
                   "/question - Кейинги саволга ўтиш\n"
                   "/leaderboard - Рейтингни кўриш\n"
                   "/stats - Статистикангизни кўриш\n"
                   "/help - Ёрдам")
    send_message(chat_id, welcome_msg)

def handle_start_game(chat_id, user_id, username, first_name):
    add_user(user_id, username, first_name)
    
    # Check if there's already an active game
    active_game = get_active_game(chat_id)
    if active_game:
        send_message(chat_id, "❓ Аллақачон фаол ўйин бор! Авval уни тугатинг.")
        return
    
    # Start new game
    game_id = start_new_game(chat_id)
    
    start_msg = ("🎮 *Янги ўйин бошланди!*\n\n"
                "📊 Ўйин тартиби:\n"
                "• 3 та раунд\n"
                "• Ҳар раундда 3 тадан савол\n"
                "• Жами 9 та савол\n"
                "• Тўғри жавоб учун 10 балл\n\n"
                "📍 Биринчи раунд бошланади!\n"
                "Биринчи саволни олиш учун /question буюқини юборинг.")
    
    send_message(chat_id, start_msg)

def handle_help(chat_id):
    help_msg = ("📖 *Салих Quiz Bot Ёрдами*\n\n"
                "🎯 *Асосий командалар:*\n"
                "/start_game - Янги ўйинни бошлаш\n"
                "/question (ёки /q) - Кейинги саволга ўтиш\n"
                "/leaderboard (ёки /lb) - Рейтингни кўриш\n"
                "/stats - Шахсий статистикангизни кўриш\n\n"
                "🎮 *Қандай ўйнаш керак:*\n"
                "1. /start_game буйруғи билан ўйинни бошланг\n"
                "2. /question билан саволларни олинг\n"
                "3. Саволларга жавоб беринг\n"
                "4. Тўғри жавоб учун 10 балл олинг!\n\n"
                "📊 *Ўйин формати:*\n"
                "• 3 та раунд\n"
                "• Ҳар раундда 3 тадан савол\n"
                "• Жами 9 та савол")
    send_message(chat_id, help_msg)

def handle_question(chat_id, user_id, username, first_name):
    add_user(user_id, username, first_name)
    
    # Check if there's an active game
    active_game = get_active_game(chat_id)
    if not active_game:
        send_message(chat_id, "❌ Фаол ўйин йўқ! Авval /start_game буйруғи билан ўйинни бошланг.")
        return
    
    game_id, current_round, questions_in_round = active_game
    
    # Check if there's already an active question
    active_question = get_active_question(chat_id)
    if active_question and active_question[0]:
        send_message(chat_id, "❓ Ҳозир аллақачон фаол савол бор! Аввал унга жавоб беринг.")
        return
    
    # Check if game is finished
    if current_round > 3:
        send_message(chat_id, "🏁 Ўйин тугади! Янги ўйин бошлаш учун /start_game буйруғини юборинг.")
        finish_game(game_id)
        return
    
    # Check if round is finished
    if questions_in_round >= 3:
        if current_round == 3:
            # Game finished
            send_message(chat_id, ("🏁 *Ўйин якунланди!*\n\n"
                                  "Жами 9 та саволга жавоб бердингиз!\n"
                                  "Натижаларни кўриш учун /leaderboard буйруғини юборинг.\n\n"
                                  "Янги ўйин бошлаш учун /start_game буйруғини юборинг."))
            finish_game(game_id)
            return
        else:
            # Move to next round
            current_round += 1
            questions_in_round = 0
            update_game_progress(game_id, questions_in_round, current_round)
            
            send_message(chat_id, f"🔄 *{current_round}-раунд бошланади!*\n\nКейинги саволни олиш учун /question буйруғини юборинг.")
            return
    
    # Get random unused question
    question = get_random_unused_question(game_id)
    if not question:
        send_message(chat_id, "❌ Барча саволлар тугади!")
        finish_game(game_id)
        return
    
    # Set active question
    set_active_question(chat_id, question["id"], question["question"], question["answer"])
    
    # Add question to game
    add_game_question(game_id, question["id"], current_round)
    
    # Update game progress
    questions_in_round += 1
    update_game_progress(game_id, questions_in_round)
    
    question_msg = (f"❓ *Савол #{question['id']}* - {current_round}-раунд ({questions_in_round}/3)\n\n"
                   f"{question['question']}\n\n"
                   f"💰 Тўғри жавоб учун: 10 балл")
    
    send_message(chat_id, question_msg)

def handle_leaderboard(chat_id):
    leaderboard = get_leaderboard(limit=10)
    
    if not leaderboard:
        send_message(chat_id, "📊 Ҳали ҳеч ким ўйнамаган. Биринчи бўлинг! /question буйруғини юборинг.")
        return
    
    leaderboard_msg = "🏆 *Рейтинг:*\n\n"
    
    for i, (first_name, username, score, correct_answers, total_questions) in enumerate(leaderboard, 1):
        display_name = first_name or f"@{username}" if username else "Аноним"
        accuracy = (correct_answers / total_questions * 100) if total_questions > 0 else 0
        
        rank_emoji = {1: "🥇", 2: "🥈", 3: "🥉"}.get(i, f"{i}.")
        
        leaderboard_msg += (f"{rank_emoji} {display_name}\n"
                           f"   💰 {score} балл | ✅ {correct_answers}/{total_questions} ({accuracy:.1f}%)\n\n")
    
    send_message(chat_id, leaderboard_msg)

def handle_stats(chat_id, user_id, first_name, username):
    stats = get_user_stats(user_id)
    
    if not stats or stats[1] == 0:
        send_message(chat_id, "📈 Сизда ҳали статистика йўқ. Ўйинни бошлаш учун /question буйруғини юборинг!")
        return
    
    score, questions_answered, correct_answers = stats
    accuracy = (correct_answers / questions_answered * 100) if questions_answered > 0 else 0
    avg_score = score / questions_answered if questions_answered > 0 else 0
    
    user_name = first_name or f"@{username}" if username else "Аноним"
    
    stats_msg = (f"📊 *{user_name} статистикаси:*\n\n"
                f"💰 Жами баллар: {score}\n"
                f"❓ Жавоб берган: {questions_answered}\n"
                f"✅ Тўғри жавоблар: {correct_answers}\n"
                f"📈 Аниқлик: {accuracy:.1f}%\n"
                f"🏆 Ўртача балл: {avg_score:.1f}")
    
    send_message(chat_id, stats_msg)

def handle_answer(chat_id, user_id, first_name, username, message_text):
    # Check if there's an active question
    active_question = get_active_question(chat_id)
    if not active_question or not active_question[0]:
        return
    
    question_id, question_text, correct_answer = active_question
    
    # Check answer similarity
    def check_answer(user_answer, correct):
        user_clean = user_answer.lower().strip()
        correct_clean = correct.lower().strip()
        return user_clean == correct_clean or correct_clean in user_clean or user_clean in correct_clean
    
    if check_answer(message_text, correct_answer):
        # Correct answer
        points = 10
        update_user_score(user_id, points)
        
        stats = get_user_stats(user_id)
        user_name = first_name or f"@{username}" if username else "Аноним"
        
        success_msg = (f"✅ *ТОПИЛДИ!* {user_name} тўғри жавоб берди!\n"
                      f"💰 +{points} балл олдингиз!\n"
                      f"📊 Жами баллингиз: {stats[0]}")
        
        send_message(chat_id, success_msg)
        
        # Clear active question
        clear_active_question(chat_id)

def process_message(message):
    chat_id = message["chat"]["id"]
    
    if "from" not in message:
        return
        
    user = message["from"]
    user_id = user["id"]
    username = user.get("username", "")
    first_name = user.get("first_name", "")
    
    if "text" not in message:
        return
        
    text = message["text"].strip()
    
    # Handle commands
    if text.startswith("/start"):
        handle_start(chat_id, user_id, username, first_name)
    elif text.startswith("/start_game"):
        handle_start_game(chat_id, user_id, username, first_name)
    elif text.startswith("/help"):
        handle_help(chat_id)
    elif text.startswith("/question") or text.startswith("/q"):
        handle_question(chat_id, user_id, username, first_name)
    elif text.startswith("/leaderboard") or text.startswith("/lb"):
        handle_leaderboard(chat_id)
    elif text.startswith("/stats"):
        handle_stats(chat_id, user_id, first_name, username)
    elif not text.startswith("/"):
        # Handle potential answer
        handle_answer(chat_id, user_id, first_name, username, text)

def main():
    init_database()
    
    if not BOT_TOKEN or BOT_TOKEN == "your_bot_token_here":
        logger.error("BOT_TOKEN environment variable not set!")
        return
    
    logger.info("Salikh Quiz Bot is starting...")
    
    last_update_id = 0
    
    while True:
        try:
            updates = get_updates(last_update_id + 1)
            
            if updates and updates.get("ok"):
                for update in updates["result"]:
                    last_update_id = update["update_id"]
                    
                    if "message" in update:
                        process_message(update["message"])
                        
        except KeyboardInterrupt:
            logger.info("Bot stopped by user")
            break
        except Exception as e:
            logger.error(f"Error in main loop: {e}")

if __name__ == '__main__':
    main()