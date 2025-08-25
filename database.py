"""
Database operations for Salikh Quiz Bot
"""

import sqlite3
import logging
from datetime import datetime
from typing import List, Tuple, Optional

logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self, db_path: str = "salikh_bot.db"):
        self.db_path = db_path
    
    def get_connection(self):
        """Get database connection"""
        return sqlite3.connect(self.db_path)
    
    def execute_query(self, query: str, params: tuple = (), fetch_one: bool = False, fetch_all: bool = False):
        """Execute database query"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                
                if fetch_one:
                    return cursor.fetchone()
                elif fetch_all:
                    return cursor.fetchall()
                else:
                    conn.commit()
                    return cursor.rowcount
        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            return None

def init_database():
    """Initialize database tables"""
    db = DatabaseManager()
    
    # Users table
    db.execute_query('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            total_score INTEGER DEFAULT 0,
            questions_answered INTEGER DEFAULT 0,
            correct_answers INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Groups table
    db.execute_query('''
        CREATE TABLE IF NOT EXISTS groups (
            group_id INTEGER PRIMARY KEY,
            group_name TEXT,
            active_question_id INTEGER,
            active_question_text TEXT,
            active_question_answer TEXT,
            active_question_start_time TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # User scores per group table
    db.execute_query('''
        CREATE TABLE IF NOT EXISTS user_group_scores (
            user_id INTEGER,
            group_id INTEGER,
            score INTEGER DEFAULT 0,
            questions_answered INTEGER DEFAULT 0,
            correct_answers INTEGER DEFAULT 0,
            PRIMARY KEY (user_id, group_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (group_id) REFERENCES groups(group_id)
        )
    ''')
    
    # Question history table
    db.execute_query('''
        CREATE TABLE IF NOT EXISTS question_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER,
            question_text TEXT,
            correct_answer TEXT,
            user_id INTEGER,
            user_answer TEXT,
            is_correct BOOLEAN,
            points_earned INTEGER,
            answered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (group_id) REFERENCES groups(group_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    ''')
    
    logger.info("Database initialized successfully")

def add_or_update_user(user_id: int, username: str = None, first_name: str = None, last_name: str = None):
    """Add or update user in database"""
    db = DatabaseManager()
    
    # Check if user exists
    existing_user = db.execute_query(
        "SELECT user_id FROM users WHERE user_id = ?", 
        (user_id,), 
        fetch_one=True
    )
    
    if existing_user:
        # Update existing user
        db.execute_query('''
            UPDATE users 
            SET username = ?, first_name = ?, last_name = ?, last_activity = CURRENT_TIMESTAMP
            WHERE user_id = ?
        ''', (username, first_name, last_name, user_id))
    else:
        # Insert new user
        db.execute_query('''
            INSERT INTO users (user_id, username, first_name, last_name)
            VALUES (?, ?, ?, ?)
        ''', (user_id, username, first_name, last_name))

def add_or_update_group(group_id: int, group_name: str = None):
    """Add or update group in database"""
    db = DatabaseManager()
    
    # Check if group exists
    existing_group = db.execute_query(
        "SELECT group_id FROM groups WHERE group_id = ?", 
        (group_id,), 
        fetch_one=True
    )
    
    if not existing_group:
        # Insert new group
        db.execute_query('''
            INSERT INTO groups (group_id, group_name)
            VALUES (?, ?)
        ''', (group_id, group_name))

def get_user_stats(user_id: int, group_id: int = None) -> Optional[dict]:
    """Get user statistics"""
    db = DatabaseManager()
    
    if group_id:
        # Get group-specific stats
        result = db.execute_query('''
            SELECT score, questions_answered, correct_answers
            FROM user_group_scores
            WHERE user_id = ? AND group_id = ?
        ''', (user_id, group_id), fetch_one=True)
    else:
        # Get global stats
        result = db.execute_query('''
            SELECT total_score, questions_answered, correct_answers
            FROM users
            WHERE user_id = ?
        ''', (user_id,), fetch_one=True)
    
    if result:
        score, questions_answered, correct_answers = result
        accuracy = (correct_answers / questions_answered * 100) if questions_answered > 0 else 0
        return {
            'score': score,
            'questions_answered': questions_answered,
            'correct_answers': correct_answers,
            'accuracy': round(accuracy, 1)
        }
    return None

def get_leaderboard(group_id: int, limit: int = 10) -> List[Tuple]:
    """Get leaderboard for a group"""
    db = DatabaseManager()
    
    result = db.execute_query('''
        SELECT u.first_name, u.username, ugs.score, ugs.correct_answers, ugs.questions_answered
        FROM user_group_scores ugs
        JOIN users u ON ugs.user_id = u.user_id
        WHERE ugs.group_id = ?
        ORDER BY ugs.score DESC, ugs.correct_answers DESC
        LIMIT ?
    ''', (group_id, limit), fetch_all=True)
    
    return result or []

def set_active_question(group_id: int, question_id: int, question_text: str, answer: str):
    """Set active question for a group"""
    db = DatabaseManager()
    
    db.execute_query('''
        UPDATE groups 
        SET active_question_id = ?, active_question_text = ?, 
            active_question_answer = ?, active_question_start_time = CURRENT_TIMESTAMP
        WHERE group_id = ?
    ''', (question_id, question_text, answer, group_id))

def get_active_question(group_id: int) -> Optional[dict]:
    """Get active question for a group"""
    db = DatabaseManager()
    
    result = db.execute_query('''
        SELECT active_question_id, active_question_text, active_question_answer, active_question_start_time
        FROM groups
        WHERE group_id = ?
    ''', (group_id,), fetch_one=True)
    
    if result and result[0]:
        return {
            'id': result[0],
            'text': result[1],
            'answer': result[2],
            'start_time': result[3]
        }
    return None

def clear_active_question(group_id: int):
    """Clear active question for a group"""
    db = DatabaseManager()
    
    db.execute_query('''
        UPDATE groups 
        SET active_question_id = NULL, active_question_text = NULL, 
            active_question_answer = NULL, active_question_start_time = NULL
        WHERE group_id = ?
    ''', (group_id,))

def update_user_score(user_id: int, group_id: int, points: int, is_correct: bool = True):
    """Update user score in a group"""
    db = DatabaseManager()
    
    # Update or insert user group score
    existing_score = db.execute_query('''
        SELECT score, questions_answered, correct_answers 
        FROM user_group_scores 
        WHERE user_id = ? AND group_id = ?
    ''', (user_id, group_id), fetch_one=True)
    
    if existing_score:
        new_score = existing_score[0] + points
        new_questions = existing_score[1] + 1
        new_correct = existing_score[2] + (1 if is_correct else 0)
        
        db.execute_query('''
            UPDATE user_group_scores 
            SET score = ?, questions_answered = ?, correct_answers = ?
            WHERE user_id = ? AND group_id = ?
        ''', (new_score, new_questions, new_correct, user_id, group_id))
    else:
        db.execute_query('''
            INSERT INTO user_group_scores (user_id, group_id, score, questions_answered, correct_answers)
            VALUES (?, ?, ?, 1, ?)
        ''', (user_id, group_id, points, 1 if is_correct else 0))
    
    # Update global user stats
    db.execute_query('''
        UPDATE users 
        SET total_score = total_score + ?, 
            questions_answered = questions_answered + 1,
            correct_answers = correct_answers + ?,
            last_activity = CURRENT_TIMESTAMP
        WHERE user_id = ?
    ''', (points, 1 if is_correct else 0, user_id))

def log_question_answer(group_id: int, question_text: str, correct_answer: str, 
                       user_id: int, user_answer: str, is_correct: bool, points_earned: int):
    """Log question and answer to history"""
    db = DatabaseManager()
    
    db.execute_query('''
        INSERT INTO question_history 
        (group_id, question_text, correct_answer, user_id, user_answer, is_correct, points_earned)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (group_id, question_text, correct_answer, user_id, user_answer, is_correct, points_earned))
