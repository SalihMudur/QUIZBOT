# Salikh Quiz Bot

## Overview

Salikh is a Telegram quiz bot that provides logical questions and riddles in Uzbek language for group chats. The bot features a comprehensive scoring system, user statistics tracking, leaderboards, and interactive gameplay. It's designed to engage group chat participants with brain teasers while maintaining competitive scoring across users. The bot is currently running and ready to use in Telegram groups.

## User Preferences

Preferred communication style: Simple, everyday language.

## Recent Changes

- **August 25, 2025**: Successfully deployed Salikh quiz bot with enhanced round-based game system
- Bot is now running and operational with comprehensive features:
  - Round-based game system (3 rounds × 3 questions = 9 total questions)
  - Question management with 20 logical questions in Uzbek, no question repetition
  - User statistics tracking and scoring system
  - Leaderboard functionality
  - SQLite database for persistent data storage with game tracking
  - Simple polling-based message handling using Telegram Bot API

## System Architecture

### Bot Framework Architecture
- **Framework**: Direct Telegram Bot API integration using HTTP requests and polling
- **Handler Pattern**: Command handlers for `/start`, `/question`, `/leaderboard`, `/stats` commands
- **Message Processing**: Text message handlers for answer validation and processing
- **Error Handling**: Centralized error handling with logging

### Database Design
- **Storage**: SQLite database with local file storage
- **Tables**: 
  - Users table for user profiles and statistics
  - Groups table for group chat management
  - Games table for tracking active game sessions and rounds
  - Game_questions table for preventing question repetition
  - Active questions table for session management
- **Connection Management**: Context manager pattern for database connections

### Question Management System
- **Data Source**: JSON file containing structured questions with categories, difficulty levels, hints, and answers
- **Question Types**: Logical puzzles and riddles with varying difficulty (easy, medium, hard)
- **Session Management**: Active question tracking per group chat with round-based game structure
- **Game Structure**: 3 rounds with 3 questions each, ensuring no question repetition within a game

### Scoring System
- **Base Scoring**: Points awarded based on question difficulty (easy=10, medium=15, hard=20)
- **Penalty System**: Point deduction for hints used (-2 points per hint)
- **Time Bonuses**: Additional points for quick answers (5 points for <30s, 3 points for <60s, 1 point for <120s)
- **Answer Validation**: Fuzzy matching algorithm for flexible answer acceptance

### Configuration Management
- **Environment Variables**: Bot token and admin IDs from environment
- **Constants**: Centralized configuration for scoring, timeouts, and messages
- **Localization**: Uzbek language messages and responses

## External Dependencies

### Core Dependencies
- **requests**: HTTP library for Telegram Bot API communication
- **sqlite3**: Built-in Python SQLite database interface

### System Requirements
- **Python Runtime**: Python 3.7+ environment
- **File System**: Local storage for SQLite database and questions JSON file
- **Logging**: File-based and console logging for monitoring and debugging

### Telegram Integration
- **Bot API**: Telegram Bot API for message handling and user interaction
- **Chat Types**: Support for both group chats and private conversations
- **Message Parsing**: Markdown formatting support for rich text responses