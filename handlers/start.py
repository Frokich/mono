# handlers/start.py
from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
import sqlite3

router = Router()

@router.message(Command("start"))
async def cmd_start(message: Message):
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name
    
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    
    if not user:
        cursor.execute("INSERT INTO users (user_id, username, coins) VALUES (?, ?, 100)", (user_id, username))
        conn.commit()
        welcome = f"Добро пожаловать, {username}! Вы получили 100 стартовых монет."
    else:
        cursor.execute("UPDATE users SET username = ? WHERE user_id = ?", (username, user_id))
        conn.commit()
        welcome = f"С возвращением, {username}!"
    
    conn.close()
    
    help_text = f"{welcome}\n\n"
    help_text += "Напиши /mono для открытия главного меню."
    
    await message.answer(help_text)
