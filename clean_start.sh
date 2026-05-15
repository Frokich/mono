#!/bin/bash
cd /mindustry_bot

echo "1. Убиваем все процессы..."
pkill -9 python 2>/dev/null
sleep 3

echo "2. Очищаем кэш..."
find /tmp -name "*aiogram*" -delete 2>/dev/null
find /mindustry_bot -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null

echo "3. Проверяем handlers..."
ls handlers/

echo "4. Запускаем бота..."
source venv/bin/activate
exec python3 -u main.py
