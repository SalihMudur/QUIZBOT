#!/usr/bin/env python3
"""
Salikh - Telegram Quiz Bot (Simplified)
A bot that asks logical questions and riddles in group chats with scoring system.
"""

import logging
import os
import json
import random
import sqlite3
from datetime import datetime
from telegram import Update, ParseMode
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackContext

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Bot configuration
BOT_TOKEN = os.getenv("BOT_TOKEN")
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
    
    # Users table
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
    
    # Groups table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS groups (
            group_id INTEGER PRIMARY KEY,
            group_name TEXT,
            active_question_id INTEGER,
            active_question_text TEXT,
            active_question_answer TEXT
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

def get_leaderboard(group_id=None, limit=10):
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

# Bot handlers
def start_command(update: Update, context: CallbackContext):
    user = update.effective_user
    add_user(user.id, user.username, user.first_name)
    
    welcome_msg = ("🧠 Салом! Мен Салих - мантиқий саволлар ва топишмоқлар бериш учун яратилган ботман!\n\n"
                   "Командалар:\n"
                   "/question - Янги савол олиш\n"
                   "/leaderboard - Рейтингни кўриш\n"
                   "/stats - Статистикангизни кўриш\n"
                   "/help - Ёрдам")
    
    update.message.reply_text(welcome_msg)

def help_command(update: Update, context: CallbackContext):
    help_msg = ("📖 *Салих Quiz Bot Ёрдами*\n\n"
                "🎯 *Асосий командалар:*\n"
                "/question (ёки /q) - Янги савол олиш\n"
                "/leaderboard (ёки /lb) - Рейтингни кўриш\n"
                "/stats - Шахсий статистикангизни кўриш\n\n"
                "🎮 *Қандай ўйнаш керак:*\n"
                "1. /question буйруғини юборинг\n"
                "2. Саволга жавоб беринг\n"
                "3. Тўғри жавоб учун 10 балл олинг!")
    
    update.message.reply_text(help_msg, parse_mode=ParseMode.MARKDOWN)

def question_command(update: Update, context: CallbackContext):
    chat = update.effective_chat
    user = update.effective_user
    
    add_user(user.id, user.username, user.first_name)
    
    # Check if there's already an active question
    active_question = get_active_question(chat.id)
    if active_question and active_question[0]:
        update.message.reply_text("❓ Ҳозир аллақачон фаол савол бор! Аввал унга жавоб беринг.")
        return
    
    # Get random question
    if not questions_data or "logical_questions" not in questions_data:
        update.message.reply_text("❌ Саволлар юкланмаган.")
        return
    
    question = random.choice(questions_data["logical_questions"])
    
    # Set active question
    set_active_question(chat.id, question["id"], question["question"], question["answer"])
    
    question_msg = (f"❓ *Савол #{question['id']}*\n\n"
                   f"{question['question']}\n\n"
                   f"💰 Тўғри жавоб учун: 10 балл")
    
    update.message.reply_text(question_msg, parse_mode=ParseMode.MARKDOWN)

def leaderboard_command(update: Update, context: CallbackContext):
    leaderboard = get_leaderboard(limit=10)
    
    if not leaderboard:
        update.message.reply_text("📊 Ҳали ҳеч ким ўйнамаган. Биринчи бўлинг! /question буйруғини юборинг.")
        return
    
    leaderboard_msg = "🏆 *Рейтинг:*\n\n"
    
    for i, (first_name, username, score, correct_answers, total_questions) in enumerate(leaderboard, 1):
        display_name = first_name or f"@{username}" if username else "Аноним"
        accuracy = (correct_answers / total_questions * 100) if total_questions > 0 else 0
        
        rank_emoji = {1: "🥇", 2: "🥈", 3: "🥉"}.get(i, f"{i}.")
        
        leaderboard_msg += (f"{rank_emoji} {display_name}\n"
                           f"   💰 {score} балл | ✅ {correct_answers}/{total_questions} ({accuracy:.1f}%)\n\n")
    
    update.message.reply_text(leaderboard_msg, parse_mode=ParseMode.MARKDOWN)

def stats_command(update: Update, context: CallbackContext):
    user = update.effective_user
    stats = get_user_stats(user.id)
    
    if not stats or stats[1] == 0:
        update.message.reply_text("📈 Сизда ҳали статистика йўқ. Ўйинни бошлаш учун /question буйруғини юборинг!")
        return
    
    score, questions_answered, correct_answers = stats
    accuracy = (correct_answers / questions_answered * 100) if questions_answered > 0 else 0
    avg_score = score / questions_answered if questions_answered > 0 else 0
    
    user_name = user.first_name or f"@{user.username}" if user.username else "Аноним"
    
    stats_msg = (f"📊 *{user_name} статистикаси:*\n\n"
                f"💰 Жами баллар: {score}\n"
                f"❓ Жавоб берган: {questions_answered}\n"
                f"✅ Тўғри жавоблар: {correct_answers}\n"
                f"📈 Аниқлик: {accuracy:.1f}%\n"
                f"🏆 Ўртача балл: {avg_score:.1f}")
    
    update.message.reply_text(stats_msg, parse_mode=ParseMode.MARKDOWN)

def answer_handler(update: Update, context: CallbackContext):
    chat = update.effective_chat
    user = update.effective_user
    message_text = update.message.text.strip().lower()
    
    # Check if there's an active question
    active_question = get_active_question(chat.id)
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
        update_user_score(user.id, points)
        
        stats = get_user_stats(user.id)
        user_name = user.first_name or f"@{user.username}" if user.username else "Аноним"
        
        success_msg = (f"🎉 *Табриклайман!* {user_name} тўғри жавоб берди!\n"
                      f"💰 +{points} балл олдингиз!\n"
                      f"📊 Жами баллингиз: {stats[0]}")
        
        update.message.reply_text(success_msg, parse_mode=ParseMode.MARKDOWN)
        
        # Clear active question
        clear_active_question(chat.id)

def error_handler(update: object, context: CallbackContext):
    logger.error(f"Exception while handling an update: {context.error}")

def main():
    # Initialize database
    init_database()
    
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN environment variable not set!")
        return
    
    # Create the Updater
    updater = Updater(token=BOT_TOKEN, use_context=True)
    dispatcher = updater.dispatcher
    
    # Register command handlers
    dispatcher.add_handler(CommandHandler("start", start_command))
    dispatcher.add_handler(CommandHandler("help", help_command))
    dispatcher.add_handler(CommandHandler("question", question_command))
    dispatcher.add_handler(CommandHandler("q", question_command))
    dispatcher.add_handler(CommandHandler("leaderboard", leaderboard_command))
    dispatcher.add_handler(CommandHandler("lb", leaderboard_command))
    dispatcher.add_handler(CommandHandler("stats", stats_command))
    
    # Register message handler for answers
    dispatcher.add_handler(MessageHandler(Filters.text & ~Filters.command, answer_handler))
    
    # Register error handler
    dispatcher.add_error_handler(error_handler)
    
    logger.info("Salikh Quiz Bot is starting...")
    
    # Start the bot
    updater.start_polling()
    updater.idle()

if __name__ == '__main__':
    main()