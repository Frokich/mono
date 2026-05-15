# handlers/top.py - Топ игроков
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
import sqlite3

router = Router()

@router.message(Command("top"))
async def cmd_top(message: Message):
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT u.username, COALESCE(SUM(uf.count), 0) as total_factories
        FROM users u
        LEFT JOIN user_factories uf ON u.user_id = uf.user_id
        WHERE u.username IS NOT NULL
        GROUP BY u.user_id
        ORDER BY total_factories DESC, u.username ASC
        LIMIT 10
    ''')
    
    top_players = cursor.fetchall()
    conn.close()
    
    if not top_players:
        await message.answer("Пока нет игроков с заводами!")
        return
    
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Топ по заводам", callback_data="top_factories"),
                InlineKeyboardButton(text="Топ по деньгам", callback_data="top_money")
            ]
        ]
    )
    
    text = "Топ игроков по количеству заводов:\n\n"
    
    for i, (username, factories_count) in enumerate(top_players, 1):
        if username:
            display_name = username
        else:
            display_name = f"Игрок {i}"
        
        text += f"{i}. {display_name}: {factories_count} заводов\n"
    
    await message.answer(text, reply_markup=keyboard)

@router.callback_query(F.data == "top_factories")
async def show_factories_top(callback: CallbackQuery):
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT u.username, COALESCE(SUM(uf.count), 0) as total_factories
        FROM users u
        LEFT JOIN user_factories uf ON u.user_id = uf.user_id
        WHERE u.username IS NOT NULL
        GROUP BY u.user_id
        ORDER BY total_factories DESC
        LIMIT 10
    ''')
    
    top_players = cursor.fetchall()
    conn.close()
    
    text = "Топ по количеству заводов:\n\n"
    
    for i, (username, factories_count) in enumerate(top_players, 1):
        if username:
            display_name = username
        else:
            display_name = f"Игрок {i}"
        
        text += f"{i}. {display_name}: {factories_count} заводов\n"
    
    await callback.message.edit_text(text)

@router.callback_query(F.data == "top_money")
async def show_money_top(callback: CallbackQuery):
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT username, coins FROM users WHERE username IS NOT NULL ORDER BY coins DESC LIMIT 10")
    top_players = cursor.fetchall()
    conn.close()
    
    text = "Топ по балансу монет:\n\n"
    
    for i, (username, coins) in enumerate(top_players, 1):
        if username:
            display_name = username
        else:
            display_name = f"Игрок {i}"
        
        text += f"{i}. {display_name}: {coins} монет\n"
    
    await callback.message.edit_text(text)
