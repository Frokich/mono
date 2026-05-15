# handlers/mono.py - Главное меню (Часть 1)
import sqlite3
import time
import random
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from services.market import market
from config import RESOURCES, DRILLS, FACTORIES, BASE_PRICES, MINING_COOLDOWN
from typing import Union

router = Router()

def get_main_keyboard(user_id: int):
    buttons = [
        [InlineKeyboardButton(text="Буры", callback_data=f"menu_drills_{user_id}")],
        [InlineKeyboardButton(text="Заводы", callback_data=f"menu_factories_{user_id}")],
        [InlineKeyboardButton(text="Управление ядром", callback_data=f"menu_core_{user_id}")],
        [InlineKeyboardButton(text="Топ игроков", callback_data=f"menu_top_{user_id}")],
        [InlineKeyboardButton(text="Продать ресурсы", callback_data=f"menu_sell_{user_id}")],
        [InlineKeyboardButton(text="Копать", callback_data=f"menu_mine_{user_id}")],
        [InlineKeyboardButton(text="Текущие цены", callback_data=f"menu_prices_{user_id}")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

@router.message(Command("mono"))
async def cmd_mono(message: Message):
    user_id = message.from_user.id
    username = message.from_user.first_name
    await show_main_menu(message, user_id, username)

async def show_main_menu(event: Union[Message, CallbackQuery], user_id: int, username: str):
    text = f"Привет, {username}!\nВыбери действие:"
    keyboard = get_main_keyboard(user_id)
    
    if isinstance(event, Message):
        await event.answer(text, reply_markup=keyboard)
    else:
        if event.message.text != text:
            await event.message.edit_text(text, reply_markup=keyboard)
# ---------- Буры ----------
@router.callback_query(F.data.startswith("menu_drills_"))
async def show_drills(callback: CallbackQuery):
    data_user_id = int(callback.data.split("_")[-1])
    if callback.from_user.id != data_user_id:
        await callback.answer("Это не ваше меню!", show_alert=True)
        return
    
    user_id = callback.from_user.id
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT drill_type, count FROM user_drills WHERE user_id = ? AND count > 0", (user_id,))
    user_drills = {row[0]: row[1] for row in cursor.fetchall()}
    
    cursor.execute("SELECT coins FROM users WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    balance = result[0] if result else 0
    
    conn.close()
    
    text = f"Баланс: {balance} монет\n\nДоступные буры:\n\n"
    buttons = []
    
    for key, data in DRILLS.items():
        owned = user_drills.get(data['id'], 0)
        text += f"{data['name']}\n"
        text += f"  Цена: {data['price']} | Есть: {owned}/{data['max_amount']}\n"
        text += f"  Интервал: {data['cooldown']//60} мин | Добыча: {data.get('amount_per_cycle',2)} ед\n\n"
        buttons.append([InlineKeyboardButton(text=f"{data['name']} (купить)", callback_data=f"buy_drill_{data['id']}_{user_id}")])
    
    buttons.append([InlineKeyboardButton(text="Назад", callback_data=f"back_to_main_{user_id}")])
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    
    await callback.message.edit_text(text, reply_markup=keyboard)

@router.callback_query(F.data.startswith("buy_drill_"))
async def buy_drill_callback(callback: CallbackQuery):
    parts = callback.data.split("_")
    
    try:
        data_user_id = int(parts[-1])
    except ValueError:
        await callback.answer("Ошибка: неверный ID пользователя", show_alert=True)
        return
    
    drill_id = "_".join(parts[2:-1])
    
    if callback.from_user.id != data_user_id:
        await callback.answer("Это не ваше меню!", show_alert=True)
        return
    
    user_id = callback.from_user.id
    
    drill_data = None
    for key, data in DRILLS.items():
        if data['id'] == drill_id:
            drill_data = data
            break
    
    if not drill_data:
        await callback.answer("Ошибка: бур не найден", show_alert=True)
        return
    
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    
    from core import get_user_limits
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
    result = cursor.fetchone()
    balance = result[0] if result else 0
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
    await show_drills(callback)

# ---------- Заводы ----------
@router.callback_query(F.data.startswith("menu_factories_"))
async def show_factories(callback: CallbackQuery):
    data_user_id = int(callback.data.split("_")[-1])
    if callback.from_user.id != data_user_id:
        await callback.answer("Это не ваше меню!", show_alert=True)
        return
    
    user_id = callback.from_user.id
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT factory_type, count FROM user_factories WHERE user_id = ? AND count > 0", (user_id,))
    user_factories = {row[0]: row[1] for row in cursor.fetchall()}
    
    cursor.execute("SELECT coins FROM users WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    balance = result[0] if result else 0
    
    conn.close()
    
    text = f"Баланс: {balance} монет\n\nДоступные заводы:\n\n"
    buttons = []
    
    for key, data in FACTORIES.items():
        owned = user_factories.get(data['id'], 0)
        produces_rus = RESOURCES.get(list(data['produces'].keys())[0], "?")
        text += f"{data['name']}\n"
        text += f"  Цена: {data['price']} | Есть: {owned}\n"
        text += f"  Производит: {list(data['produces'].values())[0]} {produces_rus} за {data['cooldown']//60} мин\n"
        consume_text = ", ".join([f"{v} {RESOURCES.get(k, k)}" for k, v in data['consumes'].items()])
        text += f"  Потребляет: {consume_text}\n\n"
        buttons.append([InlineKeyboardButton(text=f"{data['name']} (купить)", callback_data=f"buy_factory_{data['id']}_{user_id}")])
    
    buttons.append([InlineKeyboardButton(text="Назад", callback_data=f"back_to_main_{user_id}")])
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    
    await callback.message.edit_text(text, reply_markup=keyboard)

@router.callback_query(F.data.startswith("buy_factory_"))
async def buy_factory_callback(callback: CallbackQuery):
    parts = callback.data.split("_")
    
    try:
        data_user_id = int(parts[-1])
    except ValueError:
        await callback.answer("Ошибка: неверный ID пользователя", show_alert=True)
        return
    
    factory_id = "_".join(parts[2:-1])
    
    if callback.from_user.id != data_user_id:
        await callback.answer("Это не ваше меню!", show_alert=True)
        return
    
    user_id = callback.from_user.id
    
    factory_data = None
    for key, data in FACTORIES.items():
        if data['id'] == factory_id:
            factory_data = data
            break
    
    if not factory_data:
        await callback.answer("Ошибка: завод не найден", show_alert=True)
        return
    
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    
    from core import get_user_limits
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
    result = cursor.fetchone()
    balance = result[0] if result else 0
    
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
    await show_factories(callback)

# ---------- Управление ядром ----------
@router.callback_query(F.data.startswith("menu_core_"))
async def show_core(callback: CallbackQuery):
    data_user_id = int(callback.data.split("_")[-1])
    if callback.from_user.id != data_user_id:
        await callback.answer("Это не ваше меню!", show_alert=True)
        return
    
    user_id = callback.from_user.id
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT coins FROM users WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    balance = result[0] if result else 0
    
    cursor.execute("SELECT factory_type, count FROM user_factories WHERE user_id = ? AND count > 0", (user_id,))
    factories = cursor.fetchall()
    
    cursor.execute("SELECT resource, amount FROM user_resources WHERE user_id = ? AND amount > 0", (user_id,))
    resources = cursor.fetchall()
    
    from core import get_user_limits
    limits = await get_user_limits(user_id)
    
    conn.close()
    
    text = f"Управление ядром\n\n"
    text += f"Монет: {balance}\n"
    text += f"Уровень ядра: {limits['level_name']} ({limits['level']})\n"
    text += f"Буры: {limits['current_drills']}/{limits['max_drills']}\n"
    text += f"Заводы: {limits['current_factories']}/{limits['max_factories']}\n\n"
    
    if factories:
        text += "Заводы:\n"
        for f_id, cnt in factories:
            name = "Неизвестный"
            for d in FACTORIES.values():
                if d['id'] == f_id:
                    name = d['name']
                    break
            text += f"  {name}: {cnt} шт.\n"
    else:
        text += "Заводов нет\n"
    
    if resources:
        text += "\nРесурсы:\n"
        for r_id, amt in resources[:10]:
            rname = RESOURCES.get(r_id, r_id)
            text += f"  {rname}: {amt}\n"
        if len(resources) > 10:
            text += f"  ... и еще {len(resources)-10}\n"
    else:
        text += "\nРесурсов нет\n"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Назад", callback_data=f"back_to_main_{user_id}")]
    ])
    await callback.message.edit_text(text, reply_markup=keyboard)
# ---------- Топ игроков ----------
@router.callback_query(F.data.startswith("menu_top_"))
async def show_top(callback: CallbackQuery):
    data_user_id = int(callback.data.split("_")[-1])
    if callback.from_user.id != data_user_id:
        await callback.answer("Это не ваше меню!", show_alert=True)
        return
    
    user_id = callback.from_user.id
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    cursor.execute("SELECT username, coins FROM users WHERE username IS NOT NULL ORDER BY coins DESC LIMIT 10")
    top = cursor.fetchall()
    conn.close()
    
    text = "Топ игроков по монетам\n\n"
    for i, (name, coins) in enumerate(top, 1):
        text += f"{i}. {name}: {coins} монет\n"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Назад", callback_data=f"back_to_main_{user_id}")]
    ])
    await callback.message.edit_text(text, reply_markup=keyboard)

