# handlers/profile.py - Профиль игрока
from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
import sqlite3
from config import RESOURCES

router = Router()

@router.message(Command("profile"))
async def cmd_profile(message: Message):
    user_id = message.from_user.id
    
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT username, coins FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    
    if not user:
        await message.answer("Сначала зарегистрируйтесь с помощью /start")
        conn.close()
        return
    
    username, coins = user
    
    cursor.execute("SELECT resource, amount FROM user_resources WHERE user_id = ? AND amount > 0", (user_id,))
    resources = cursor.fetchall()
    
    cursor.execute("SELECT SUM(count) FROM user_factories WHERE user_id = ?", (user_id,))
    total_factories = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT SUM(count) FROM user_drills WHERE user_id = ?", (user_id,))
    total_drills = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT amount FROM user_bank WHERE user_id = ?", (user_id,))
    bank_result = cursor.fetchone()
    bank_balance = bank_result[0] if bank_result else 0
    
    conn.close()
    
    response = f"Профиль игрока {username}:\n\n"
    response += f"Баланс: {coins} монет\n"
    response += f"В банке: {bank_balance} монет\n"
    response += f"Всего: {coins + bank_balance} монет\n\n"
    response += f"Заводы: {total_factories} шт.\n"
    response += f"Буры: {total_drills} шт.\n\n"
    
    if resources:
        response += "Ресурсы:\n"
        for resource_eng, amount in resources[:10]:
            resource_rus = RESOURCES.get(resource_eng, resource_eng)
            response += f"  {resource_rus}: {amount} ед.\n"
        
        if len(resources) > 10:
            response += f"  ... и еще {len(resources) - 10} видов\n"
    
    await message.answer(response)
