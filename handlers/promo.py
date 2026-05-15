# handlers/promo.py - Промокоды
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command
import sqlite3
import time

router = Router()

# База промокодов
PROMO_CODES = {
    "KITTENS777": {"coins": 1000, "uses_left": 30, "expires": None},
    "START1000": {"coins": 1000, "uses_left": 100, "expires": None},
    "BONUS500": {"coins": 500, "uses_left": 1000, "expires": None},
    "MINER": {"coins": 2500, "uses_left": 30, "expires": None},
    "FACTORY": {"coins": 3000, "uses_left": 20, "expires": None},
}

async def init_promo_db():
    """Инициализация таблицы использованных промокодов"""
    conn = sqlite3.connect('mindustry.db', timeout=30)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS used_promocodes (
            user_id INTEGER,
            promo_code TEXT,
            used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (user_id, promo_code)
        )
    ''')
    conn.commit()
    conn.close()

@router.message(Command("promo", "promocode"))
async def cmd_promo(message: Message):
    """Активация промокода"""
    user_id = message.from_user.id
    args = message.text.split()[1:] if len(message.text.split()) > 1 else []
    
    if len(args) < 1:
        await message.answer(
            "Использование: /promo [код]\n"
            "Пример: /promo KITTENS777\n\n"
            "Доступные промокоды:\n"
            "KITTENS777 - 1000 монет (30 активаций)\n"
            "START1000 - 1000 монет\n"
            "BONUS500 - 500 монет\n"
            "MINER - 2500 монет\n"
            "FACTORY - 3000 монет"
        )
        return
    
    promo_code = args[0].upper().strip()
    
    # Проверяем существует ли промокод
    if promo_code not in PROMO_CODES:
        await message.answer("Промокод не найден.")
        return
    
    promo_data = PROMO_CODES[promo_code]
    
    # Проверяем срок действия
    if promo_data["expires"] and time.time() > promo_data["expires"]:
        await message.answer("Промокод истек.")
        return
    
    # Проверяем лимиты использования
    if promo_data["uses_left"] <= 0:
        await message.answer("Промокод уже использован максимальное количество раз.")
        return
    
    conn = sqlite3.connect('mindustry.db', timeout=30)
    cursor = conn.cursor()
    
    # Проверяем использовал ли пользователь уже этот промокод
    cursor.execute("SELECT 1 FROM used_promocodes WHERE user_id = ? AND promo_code = ?", 
                  (user_id, promo_code))
    if cursor.fetchone():
        await message.answer("Вы уже использовали этот промокод.")
        conn.close()
        return
    
    # Активируем промокод
    coins_to_add = promo_data["coins"]
    
    # Добавляем монеты
    cursor.execute("UPDATE users SET coins = coins + ? WHERE user_id = ?", 
                  (coins_to_add, user_id))
    
    # Записываем использование
    cursor.execute("INSERT INTO used_promocodes (user_id, promo_code) VALUES (?, ?)", 
                  (user_id, promo_code))
    
    # Уменьшаем количество доступных использований
    PROMO_CODES[promo_code]["uses_left"] -= 1
    
    conn.commit()
    
    # Получаем новый баланс
    cursor.execute("SELECT coins FROM users WHERE user_id = ?", (user_id,))
    new_balance = cursor.fetchone()[0]
    
    conn.close()
    
    await message.answer(
        f"Промокод активирован.\n\n"
        f"Код: {promo_code}\n"
        f"Получено: {coins_to_add} монет\n"
        f"Новый баланс: {new_balance} монет\n\n"
        f"Осталось активаций: {PROMO_CODES[promo_code]['uses_left']}"
    )

@router.message(Command("create_promo"))
async def cmd_create_promo(message: Message):
    """Создание нового промокода (админ)"""
    user_id = message.from_user.id
    
    # Админ проверка
    ADMIN_IDS = {123456789}  # Замените на ваш ID
    if user_id not in ADMIN_IDS:
        await message.answer("У вас нет прав для этой команды.")
        return
    
    args = message.text.split()[1:] if len(message.text.split()) > 1 else []
    
    if len(args) < 2:
        await message.answer(
            "Использование: /create_promo [код] [монеты] [использований]\n"
            "Пример: /create_promo TEST1000 1000 50\n"
            "Пример с сроком: /create_promo NEW2025 2000 30 1735689600"
        )
        return
    
    promo_code = args[0].upper()
    try:
        coins = int(args[1])
        uses = int(args[2]) if len(args) > 2 else 100
        expires = int(args[3]) if len(args) > 3 else None
    except ValueError:
        await message.answer("Неверные параметры. Используйте числа.")
        return
    
    # Добавляем промокод
    PROMO_CODES[promo_code] = {
        "coins": coins,
        "uses_left": uses,
        "expires": expires
    }
    
    expires_text = f"до {time.ctime(expires)}" if expires else "без срока"
    
    await message.answer(
        f"Промокод создан.\n\n"
        f"Код: {promo_code}\n"
        f"Монет: {coins}\n"
        f"Использований: {uses}\n"
        f"Срок: {expires_text}"
    )

# Инициализация БД при импорте
import asyncio
asyncio.run(init_promo_db())
