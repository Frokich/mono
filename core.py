# core.py - Система уровней ядра
import sqlite3
from config import CORE_LEVELS

async def get_user_core(user_id: int):
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_core (
            user_id INTEGER PRIMARY KEY,
            core_level INTEGER DEFAULT 1
        )
    ''')
    cursor.execute("SELECT core_level FROM user_core WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    if not result:
        cursor.execute("INSERT INTO user_core (user_id, core_level) VALUES (?, 1)", (user_id,))
        conn.commit()
        level = 1
    else:
        level = result[0]
    conn.close()
    return level

async def get_user_limits(user_id: int):
    level = await get_user_core(user_id)
    core_data = CORE_LEVELS.get(level, CORE_LEVELS[1])
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    cursor.execute("SELECT SUM(count) FROM user_drills WHERE user_id = ?", (user_id,))
    total_drills = cursor.fetchone()[0] or 0
    cursor.execute("SELECT SUM(count) FROM user_factories WHERE user_id = ?", (user_id,))
    total_factories = cursor.fetchone()[0] or 0
    conn.close()
    return {
        "level": level,
        "level_name": core_data["name"],
        "max_drills": core_data["max_drills"],
        "max_factories": core_data["max_factories"],
        "current_drills": total_drills,
        "current_factories": total_factories,
        "next_level_price": CORE_LEVELS.get(level + 1, {}).get("price", 0) if level < 7 else 0
    }

async def upgrade_core(user_id: int):
    current_level = await get_user_core(user_id)
    if current_level >= 7:
        return {"success": False, "message": "Достигнут максимальный уровень ядра!"}
    next_level = current_level + 1
    next_data = CORE_LEVELS[next_level]
    price = next_data["price"]
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    cursor.execute("SELECT coins FROM users WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    if not result:
        conn.close()
        return {"success": False, "message": "Сначала зарегистрируйтесь!"}
    balance = result[0]
    if balance < price:
        conn.close()
        return {"success": False, "message": f"Недостаточно монет. Нужно: {price}"}
    cursor.execute("UPDATE users SET coins = coins - ? WHERE user_id = ?", (price, user_id))
    cursor.execute("UPDATE user_core SET core_level = ? WHERE user_id = ?", (next_level, user_id))
    cursor.execute("SELECT coins FROM users WHERE user_id = ?", (user_id,))
    new_balance = cursor.fetchone()[0]
    conn.commit()
    conn.close()
    return {
        "success": True,
        "new_level": next_level,
        "level_name": next_data["name"],
        "price": price,
        "new_balance": new_balance,
        "max_drills": next_data["max_drills"],
        "max_factories": next_data["max_factories"]
    }