# services/market.py - Динамические цены и инфляция
import sqlite3
import time
import json
import random
from config import BASE_PRICES, MARKET_CONFIG

class Market:
    def __init__(self):
        self.current_prices = BASE_PRICES.copy()
        self.demand = {resource: 100 for resource in BASE_PRICES}
        self.last_update = 0

    async def load_state(self):
        conn = sqlite3.connect('mindustry.db', timeout=30)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS market_state (
                key TEXT PRIMARY KEY,
                value TEXT,
                updated_at INTEGER
            )
        ''')
        cursor.execute("SELECT value FROM market_state WHERE key = 'prices'")
        result = cursor.fetchone()
        if result:
            self.current_prices.update(json.loads(result[0]))
        cursor.execute("SELECT value FROM market_state WHERE key = 'demand'")
        result = cursor.fetchone()
        if result:
            self.demand.update(json.loads(result[0]))
        cursor.execute("SELECT value FROM market_state WHERE key = 'last_update'")
        result = cursor.fetchone()
        if result:
            self.last_update = int(result[0])
        conn.close()

    async def save_state(self):
        conn = sqlite3.connect('mindustry.db', timeout=30)
        cursor = conn.cursor()
        current_time = int(time.time())
        cursor.execute('INSERT OR REPLACE INTO market_state (key, value, updated_at) VALUES (?, ?, ?)',
                       ('prices', json.dumps(self.current_prices), current_time))
        cursor.execute('INSERT OR REPLACE INTO market_state (key, value, updated_at) VALUES (?, ?, ?)',
                       ('demand', json.dumps(self.demand), current_time))
        cursor.execute('INSERT OR REPLACE INTO market_state (key, value, updated_at) VALUES (?, ?, ?)',
                       ('last_update', str(current_time), current_time))
        conn.commit()
        conn.close()

    def calculate_price(self, resource, base_price):
        demand_multiplier = self.demand.get(resource, 100) / 100
        days_passed = (time.time() - self.last_update) / (24 * 3600)
        inflation_multiplier = 1 + (MARKET_CONFIG["inflation_rate"] * days_passed)
        price = int(base_price * demand_multiplier * inflation_multiplier)
        min_price = int(base_price * MARKET_CONFIG["price_limits"]["min_multiplier"])
        max_price = int(base_price * MARKET_CONFIG["price_limits"]["max_multiplier"])
        return max(min_price, min(price, max_price))

    async def update_prices(self):
        current_time = int(time.time())
        if current_time - self.last_update < MARKET_CONFIG["update_interval"]:
            return
        conn = sqlite3.connect('mindustry.db', timeout=30)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sales_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                resource TEXT,
                amount INTEGER,
                sold_at INTEGER
            )
        ''')
        cursor.execute('''
            SELECT resource, SUM(amount) as total_sold
            FROM sales_history
            WHERE sold_at > ?
            GROUP BY resource
        ''', (current_time - MARKET_CONFIG["update_interval"],))
        sales = cursor.fetchall()
        for resource, amount in sales:
            if resource in self.demand:
                self.demand[resource] += amount * MARKET_CONFIG["demand_factor"]
                volatility = MARKET_CONFIG["volatility"].get(resource, 0.2)
                self.demand[resource] *= (1 + (random.random() - 0.5) * volatility)
                self.demand[resource] = max(50, min(200, self.demand[resource]))
        for resource, base_price in BASE_PRICES.items():
            self.current_prices[resource] = self.calculate_price(resource, base_price)
        self.last_update = current_time
        await self.save_state()
        conn.close()

    def get_price(self, resource, is_buying=True):
        base = self.current_prices.get(resource, BASE_PRICES.get(resource, 10))
        if is_buying:
            return int(base * 1.2)
        else:
            return int(base * 0.8)

    async def record_sale(self, resource, amount):
        conn = sqlite3.connect('mindustry.db', timeout=30)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sales_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                resource TEXT,
                amount INTEGER,
                sold_at INTEGER
            )
        ''')
        cursor.execute('INSERT INTO sales_history (resource, amount, sold_at) VALUES (?, ?, ?)',
                       (resource, amount, int(time.time())))
        conn.commit()
        conn.close()

market = Market()

async def market_update_loop(bot, interval_seconds=None):
    if interval_seconds is None:
        interval_seconds = MARKET_CONFIG["update_interval"]
    await market.load_state()
    while True:
        try:
            await market.update_prices()
        except Exception as e:
            print(f"Ошибка в market_update_loop: {e}")
        await asyncio.sleep(interval_seconds)