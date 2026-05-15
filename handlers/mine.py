# handlers/mine.py - Добыча раз в 6 часов (только базовые ресурсы)
from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
import sqlite3
import time
import random
from config import MINING_COOLDOWN, RESOURCES

router = Router()

@router.message(Command("mine"))
async def cmd_mine(message: Message):
    user_id = message.from_user.id
    current_time = int(time.time())
    
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT last_mine FROM users WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    
    if not result:
        await message.answer("Сначала зарегистрируйтесь с помощью /start")
        conn.close()
        return
    
    last_mine = result[0] or 0
    time_since_last = current_time - last_mine
    
    if time_since_last < MINING_COOLDOWN:
        hours_left = (MINING_COOLDOWN - time_since_last) // 3600
        minutes_left = ((MINING_COOLDOWN - time_since_last) % 3600) // 60
        
        await message.answer(f"До следующей добычи: {hours_left}ч {minutes_left}м")
        conn.close()
        return
    
    # ТОЛЬКО базовые ресурсы (убрали graphite)
    resources = ["copper", "lead", "scrap", "sand", "coal"]
    resource = random.choice(resources)
    amount_mined = random.randint(1, 3)
    resource_rus = RESOURCES[resource]
    
    cursor.execute("UPDATE users SET last_mine = ? WHERE user_id = ?", (current_time, user_id))
    cursor.execute("INSERT OR IGNORE INTO user_resources (user_id, resource, amount) VALUES (?, ?, 0)", (user_id, resource))
    cursor.execute("UPDATE user_resources SET amount = amount + ? WHERE user_id = ? AND resource = ?", (amount_mined, user_id, resource))
    
    conn.commit()
    conn.close()
    
    await message.answer(f"Добыто: {amount_mined} {resource_rus}\nСледующая добыча через 6 часов")
