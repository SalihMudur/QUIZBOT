"""
Utility functions for Salikh Quiz Bot
"""

import json
import logging
from typing import Optional, Dict, Any
from telegram import Chat, User

logger = logging.getLogger(__name__)

def load_questions() -> Optional[Dict[str, Any]]:
    """Load questions from JSON file"""
    try:
        with open('questions.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        logger.error("Questions file not found!")
        return None
    except json.JSONDecodeError as e:
        logger.error(f"Error parsing questions JSON: {e}")
        return None
    except Exception as e:
        logger.error(f"Error loading questions: {e}")
        return None

def get_user_display_name(user: User) -> str:
    """Get display name for user"""
    if user.first_name:
        return user.first_name
    elif user.username:
        return f"@{user.username}"
    else:
        return f"User {user.id}"

def is_group_chat(chat: Chat) -> bool:
    """Check if chat is a group chat"""
    return chat.type in [Chat.GROUP, Chat.SUPERGROUP]

def is_private_chat(chat: Chat) -> bool:
    """Check if chat is a private chat"""
    return chat.type == Chat.PRIVATE

def format_time_duration(seconds: int) -> str:
    """Format time duration in human readable format"""
    if seconds < 60:
        return f"{seconds} сония"
    elif seconds < 3600:
        minutes = seconds // 60
        return f"{minutes} дақиқа"
    else:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        return f"{hours} соат {minutes} дақиқа"

def clean_answer(answer: str) -> str:
    """Clean and normalize answer text"""
    # Remove extra whitespace and convert to lowercase
    cleaned = answer.strip().lower()
    
    # Remove common punctuation
    punctuation = ".,!?;:()[]{}\"'"
    for p in punctuation:
        cleaned = cleaned.replace(p, "")
    
    return cleaned

def validate_bot_token(token: str) -> bool:
    """Validate Telegram bot token format"""
    if not token or token == "your_bot_token_here":
        return False
    
    # Basic format check: should be like "123456789:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"
    parts = token.split(':')
    if len(parts) != 2:
        return False
    
    # First part should be numeric (bot ID)
    try:
        int(parts[0])
    except ValueError:
        return False
    
    # Second part should be alphanumeric with some special characters
    if len(parts[1]) < 35:  # Minimum length for bot token hash
        return False
    
    return True

def get_question_by_id(question_id: int) -> Optional[Dict[str, Any]]:
    """Get question by ID from loaded questions"""
    questions_data = load_questions()
    if not questions_data:
        return None
    
    for question in questions_data.get("logical_questions", []):
        if question.get("id") == question_id:
            return question
    
    return None

def get_random_questions(count: int = 1, difficulty: str = None) -> list:
    """Get random questions, optionally filtered by difficulty"""
    import random
    
    questions_data = load_questions()
    if not questions_data:
        return []
    
    questions = questions_data.get("logical_questions", [])
    
    # Filter by difficulty if specified
    if difficulty:
        questions = [q for q in questions if q.get("difficulty") == difficulty]
    
    # Return random sample
    if len(questions) <= count:
        return questions
    else:
        return random.sample(questions, count)

def log_user_activity(user_id: int, action: str, details: str = ""):
    """Log user activity for debugging"""
    logger.info(f"User {user_id} - Action: {action} - Details: {details}")

def sanitize_text(text: str) -> str:
    """Sanitize text for Telegram message"""
    # Replace characters that might cause issues with Markdown
    replacements = {
        '*': '\\*',
        '_': '\\_',
        '[': '\\[',
        ']': '\\]',
        '(': '\\(',
        ')': '\\)',
        '~': '\\~',
        '`': '\\`',
        '>': '\\>',
        '#': '\\#',
        '+': '\\+',
        '-': '\\-',
        '=': '\\=',
        '|': '\\|',
        '{': '\\{',
        '}': '\\}',
        '.': '\\.',
        '!': '\\!'
    }
    
    sanitized = text
    for char, replacement in replacements.items():
        sanitized = sanitized.replace(char, replacement)
    
    return sanitized

def create_backup_questions():
    """Create backup questions in case main questions file is corrupted"""
    backup_questions = {
        "logical_questions": [
            {
                "id": 999,
                "question": "2 + 2 = ?",
                "answer": "4",
                "hints": ["Содда арифметика", "Икки плюс икки"],
                "category": "logic",
                "difficulty": "easy"
            }
        ]
    }
    
    try:
        with open('questions_backup.json', 'w', encoding='utf-8') as f:
            json.dump(backup_questions, f, ensure_ascii=False, indent=2)
        logger.info("Backup questions created successfully")
    except Exception as e:
        logger.error(f"Error creating backup questions: {e}")
