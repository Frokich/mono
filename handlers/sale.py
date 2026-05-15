# handlers/sale.py - Продажа ресурсов с динамическими ценами и защитой ресурсов
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
import sqlite3
import shlex
from config import RESOURCES
from services.market import market

router = Router()

def calculate_sell_price(resource, amount):
    price_per_unit = market.get_price(resource, is_buying=False)
    return price_per_unit * amount

@router.message(Command("sell"))
async def cmd_sell(message: Message):
    user_id = message.from_user.id
    args = message.text.split()[1:] if len(message.text.split()) > 1 else []

    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()

    cursor.execute("SELECT resource, amount FROM user_resources WHERE user_id = ? AND amount > 0", (user_id,))
    resources = cursor.fetchall()
    cursor.execute("SELECT coins FROM users WHERE user_id = ?", (user_id,))
    balance = cursor.fetchone()[0]
    conn.close()

    if not resources:
        await message.answer("У вас нет ресурсов для продажи.")
        return

    if not args:
        text = f"Ваш баланс: {balance} монет\n\nДоступные ресурсы:\n"
        for res, amt in resources:
            rus = RESOURCES.get(res, res)
            price = market.get_price(res, is_buying=False)
            total = price * amt
            text += f"{rus}: {amt} ед. (по {price} за ед.) = {total} монет\n"
        text += "\nКоманды:\n/sell все - продать всё\n/sell все кроме [ресурс1] [ресурс2] - продать всё, кроме указанных\n/sell [ресурс] [количество]"
        await message.answer(text)
        return

    # Обработка "все кроме"
    if args[0].lower() == "все" and len(args) > 2 and args[1].lower() == "кроме":
        exclude_resources = [r.lower() for r in args[2:]]
        await sell_all_except(user_id, message, exclude_resources)
        return

    if args[0].lower() == "все":
        await sell_all(user_id, message)
        return

    if len(args) < 2:
        await message.answer("Использование: /sell [ресурс] [количество]")
        return

    resource_name = args[0].lower()
    try:
        amount = int(args[1])
    except ValueError:
        await message.answer("Количество должно быть числом")
        return

    # Находим ресурс
    resource_eng = None
    for eng, rus in RESOURCES.items():
        if rus.lower() == resource_name or eng.lower() == resource_name:
            resource_eng = eng
            break

    if not resource_eng:
        await message.answer("Ресурс не найден")
        return

    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()

    cursor.execute("SELECT amount FROM user_resources WHERE user_id = ? AND resource = ?", (user_id, resource_eng))
    result = cursor.fetchone()
    if not result or result[0] < amount:
        await message.answer(f"Недостаточно {RESOURCES.get(resource_eng, resource_eng)}. У вас: {result[0] if result else 0}")
        conn.close()
        return

    price_per_unit = market.get_price(resource_eng, is_buying=False)
    total = price_per_unit * amount

    cursor.execute("UPDATE user_resources SET amount = amount - ? WHERE user_id = ? AND resource = ?", (amount, user_id, resource_eng))
    cursor.execute("UPDATE users SET coins = coins + ? WHERE user_id = ?", (total, user_id))
    cursor.execute("SELECT coins FROM users WHERE user_id = ?", (user_id,))
    new_balance = cursor.fetchone()[0]
    conn.commit()
    conn.close()

    await market.record_sale(resource_eng, amount)

    await message.answer(
        f"Продано {amount} {RESOURCES.get(resource_eng, resource_eng)}\n"
        f"Цена за ед.: {price_per_unit}\n"
        f"Получено: {total} монет\n"
        f"Новый баланс: {new_balance}"
    )

async def sell_all(user_id, message):
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()

    cursor.execute("SELECT resource, amount FROM user_resources WHERE user_id = ? AND amount > 0", (user_id,))
    resources = cursor.fetchall()

    if not resources:
        await message.answer("Нет ресурсов для продажи")
        conn.close()
        return

    total_earned = 0
    sold_list = []

    for res, amt in resources:
        price = market.get_price(res, is_buying=False)
        total = price * amt
        total_earned += total
        sold_list.append(f"{amt} {RESOURCES.get(res, res)}")
        cursor.execute("UPDATE user_resources SET amount = 0 WHERE user_id = ? AND resource = ?", (user_id, res))
        await market.record_sale(res, amt)

    cursor.execute("UPDATE users SET coins = coins + ? WHERE user_id = ?", (total_earned, user_id))
    cursor.execute("SELECT coins FROM users WHERE user_id = ?", (user_id,))
    new_balance = cursor.fetchone()[0]
    conn.commit()
    conn.close()

    await message.answer(
        f"Продано всё:\n{', '.join(sold_list)}\n"
        f"Получено: {total_earned} монет\n"
        f"Новый баланс: {new_balance}"
    )

async def sell_all_except(user_id, message, exclude):
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()

    cursor.execute("SELECT resource, amount FROM user_resources WHERE user_id = ? AND amount > 0", (user_id,))
    resources = cursor.fetchall()

    if not resources:
        await message.answer("Нет ресурсов для продажи")
        conn.close()
        return

    # Преобразуем исключаемые названия в английские ключи
    exclude_eng = set()
    for ex in exclude:
        for eng, rus in RESOURCES.items():
            if rus.lower() == ex or eng.lower() == ex:
                exclude_eng.add(eng)
                break

    total_earned = 0
    sold_list = []

    for res, amt in resources:
        if res in exclude_eng:
            continue
        price = market.get_price(res, is_buying=False)
        total = price * amt
        total_earned += total
        sold_list.append(f"{amt} {RESOURCES.get(res, res)}")
        cursor.execute("UPDATE user_resources SET amount = 0 WHERE user_id = ? AND resource = ?", (user_id, res))
        await market.record_sale(res, amt)

    if not sold_list:
        await message.answer("Нет ресурсов для продажи (все указанные исключены)")
        conn.close()
        return

    cursor.execute("UPDATE users SET coins = coins + ? WHERE user_id = ?", (total_earned, user_id))
    cursor.execute("SELECT coins FROM users WHERE user_id = ?", (user_id,))
    new_balance = cursor.fetchone()[0]
    conn.commit()
    conn.close()

    await message.answer(
        f"Продано всё кроме указанных:\n{', '.join(sold_list)}\n"
        f"Получено: {total_earned} монет\n"
        f"Новый баланс: {new_balance}"
    )