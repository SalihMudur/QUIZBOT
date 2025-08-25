"""
Bot command handlers for Salikh Quiz Bot
"""

import json
import logging
import random
from datetime import datetime, timedelta
from telegram import Update
from telegram.ext import CallbackContext
from telegram import ParseMode

from database import (
    add_or_update_user, add_or_update_group, get_user_stats,
    get_leaderboard, set_active_question, get_active_question,
    clear_active_question, update_user_score, log_question_answer
)
from scoring import ScoringSystem, check_answer_similarity, get_difficulty_emoji
from config import MESSAGES, QUESTION_TIMEOUT
from utils import load_questions, get_user_display_name, is_group_chat

logger = logging.getLogger(__name__)

# Initialize scoring system
scoring = ScoringSystem()

# Load questions
questions_data = load_questions()

def start_command(update: Update, context: CallbackContext):
    """Handle /start command"""
    user = update.effective_user
    chat = update.effective_chat
    
    # Add user to database
    add_or_update_user(
        user_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )
    
    if is_group_chat(chat):
        # Add group to database
        add_or_update_group(group_id=chat.id, group_name=chat.title)
        
        welcome_msg = MESSAGES["welcome"].format(points=scoring.base_points)
        update.message.reply_text(welcome_msg, parse_mode=ParseMode.MARKDOWN)
    else:
        # Private chat
        update.message.reply_text(
            "🤖 Салом! Мен гурух чатларида ишлайман. Мени гурухга қўшинг ва ўйинни бошланг!",
            parse_mode=ParseMode.MARKDOWN
        )

def help_command(update: Update, context: CallbackContext):
    """Handle /help command"""
    help_msg = MESSAGES["help"].format(points=scoring.base_points)
    update.message.reply_text(help_msg, parse_mode=ParseMode.MARKDOWN)

def question_command(update: Update, context: CallbackContext):
    """Handle /question command"""
    chat = update.effective_chat
    user = update.effective_user
    
    if not is_group_chat(chat):
        update.message.reply_text("❌ Бу команда фақат гурух чатларида ишлайди!")
        return
    
    # Add user and group to database
    add_or_update_user(
        user_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )
    add_or_update_group(group_id=chat.id, group_name=chat.title)
    
    # Check if there's already an active question
    active_question = get_active_question(chat.id)
    if active_question:
        update.message.reply_text(MESSAGES["question_already_active"])
        return
    
    # Get random question
    if not questions_data or "logical_questions" not in questions_data:
        update.message.reply_text("❌ Саволлар юкланмаган. Админ билан боғланинг.")
        return
    
    question = random.choice(questions_data["logical_questions"])
    
    # Set active question
    set_active_question(
        group_id=chat.id,
        question_id=question["id"],
        question_text=question["question"],
        answer=question["answer"]
    )
    
    # Format question message
    difficulty_emoji = get_difficulty_emoji(question.get("difficulty", "medium"))
    points = scoring.calculate_points(question.get("difficulty", "medium"))
    
    question_msg = (f"❓ *Савол #{question['id']}* {difficulty_emoji}\n\n"
                   f"{question['question']}\n\n"
                   f"💰 Тўғри жавоб учун: {points} балл\n"
                   f"⏰ Муддат: {QUESTION_TIMEOUT // 60} дақиқа")
    
    update.message.reply_text(question_msg, parse_mode=ParseMode.MARKDOWN)
    
    # Schedule question timeout
    context.job_queue.run_once(
        question_timeout_callback,
        QUESTION_TIMEOUT,
        context={'chat_id': chat.id, 'question': question},
        name=f"timeout_{chat.id}_{question['id']}"
    )

def leaderboard_command(update: Update, context: CallbackContext):
    """Handle /leaderboard command"""
    chat = update.effective_chat
    
    if not is_group_chat(chat):
        update.message.reply_text("❌ Бу команда фақат гурух чатларида ишлайди!")
        return
    
    # Get leaderboard
    leaderboard = get_leaderboard(chat.id, limit=10)
    
    if not leaderboard:
        update.message.reply_text(MESSAGES["empty_leaderboard"])
        return
    
    # Format leaderboard
    leaderboard_msg = "🏆 *Гурух рейтинги:*\n\n"
    
    for i, (first_name, username, score, correct_answers, total_questions) in enumerate(leaderboard, 1):
        entry = scoring.format_leaderboard_entry(
            rank=i,
            name=first_name,
            username=username,
            score=score,
            correct_answers=correct_answers,
            total_questions=total_questions
        )
        leaderboard_msg += entry + "\n\n"
    
    update.message.reply_text(leaderboard_msg, parse_mode=ParseMode.MARKDOWN)

