"""
Scoring system for Salikh Quiz Bot
"""

import logging
from datetime import datetime, timedelta
from typing import Optional
from config import POINTS_PER_CORRECT_ANSWER, POINTS_PER_HINT, MAX_HINTS_PER_QUESTION

logger = logging.getLogger(__name__)

class ScoringSystem:
    def __init__(self):
        self.base_points = POINTS_PER_CORRECT_ANSWER
        self.hint_penalty = POINTS_PER_HINT
        self.max_hints = MAX_HINTS_PER_QUESTION
        
    def calculate_points(self, difficulty: str, hints_used: int = 0, time_taken: int = 0) -> int:
        """
        Calculate points based on question difficulty, hints used, and time taken
        
        Args:
            difficulty: Question difficulty (easy, medium, hard)
            hints_used: Number of hints used
            time_taken: Time taken to answer in seconds
            
        Returns:
            Total points earned
        """
        # Base points based on difficulty
        difficulty_multiplier = {
            'easy': 1.0,
            'medium': 1.5,
            'hard': 2.0
        }
        
        base = int(self.base_points * difficulty_multiplier.get(difficulty, 1.0))
        
        # Penalty for hints
        hint_penalty = hints_used * abs(self.hint_penalty)
        
        # Time bonus (bonus for quick answers within first 30 seconds)
        time_bonus = 0
        if time_taken <= 30:
            time_bonus = 5
        elif time_taken <= 60:
            time_bonus = 3
        elif time_taken <= 120:
            time_bonus = 1
            
        total_points = max(1, base - hint_penalty + time_bonus)  # Minimum 1 point
        
        logger.info(f"Points calculation: base={base}, hints_penalty={hint_penalty}, "
                   f"time_bonus={time_bonus}, total={total_points}")
        
        return total_points
    
    def get_time_taken(self, start_time: str) -> int:
        """Calculate time taken from start time string"""
        try:
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            now = datetime.now()
            time_diff = (now - start_dt).total_seconds()
            return int(time_diff)
        except Exception as e:
            logger.error(f"Error calculating time taken: {e}")
            return 0
    
    def format_leaderboard_entry(self, rank: int, name: str, username: str, 
                                score: int, correct_answers: int, total_questions: int) -> str:
        """Format a leaderboard entry"""
        
        # Format name
        display_name = name or f"@{username}" if username else "Аноним"
        
        # Calculate accuracy
        accuracy = (correct_answers / total_questions * 100) if total_questions > 0 else 0
        
        # Rank emoji
        rank_emoji = {
            1: "🥇",
            2: "🥈", 
            3: "🥉"
        }.get(rank, f"{rank}.")
        
        return (f"{rank_emoji} {display_name}\n"
               f"   💰 {score} балл | ✅ {correct_answers}/{total_questions} "
               f"({accuracy:.1f}%)")
    
    def format_stats(self, stats: dict, user_name: str) -> str:
        """Format user statistics"""
        return (f"📊 *{user_name} статистикаси:*\n\n"
               f"💰 Жами баллар: {stats['score']}\n"
               f"❓ Жавоб берган: {stats['questions_answered']}\n" 
               f"✅ Тўғри жавоблар: {stats['correct_answers']}\n"
               f"📈 Аниқлик: {stats['accuracy']}%\n"
               f"🏆 Ўртача балл: {stats['score'] / stats['questions_answered']:.1f}" 
               if stats['questions_answered'] > 0 else "")

def check_answer_similarity(user_answer: str, correct_answer: str, threshold: float = 0.8) -> bool:
    """
    Check if user answer is similar to correct answer
    Uses simple string similarity checking
    
    Args:
        user_answer: User's answer
        correct_answer: Correct answer
        threshold: Similarity threshold (0.0 - 1.0)
        
    Returns:
        True if answers are similar enough
    """
    # Normalize answers
    user_clean = user_answer.lower().strip()
    correct_clean = correct_answer.lower().strip()
    
    # Exact match
    if user_clean == correct_clean:
        return True
    
    # Check if user answer contains correct answer or vice versa
    if correct_clean in user_clean or user_clean in correct_clean:
        return True
    
    # Simple character-based similarity
    def similarity(s1: str, s2: str) -> float:
        """Calculate similarity between two strings"""
        if not s1 or not s2:
            return 0.0
            
        # Calculate character overlap
        set1, set2 = set(s1), set(s2)
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        
        return intersection / union if union > 0 else 0.0
    
    # Calculate similarity
    sim_score = similarity(user_clean, correct_clean)
    
    # Additional checks for common variations
    variations = [
        correct_clean + "и",  # Plural form
        correct_clean + "лар",  # Another plural form
        correct_clean + "нинг",  # Possessive form
    ]
    
    for variation in variations:
        if user_clean == variation or variation == user_clean:
            return True
    
    return sim_score >= threshold

def get_difficulty_emoji(difficulty: str) -> str:
    """Get emoji for difficulty level"""
    return {
        'easy': '🟢',
        'medium': '🟡', 
        'hard': '🔴'
    }.get(difficulty, '⚪')
