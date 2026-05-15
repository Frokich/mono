# handlers/drill.py - Буры (обновленная версия с лимитами ядра)
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
import sqlite3
from config import DRILLS
from core import get_user_limits

router = Router()

@router.message(Command("drill"))
async def cmd_drill_redirect(message: Message):
    await message.answer("Используй меню /mono для покупки буров")

@router.callback_query(F.data.startswith("buy_drill_"))
async def buy_drill_callback(callback: CallbackQuery):
    drill_id = callback.data.replace("buy_drill_", "")
    user_id = callback.from_user.id

    drill_data = None
    for key, data in DRILLS.items():
        if data['id'] == drill_id:
            drill_data = data
            break

    if not drill_data:
        await callback.answer("Ошибка: бур не найден")
        return

    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()

    limits = await get_user_limits(user_id)

    cursor.execute("SELECT SUM(count) FROM user_drills WHERE user_id = ?", (user_id,))
    total_drills = cursor.fetchone()[0] or 0

    cursor.execute("SELECT count FROM user_drills WHERE user_id = ? AND drill_type = ?", (user_id, drill_id))
    result = cursor.fetchone()
    current_count = result[0] if result else 0

    if total_drills >= limits["max_drills"]:
        await callback.answer(
            f"Достигнут лимит буров для вашего ядра ({limits['max_drills']})\n"
            f"Улучшите ядро чтобы расширить лимит",
            show_alert=True
        )
        conn.close()
        return

    if current_count >= drill_data['max_amount']:
        await callback.answer(
            f"Максимум {drill_data['name']}: {drill_data['max_amount']} шт.",
            show_alert=True
        )
        conn.close()
        return

    cursor.execute("SELECT coins FROM users WHERE user_id = ?", (user_id,))
    balance = cursor.fetchone()[0]

    if balance < drill_data['price']:
        await callback.answer(
            f"Недостаточно монет! Нужно: {drill_data['price']}",
            show_alert=True
        )
        conn.close()
        return

    cursor.execute("""
        INSERT OR IGNORE INTO user_drills (user_id, drill_type, count, last_collection)
        VALUES (?, ?, 0, 0)
    """, (user_id, drill_id))

    cursor.execute("""
        UPDATE user_drills
        SET count = count + 1
        WHERE user_id = ? AND drill_type = ?
    """, (user_id, drill_id))

    cursor.execute("""
        UPDATE users
        SET coins = coins - ?
        WHERE user_id = ?
    """, (drill_data['price'], user_id))

    conn.commit()
    conn.close()

    await callback.answer(f"Куплен {drill_data['name']}!")

    try:
        from .mono import show_drills
        await show_drills(callback)
    except:
        pass