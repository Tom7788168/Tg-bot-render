import sqlite3
import os

DB_NAME = "bot_data.db"

def init_db():
    """初始化数据库表结构"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # 创建违禁词表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS banned_words (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            word TEXT UNIQUE NOT NULL
        )
    ''')
    
    # 创建关键字回复表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS auto_replies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            keyword TEXT UNIQUE NOT NULL,
            reply_text TEXT NOT NULL
        )
    ''')
    
    conn.commit()
    conn.close()

# ----------------- 违禁词操作 -----------------
def add_banned_word(word: str) -> bool:
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO banned_words (word) VALUES (?)", (word,))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False

def get_banned_words() -> list:
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT word FROM banned_words")
    rows = cursor.fetchall()
    conn.close()
    return [row[0] for row in rows]

def del_banned_word(word: str) -> bool:
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM banned_words WHERE word = ?", (word,))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0

# ----------------- 关键字回复操作 -----------------
def add_auto_reply(keyword: str, reply_text: str) -> bool:
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO auto_replies (keyword, reply_text) 
        VALUES (?, ?)
        ON CONFLICT(keyword) DO UPDATE SET reply_text=excluded.reply_text
    """, (keyword, reply_text))
    conn.commit()
    conn.close()
    return True

def get_auto_replies() -> dict:
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT keyword, reply_text FROM auto_replies")
    rows = cursor.fetchall()
    conn.close()
    return {row[0]: row[1] for row in rows}

def del_auto_reply(keyword: str) -> bool:
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM auto_replies WHERE keyword = ?", (keyword,))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0