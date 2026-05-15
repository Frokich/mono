# services/tax_system.py - Налоги и обслуживание
import sqlite3
import time
import random
from config import DRILLS, FACTORIES, TAX_CONFIG

async def maintenance_loop(bot, interval_seconds=86400):
    while True:
        try:
            await collect_maintenance()
            await apply_wealth_tax()
            await apply_inflation()
        except Exception as e:
            print(f"Ошибка в maintenance_loop: {e}")
        await asyncio.sleep(interval_seconds)

async def is_newbie(user_id):
    conn = sqlite3.connect('mindustry.db')
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM user_drills WHERE user_id = ? AND count > 0", (user_id,))
    drills = cursor.fetchone()[0] or 0
    cursor.execute("SELECT COUNT(*) FROM user_factories WHERE user_id = ? AND count > 0", (user_id,))
    factories = cursor.fetchone()[0] or 0
    cursor.execute("SELECT coins FROM users WHERE user_id = ?", (user_id,))
    coins = cursor.fetchone()[0] or 0
    conn.close()
    # Новичок: меньше 5 буров и меньше 3 заводов и монет < 5000
    return (drills + factories < 8) and (coins < 5000)

async def collect_maintenance():
    conn = sqlite3.connect('mindustry.db', timeout=30)
    try:
        cursor = conn.cursor()
        # Буры
        cursor.execute("SELECT ud.user_id, ud.drill_type, ud.count FROM user_drills ud WHERE ud.count > 0")
        drills = cursor.fetchall()
        for user_id, drill_type, count in drills:
            if await is_newbie(user_id):
                continue
            drill_data = next((d for d in DRILLS.values() if d['id'] == drill_type), None)
            if not drill_data:
                continue
            # Налог металлоломом (1 ед. на бур)
            scrap_needed = count
            cursor.execute("SELECT amount FROM user_resources WHERE user_id = ? AND resource = 'scrap'", (user_id,))
            scrap = cursor.fetchone()
            if scrap and scrap[0] >= scrap_needed:
                cursor.execute("UPDATE user_resources SET amount = amount - ? WHERE user_id = ? AND resource = 'scrap'", (scrap_needed, user_id))
            else:
                # Не хватает металлолома - ломается 1 бур
                cursor.execute("UPDATE user_drills SET count = count - 1 WHERE user_id = ? AND drill_type = ? AND count > 0", (user_id, drill_type))
                # можно отправить уведомление
        # Заводы аналогично (можно добавить)
        conn.commit()
    finally:
        conn.close()

async def apply_wealth_tax():
    conn = sqlite3.connect('mindustry.db', timeout=30)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT user_id, coins FROM users WHERE coins > ?", (TAX_CONFIG["min_balance_for_tax"],))
        users = cursor.fetchall()
        for user_id, balance in users:
            if await is_newbie(user_id):
                continue
            tax_rate = 0
            for th in TAX_CONFIG["wealth_tax_thresholds"]:
                if balance >= th["min"] and (th["max"] is None or balance < th["max"]):
                    tax_rate = th["tax"]
                    break
            if tax_rate > 0:
                tax = int(balance * tax_rate)
                cursor.execute("UPDATE users SET coins = coins - ? WHERE user_id = ?", (tax, user_id))
        conn.commit()
    finally:
        conn.close()

async def apply_inflation():
    conn = sqlite3.connect('mindustry.db', timeout=30)
    try:
        cursor = conn.cursor()
        # Инфляция денег
        cursor.execute("SELECT user_id, coins FROM users WHERE coins > 100")
        users = cursor.fetchall()
        for user_id, balance in users:
            if await is_newbie(user_id):
                continue
            loss = int(balance * TAX_CONFIG["inflation_rate"])
            if loss > 0:
                cursor.execute("UPDATE users SET coins = coins - ? WHERE user_id = ?", (loss, user_id))
        conn.commit()
    finally:
        conn.close()