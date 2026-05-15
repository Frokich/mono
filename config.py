# config.py - Полная конфигурация бота

# ========== РЕСУРСЫ ==========
RESOURCES = {
    "scrap": "Металлолом",
    "sand": "Песок",
    "coal": "Уголь",
    "copper": "Медь",
    "metaglass": "Метастекло",
    "lead": "Свинец",
    "graphite": "Графит",
    "silicon": "Кремний",
    "titanium": "Титан",
    "plastanium": "Пластан",
    "thorium": "Торий",
    "phase_fabric": "Фазовая ткань",
    "surge_alloy": "Кинетический сплав"
}

# ========== ЦЕНЫ РЕСУРСОВ ==========
BASE_PRICES = {
    "scrap": 5,
    "sand": 6,
    "coal": 8,
    "copper": 14,
    "metaglass": 15,
    "lead": 16,
    "graphite": 18,
    "silicon": 21,
    "titanium": 30,
    "plastanium": 97,
    "thorium": 80,
    "phase_fabric": 120,
    "surge_alloy": 300
}

# ========== НАСТРОЙКИ ЭКОНОМИКИ ==========
SELL_MULTIPLIER = 1.0
BUY_MULTIPLIER = 1.5
MINING_COOLDOWN = 15 * 60  # 6 часов

# ========== БУРЫ ==========
DRILLS = {
    "медный": {
        "id": "copper_drill",
        "name": "Медный бур",
        "price": 400,
        "cooldown": 60 * 60,  # 60 минут
        "max_amount": 25,
        "resources": ["copper", "lead", "scrap", "sand", "coal"],
        "amount_per_cycle": 2
    },
    "механический": {
        "id": "mechanical_drill",
        "name": "Механический бур",
        "price": 1000,
        "cooldown": 40 * 60,  # 40 минут
        "max_amount": 20,
        "resources": ["copper", "lead", "scrap", "sand", "titanium", "coal"],
        "amount_per_cycle": 2
    },
    "лазерный": {
        "id": "laser_drill",
        "name": "Лазерный бур",
        "price": 2500,
        "cooldown": 100 * 60,  # 100 минут
        "max_amount": 10,
        "resources": ["copper", "lead", "scrap", "sand", "titanium", "thorium", "coal"],
        "amount_per_cycle": 2
    },
    "вбу": {
        "id": "vbu_drill",
        "name": "В.Б.У.",
        "price": 3000,
        "cooldown": 70 * 60,  # 70 минут
        "max_amount": 5,
        "resources": ["copper", "lead", "titanium", "thorium", "coal", "sand"],
        "amount_per_cycle": 3
    }
}

# ========== ЗАВОДЫ ==========
FACTORIES = {
    "графитовый": {
        "id": "graphite_press",
        "name": "Графитовый пресс",
        "price": 240,
        "cooldown": 60 * 60,
        "consumes": {"coal": 2},
        "produces": {"graphite": 1}
    },
    "метастекло": {
        "id": "metaglass_furnace",
        "name": "Печь метастекла",
        "price": 290,
        "cooldown": 22 * 60,
        "consumes": {"sand": 2, "lead": 2},
        "produces": {"metaglass": 3}
    },
    "мультипресс": {
        "id": "multi_press",
        "name": "Мульти пресс",
        "price": 580,
        "cooldown": 30 * 60,
        "consumes": {"coal": 4},
        "produces": {"graphite": 2}
    },
    "кремниевая": {
        "id": "silicon_smelter",
        "name": "Кремниевая плавильня",
        "price": 490,
        "cooldown": 30 * 60,
        "consumes": {"coal": 2, "sand": 4},
        "produces": {"silicon": 2}
    },
    "тигель": {
        "id": "silicon_crucible",
        "name": "Кремниевый тигель",
        "price": 820,
        "cooldown": 100 * 60,
        "consumes": {"coal": 3, "sand": 5, "lead": 1},
        "produces": {"silicon": 4}
    },
    "пластановый": {
        "id": "plastanium_compressor",
        "name": "Пластановый компрессор",
        "price": 780,
        "cooldown": 48 * 60,
        "consumes": {"titanium": 3},
        "produces": {"plastanium": 1}
    },
    "фазовый": {
        "id": "phase_weaver",
        "name": "Фазовый ткач",
        "price": 1250,
        "cooldown": 50 * 60,
        "consumes": {"thorium": 1, "sand": 5},
        "produces": {"phase_fabric": 1}
    },
    "кинетический": {
        "id": "surge_smelter",
        "name": "Кинетическая плавильня",
        "price": 2250,
        "cooldown": 20 * 60 * 60,
        "consumes": {"copper": 3, "lead": 4, "titanium": 2, "silicon": 3},
        "produces": {"surge_alloy": 1}
    }
}

# ========== СИСТЕМА УРОВНЕЙ ЯДРА ==========
CORE_LEVELS = {
    1: {
        "name": "Фрагмент",
        "price": 0,
        "max_drills": 10,
        "max_factories": 5
    },
    2: {
        "name": "Фракция",
        "price": 5500,
        "max_drills": 20,
        "max_factories": 10
    },
    3: {
        "name": "Частица",
        "price": 15000,
        "max_drills": 35,
        "max_factories": 15
    },
    4: {
        "name": "Кластер",
        "price": 90800,
        "max_drills": 45,
        "max_factories": 20
    },
    5: {
        "name": "Молекула",
        "price": 159000,
        "max_drills": 55,
        "max_factories": 25
    },
    6: {
        "name": "Атом",
        "price": 5000000,
        "max_drills": 65,
        "max_factories": 40
    },
    7: {
        "name": "Кварк",
        "price": 1000000000,
        "max_drills": 500,
        "max_factories": 500
    }
}

# ========== НАЛОГИ И ИНФЛЯЦИЯ ==========
TAX_CONFIG = {
    "enabled": True,
    "maintenance_multiplier": 0.005,      # 0.5% в день от стоимости буров/заводов
    "min_balance_for_tax": 5000,           # Налог только если больше 5000 монет
    "wealth_tax_thresholds": [
        {"min": 100000, "max": 500000, "tax": 0.01},     # 1% налог
        {"min": 500000, "max": 2000000, "tax": 0.02},    # 2% налог
        {"min": 2000000, "max": None, "tax": 0.03}       # 3% налог
    ],
    "inflation_rate": 0.0005               # 0.05% инфляции в день
}

# ========== ДИНАМИЧЕСКИЕ ЦЕНЫ ==========
MARKET_CONFIG = {
    "enabled": True,
    "update_interval": 6 * 60 * 60,        # Обновление цен каждые 6 часов
    "volatility": {
        "sand": 0.1,
        "coal": 0.15,
        "copper": 0.2,
        "lead": 0.2,
        "graphite": 0.25,
        "metaglass": 0.25,
        "silicon": 0.3,
        "titanium": 0.3,
        "thorium": 0.35,
        "plastanium": 0.4,
        "phase_fabric": 0.45,
        "surge_alloy": 0.5
    },
    "inflation_rate": 0.001,                # 0.1% к цене каждый день
    "demand_factor": 0.00001,               # Влияние продаж на цену
    "price_limits": {
        "min_multiplier": 0.5,              # Цена не ниже 50% от базовой
        "max_multiplier": 3.0                # Цена не выше 300% от базовой
    }
}
