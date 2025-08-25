#!/usr/bin/env python3
"""
Salikh - Telegram Quiz Bot
A bot that asks logical questions and riddles in group chats with scoring system.
"""

import logging
import os
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackContext
from config import BOT_TOKEN, ADMIN_IDS
from bot_handlers import (
    start_command, help_command, question_command, 
    leaderboard_command, stats_command, answer_handler, error_handler
)
from database import init_database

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

def main():
    """Start the bot."""
    # Initialize database
    init_database()
    
    # Create the Updater
    updater = Updater(token=BOT_TOKEN, use_context=True)
    dispatcher = updater.dispatcher
    
    # Register command handlers
    dispatcher.add_handler(CommandHandler("start", start_command))
    dispatcher.add_handler(CommandHandler("help", help_command))
    dispatcher.add_handler(CommandHandler("question", question_command))
    dispatcher.add_handler(CommandHandler("q", question_command))  # Short alias
    dispatcher.add_handler(CommandHandler("leaderboard", leaderboard_command))
    dispatcher.add_handler(CommandHandler("lb", leaderboard_command))  # Short alias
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