def stats_command(update: Update, context: CallbackContext):
    """Handle /stats command"""
    user = update.effective_user
    chat = update.effective_chat
    
    if is_group_chat(chat):
        # Group stats
        stats = get_user_stats(user.id, chat.id)
        context_name = f"'{chat.title}' гуруҳида"
    else:
        # Global stats
        stats = get_user_stats(user.id)
        context_name = "умуман"
    
    if not stats or stats['questions_answered'] == 0:
        update.message.reply_text(MESSAGES["no_stats"])
        return
    
    user_name = get_user_display_name(user)
    stats_msg = scoring.format_stats(stats, f"{user_name} {context_name}")
    
    update.message.reply_text(stats_msg, parse_mode=ParseMode.MARKDOWN)

def answer_handler(update: Update, context: CallbackContext):
    """Handle user answers"""
    chat = update.effective_chat
    user = update.effective_user
    message_text = update.message.text
    
    if not is_group_chat(chat):
        return
    
    # Check if there's an active question
    active_question = get_active_question(chat.id)
    if not active_question:
        return
    
    # Check answer similarity
    is_correct = check_answer_similarity(message_text, active_question['answer'])
    
    if is_correct:
        # Calculate points
        question_data = next(
            (q for q in questions_data.get("logical_questions", []) 
             if q["id"] == active_question['id']), 
            {"difficulty": "medium"}
        )
        
        time_taken = scoring.get_time_taken(active_question['start_time'])
        points = scoring.calculate_points(
            difficulty=question_data.get("difficulty", "medium"),
            time_taken=time_taken
        )
        
        # Update user score
        update_user_score(user.id, chat.id, points, is_correct=True)
        
        # Log the question and answer
        log_question_answer(
            group_id=chat.id,
            question_text=active_question['text'],
            correct_answer=active_question['answer'],
            user_id=user.id,
            user_answer=message_text,
            is_correct=True,
            points_earned=points
        )
        
        # Get updated stats
        stats = get_user_stats(user.id, chat.id)
        user_name = get_user_display_name(user)
        
        # Send success message
        success_msg = MESSAGES["correct_answer"].format(
            user=user_name,
            points=points,
            total_points=stats['score']
        )
        
        update.message.reply_text(success_msg, parse_mode=ParseMode.MARKDOWN)
        
        # Clear active question
        clear_active_question(chat.id)
        
        # Cancel timeout job
        current_jobs = context.job_queue.get_jobs_by_name(f"timeout_{chat.id}_{active_question['id']}")
        for job in current_jobs:
            job.schedule_removal()
            
    else:
        # Log wrong answer
        log_question_answer(
            group_id=chat.id,
            question_text=active_question['text'],
            correct_answer=active_question['answer'],
            user_id=user.id,
            user_answer=message_text,
            is_correct=False,
            points_earned=0
        )

def question_timeout_callback(context: CallbackContext):
    """Handle question timeout"""
    job_context = context.job.context
    chat_id = job_context['chat_id']
    question = job_context['question']
    
    # Check if question is still active
    active_question = get_active_question(chat_id)
    if not active_question or active_question['id'] != question['id']:
        return
    
    # Clear active question
    clear_active_question(chat_id)
    
    # Send timeout message
    timeout_msg = MESSAGES["question_expired"].format(answer=question['answer'])
    
    try:
        context.bot.send_message(
            chat_id=chat_id,
            text=timeout_msg,
            parse_mode=ParseMode.MARKDOWN
        )
    except Exception as e:
        logger.error(f"Error sending timeout message: {e}")

def error_handler(update: object, context: CallbackContext):
    """Handle errors"""
    logger.error(f"Exception while handling an update: {context.error}")
    
    # Try to send error message if update is available
    if isinstance(update, Update) and update.effective_chat:
        try:
            context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="❌ Хатолик юз берди. Илтимос, қайта уриниб кўринг."
            )
        except Exception as e:
            logger.error(f"Error sending error message: {e}")
