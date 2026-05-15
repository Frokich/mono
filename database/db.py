 # database/db.py
import sqlite3
import time

DATABASE_PATH = 'mindustry.db'

async def init_db():
    return True

async def get_user(user_id: int):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    
    if not user:
        cursor.execute("INSERT INTO users (user_id, coins) VALUES (?, 1000)", (user_id,))
        conn.commit()
        cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        user = cursor.fetchone()
    
    conn.close()
    return user

async def update_user_coins(user_id: int, amount: int):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute("UPDATE users SET coins = coins + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

async def get_user_resources(user_id: int):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT resource, amount FROM user_resources WHERE user_id = ? AND amount > 0", (user_id,))
    resources = cursor.fetchall()
    conn.close()
    return dict(resources) if resources else {}

async def update_user_resource(user_id: int, resource: str, amount: int):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute("INSERT OR IGNORE INTO user_resources (user_id, resource, amount) VALUES (?, ?, 0)", (user_id, resource))
    cursor.execute("UPDATE user_resources SET amount = amount + ? WHERE user_id = ? AND resource = ?", (amount, user_id, resource))
    conn.commit()
    conn.close()

async def get_user_bank(user_id: int):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT amount FROM user_bank WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    
    if not result:
        cursor.execute("INSERT INTO user_bank (user_id, amount) VALUES (?, 0)", (user_id,))
        conn.commit()
        amount = 0
    else:
        amount = result[0]
    
    conn.close()
    return amount

async def update_user_bank(user_id: int, amount: int):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute("INSERT OR IGNORE INTO user_bank (user_id, amount) VALUES (?, 0)", (user_id,))
    cursor.execute("UPDATE user_bank SET amount = amount + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

async def get_fire_stats(user_id: int):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute("INSERT OR IGNORE INTO user_stats (user_id) VALUES (?)", (user_id,))
    cursor.execute("SELECT total_fires, factories_destroyed FROM user_stats WHERE user_id = ?", (user_id,))
    stats = cursor.fetchone()
    conn.close()
    
    if stats:
        return {"total_fires": stats[0], "factories_destroyed": stats[1]}
    return {"total_fires": 0, "factories_destroyed": 0}

async def record_fire(user_id: int, destroyed_factories: list):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute("INSERT OR IGNORE INTO user_stats (user_id) VALUES (?)", (user_id,))
    cursor.execute("UPDATE user_stats SET total_fires = total_fires + 1, factories_destroyed = factories_destroyed + ? WHERE user_id = ?", (len(destroyed_factories), user_id))
    
    destroyed_str = ", ".join(destroyed_factories)
    cursor.execute("INSERT INTO fire_history (user_id, fire_time, destroyed_factories) VALUES (?, ?, ?)", (user_id, int(time.time()), destroyed_str))
    
    conn.commit()
    conn.close()

async def load_banned():
    return set(), set()
