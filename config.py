"""
Configuration file for Salikh Quiz Bot
"""

import os

# Bot configuration
BOT_TOKEN = os.getenv("BOT_TOKEN", "your_bot_token_here")
BOT_NAME = "Salikh"
BOT_USERNAME = "@SalikhQuizBot"

# Admin user IDs (list of Telegram user IDs who can manage the bot)
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()]

# Database configuration
DATABASE_PATH = "salikh_bot.db"

# Quiz configuration
POINTS_PER_CORRECT_ANSWER = 10
POINTS_PER_HINT = -2
MAX_HINTS_PER_QUESTION = 2
QUESTION_TIMEOUT = 300  # 5 minutes in seconds

# Bot messages
MESSAGES = {
    "welcome": "🧠 Салом! Мен Салих - мантиқий саволлар ва топишмоқлар бериш учун яратилган ботман!\n\n"
               "Командалар:\n"
               "/question - Янги савол олиш\n"
               "/leaderboard - Рейтингни кўриш\n"
               "/stats - Статистикангизни кўриш\n"
               "/help - Ёрдам",
    
    "help": "📖 *Салих Quiz Bot Ёрдами*\n\n"
            "🎯 *Асосий командалар:*\n"
            "/question (ёки /q) - Янги савол олиш\n"
            "/leaderboard (ёки /lb) - Гурух рейтингини кўриш\n"
            "/stats - Шахсий статистикангизни кўриш\n\n"
            "🎮 *Қандай ўйнаш керак:*\n"
            "1. /question буйруғини юборинг\n"
            "2. Саволга жавоб беринг\n"
            "3. Тўғри жавоб учун балл олинг!\n\n"
            "💡 Тўғри жавоб учун {points} балл олишингиз мумкин!",
    
    "no_active_question": "🤔 Ҳозир фаол савол йўқ. Янги савол олиш учун /question ни юборинг!",
    
    "correct_answer": "🎉 *Табриклайман!* {user} тўғри жавоб берди!\n"
                     "💰 +{points} балл олдингиз!\n"
                     "📊 Жами баллингиз: {total_points}",
    
    "wrong_answer": "❌ Нотўғри жавоб. Яна ҳаракат қилинг!",
    
    "question_expired": "⏰ Савол вақти тугади! Тўғри жавоб: *{answer}*",
    
    "empty_leaderboard": "📊 Ҳали ҳеч ким ўйнамаган. Биринчи бўлинг! /question буйруғини юборинг.",
    
    "no_stats": "📈 Сизда ҳали статистика йўқ. Ўйинни бошлаш учун /question буйруғини юборинг!",
    
    "question_already_active": "❓ Ҳозир аллақачон фаол савол бор! Аввал унга жавоб беринг.",
}