# ---------- Продажа ресурсов ----------
@router.callback_query(F.data.startswith("menu_sell_"))
async def show_sell_menu(callback: CallbackQuery):
    data_user_id = int(callback.data.split("_")[-1])
    if callback.from_user.id != data_user_id:
        await callback.answer("Это не ваше меню!", show_alert=True)
        return
    
    user_id = callback.from_user.id
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT resource, amount FROM user_resources WHERE user_id = ? AND amount > 0", (user_id,))
    resources = cursor.fetchall()
    
    cursor.execute("SELECT coins FROM users WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    balance = result[0] if result else 0
    
    conn.close()
    
    if not resources:
        text = "У вас нет ресурсов для продажи."
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Назад", callback_data=f"back_to_main_{user_id}")]
        ])
        await callback.message.edit_text(text, reply_markup=keyboard)
        return
    
    text = f"Баланс: {balance} монет\n\nВыбери ресурс для продажи:\n"
    buttons = []
    for res, amount in resources:
        rus = RESOURCES.get(res, res)
        price_per = market.get_price(res, is_buying=False)
        total = price_per * amount
        text += f"\n{rus}: {amount} ед. (по {price_per}/ед) = {total} монет"
        buttons.append([InlineKeyboardButton(text=f"Продать {rus}", callback_data=f"sell_res_{res}_{user_id}")])
    
    buttons.append([InlineKeyboardButton(text="Назад", callback_data=f"back_to_main_{user_id}")])
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.edit_text(text, reply_markup=keyboard)

