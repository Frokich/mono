# services/production.py - Автоматическая добыча и производство (с потреблением)
import asyncio
import sqlite3
import time
import random
from config import DRILLS, FACTORIES

async def drill_collection_loop(bot, interval_seconds=300):
    while True:
        try:
            await collect_drill_resources()
        except Exception as e:
            print(f"Ошибка в drill_collection_loop: {e}")
        await asyncio.sleep(interval_seconds)

async def collect_drill_resources():
    conn = sqlite3.connect('mindustry.db', timeout=30)
    try:
        cursor = conn.cursor()
        current_time = int(time.time())

        cursor.execute("SELECT user_id, drill_type, count, last_collection FROM user_drills WHERE count > 0")
        all_drills = cursor.fetchall()

        for user_id, drill_type, count, last_collection in all_drills:
            drill_data = None
            for rus_name, data in DRILLS.items():
                if data['id'] == drill_type:
                    drill_data = data
                    break
            if not drill_data:
                continue

            time_since_last = current_time - (last_collection or 0)
            if time_since_last < drill_data['cooldown']:
                continue

            amount_per_drill = drill_data.get('amount_per_cycle', 2)
            total_resources = {}
            for _ in range(count):
                resource = random.choice(drill_data['resources'])
                total_resources[resource] = total_resources.get(resource, 0) + amount_per_drill

            for resource, amount in total_resources.items():
                cursor.execute("INSERT OR IGNORE INTO user_resources (user_id, resource, amount) VALUES (?, ?, 0)", (user_id, resource))
                cursor.execute("UPDATE user_resources SET amount = amount + ? WHERE user_id = ? AND resource = ?", (amount, user_id, resource))

            cursor.execute("UPDATE user_drills SET last_collection = ? WHERE user_id = ? AND drill_type = ?", (current_time, user_id, drill_type))

        conn.commit()
    finally:
        conn.close()

async def factory_production_loop(bot, interval_seconds=300):
    while True:
        try:
            await produce_factory_resources()
        except Exception as e:
            print(f"Ошибка в factory_production_loop: {e}")
        await asyncio.sleep(interval_seconds)

async def produce_factory_resources():
    conn = sqlite3.connect('mindustry.db', timeout=30)
    try:
        cursor = conn.cursor()
        current_time = int(time.time())

        cursor.execute("SELECT user_id, factory_type, count, last_production FROM user_factories WHERE count > 0")
        all_factories = cursor.fetchall()

        for user_id, factory_type, count, last_production in all_factories:
            factory_data = None
            for rus_name, data in FACTORIES.items():
                if data['id'] == factory_type:
                    factory_data = data
                    break
            if not factory_data:
                continue

            time_since_last = current_time - (last_production or 0)
            if time_since_last < factory_data['cooldown']:
                continue

            can_produce = True
            needed_resources = {}
            for resource, amount_per_factory in factory_data['consumes'].items():
                total_needed = amount_per_factory * count
                needed_resources[resource] = total_needed
                cursor.execute("SELECT amount FROM user_resources WHERE user_id = ? AND resource = ?", (user_id, resource))
                result = cursor.fetchone()
                available = result[0] if result else 0
                if available < total_needed:
                    can_produce = False
                    break

            if can_produce:
                for resource, total_needed in needed_resources.items():
                    cursor.execute("UPDATE user_resources SET amount = amount - ? WHERE user_id = ? AND resource = ?", (total_needed, user_id, resource))

                for resource, amount_per_factory in factory_data['produces'].items():
                    total_produced = amount_per_factory * count
                    cursor.execute("INSERT OR IGNORE INTO user_resources (user_id, resource, amount) VALUES (?, ?, 0)", (user_id, resource))
                    cursor.execute("UPDATE user_resources SET amount = amount + ? WHERE user_id = ? AND resource = ?", (total_produced, user_id, resource))

                cursor.execute("UPDATE user_factories SET last_production = ? WHERE user_id = ? AND factory_type = ?", (current_time, user_id, factory_type))

        conn.commit()
    finally:
        conn.close()