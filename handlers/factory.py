# handlers/factory.py - Заводы (обновленная версия с потреблением)
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
import sqlite3
from config import FACTORIES, RESOURCES
from core import get_user_limits

router = Router()

@router.message(Command("factory"))
async def cmd_factory_redirect(message: Message):
    await message.answer("Используй меню /mono для покупки заводов")

@router.callback_query(F.data.startswith("buy_factory_"))
async def buy_factory_callback(callback: CallbackQuery):
    factory_id = callback.data.replace("buy_factory_", "")
    user_id = callback.from_user.id

    factory_data = None
    for key, data in FACTORIES.items():
        if data['id'] == factory_id:
            factory_data = data
            break

    if not factory_data:
        await callback.answer("Ошибка: завод не найден")
        return

    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()

    limits = await get_user_limits(user_id)

    cursor.execute("SELECT SUM(count) FROM user_factories WHERE user_id = ?", (user_id,))
    total_factories = cursor.fetchone()[0] or 0

    if total_factories >= limits["max_factories"]:
        await callback.answer(
            f"Достигнут лимит заводов для вашего ядра ({limits['max_factories']})\n"
            f"Улучшите ядро чтобы расширить лимит",
            show_alert=True
        )
        conn.close()
        return

    cursor.execute("SELECT coins FROM users WHERE user_id = ?", (user_id,))
    balance = cursor.fetchone()[0]

    if balance < factory_data['price']:
        await callback.answer(
            f"Недостаточно монет! Нужно: {factory_data['price']}",
            show_alert=True
        )
        conn.close()
        return

    cursor.execute("""
        INSERT OR IGNORE INTO user_factories (user_id, factory_type, count, last_production)
        VALUES (?, ?, 0, 0)
    """, (user_id, factory_id))

    cursor.execute("""
        UPDATE user_factories
        SET count = count + 1
        WHERE user_id = ? AND factory_type = ?
    """, (user_id, factory_id))

    cursor.execute("""
        UPDATE users
        SET coins = coins - ?
        WHERE user_id = ?
    """, (factory_data['price'], user_id))

    conn.commit()
    conn.close()

    await callback.answer(f"Куплен {factory_data['name']}!")

    try:
        from .mono import show_factories
        await show_factories(callback)
    except:
        pass

@router.message(Command("myfactories"))
async def cmd_myfactories(message: Message):
    user_id = message.from_user.id

    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()

    cursor.execute("""
        SELECT factory_type, count, last_production
        FROM user_factories
        WHERE user_id = ? AND count > 0
        ORDER BY count DESC
    """, (user_id,))

    factories = cursor.fetchall()

    if not factories:
        await message.answer("У вас нет заводов. Купите их в меню /mono")
        conn.close()
        return

    cursor.execute("SELECT coins FROM users WHERE user_id = ?", (user_id,))
    balance = cursor.fetchone()[0]

    text = f"Ваши заводы (баланс: {balance} монет):\n\n"

    for factory_id, count, last_prod in factories:
        name = "Неизвестный"
        factory_data = None
        for key, data in FACTORIES.items():
            if data['id'] == factory_id:
                name = data['name']
                factory_data = data
                break

        text += f"• {name}: {count} шт.\n"

        if factory_data:
            produces = list(factory_data['produces'].keys())[0]
            produces_rus = RESOURCES.get(produces, produces)
            produces_amt = list(factory_data['produces'].values())[0]

            text += f"  Производит: {produces_amt} {produces_rus}\n"

            consumes = []
            for res, amt in factory_data['consumes'].items():
                res_rus = RESOURCES.get(res, res)
                consumes.append(f"{amt} {res_rus}")
            text += f"  Потребляет: {', '.join(consumes)}\n"

    conn.close()
    await message.answer(text)