@router.callback_query(F.data.startswith("sell_res_"))
async def sell_resource_callback(callback: CallbackQuery):
    parts = callback.data.split("_")
    if len(parts) < 3:
        await callback.answer("Ошибка формата", show_alert=True)
        return
    
    resource = parts[2]
    try:
        data_user_id = int(parts[-1])
    except ValueError:
        await callback.answer("Ошибка: неверный ID пользователя", show_alert=True)
        return
    
    if callback.from_user.id != data_user_id:
        await callback.answer("Это не ваше меню!", show_alert=True)
        return
    
    user_id = callback.from_user.id
    
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT amount FROM user_resources WHERE user_id = ? AND resource = ?", (user_id, resource))
    result = cursor.fetchone()
    if not result or result[0] <= 0:
        await callback.answer("У вас нет этого ресурса", show_alert=True)
        conn.close()
        return
    
    amount = result[0]
    price_per_unit = market.get_price(resource, is_buying=False)
    total = price_per_unit * amount
    
    cursor.execute("UPDATE user_resources SET amount = 0 WHERE user_id = ? AND resource = ?", (user_id, resource))
    cursor.execute("UPDATE users SET coins = coins + ? WHERE user_id = ?", (total, user_id))
    
    conn.commit()
    conn.close()
    
    await market.record_sale(resource, amount)
    
    rus = RESOURCES.get(resource, resource)
    await callback.answer(f"Продано {amount} {rus} за {total} монет", show_alert=True)
    await show_sell_menu(callback)

