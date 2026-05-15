#!/bin/bash
cd /mindustry_bot
source venv/bin/activate 2>/dev/null || python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python3 main.py