# ---------- Копать ----------
@router.callback_query(F.data.startswith("menu_mine_"))
async def cmd_mine_from_menu(callback: CallbackQuery):
    data_user_id = int(callback.data.split("_")[-1])
    if callback.from_user.id != data_user_id:
        await callback.answer("Это не ваше меню!", show_alert=True)
        return
    
    user_id = callback.from_user.id
    current_time = int(time.time())
    
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT last_mine FROM users WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    
    if not result:
        await callback.answer("Сначала зарегистрируйтесь через /start", show_alert=True)
        conn.close()
        return
    
    last_mine = result[0] or 0
    time_since_last = current_time - last_mine
    
    if time_since_last < MINING_COOLDOWN:
        minutes_left = (MINING_COOLDOWN - time_since_last) // 60
        seconds_left = (MINING_COOLDOWN - time_since_last) % 60
        await callback.answer(f"До следующей добычи: {minutes_left} мин {seconds_left} сек", show_alert=True)
        conn.close()
        return
    
    amount_mined = random.randint(1, 3)
    resources = ["copper", "lead", "scrap", "sand"]
    resource = random.choice(resources)
    resource_rus = RESOURCES[resource]
    
    cursor.execute("UPDATE users SET last_mine = ? WHERE user_id = ?", (current_time, user_id))
    cursor.execute("INSERT OR IGNORE INTO user_resources (user_id, resource, amount) VALUES (?, ?, 0)", (user_id, resource))
    cursor.execute("UPDATE user_resources SET amount = amount + ? WHERE user_id = ? AND resource = ?", (amount_mined, user_id, resource))
    
    conn.commit()
    conn.close()
    
    username = callback.from_user.first_name
    text = f"Привет, {username}!\nВыбери действие:"
    keyboard = get_main_keyboard(user_id)
    
    await callback.answer(f"Добыто: {amount_mined} {resource_rus}", show_alert=True)
    
    if callback.message.text != text:
        await callback.message.edit_text(text, reply_markup=keyboard)

# ---------- Текущие цены ----------
@router.callback_query(F.data.startswith("menu_prices_"))
async def show_prices(callback: CallbackQuery):
    data_user_id = int(callback.data.split("_")[-1])
    if callback.from_user.id != data_user_id:
        await callback.answer("Это не ваше меню!", show_alert=True)
        return
    
    user_id = callback.from_user.id
    
    text = "Текущие цены на ресурсы:\n\n"
    text += "Ресурс | Покупка | Продажа\n"
    text += "-" * 30 + "\n"
    
    for resource, base in BASE_PRICES.items():
        rus = RESOURCES.get(resource, resource)
        buy_price = market.get_price(resource, is_buying=True)
        sell_price = market.get_price(resource, is_buying=False)
        text += f"{rus}: {buy_price} / {sell_price}\n"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Назад", callback_data=f"back_to_main_{user_id}")]
    ])
    
    await callback.message.edit_text(text, reply_markup=keyboard)

# ---------- Назад ----------
@router.callback_query(F.data.startswith("back_to_main_"))
async def back_to_main(callback: CallbackQuery):
    data_user_id = int(callback.data.split("_")[-1])
    if callback.from_user.id != data_user_id:
        await callback.answer("Это не ваше меню!", show_alert=True)
        return
    
    user_id = callback.from_user.id
    username = callback.from_user.first_name
    await show_main_menu(callback, user_id, username)

