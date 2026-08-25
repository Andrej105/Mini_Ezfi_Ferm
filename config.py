# -*- coding: utf-8 -*-
"""Игровой баланс Mini Farm.

Здесь лежат только данные: культуры, улучшения, декор, уровни, задания
и достижения. Никакой логики — она в calculator.py.
"""

MINUTE = 60
HOUR = 60 * MINUTE


# ---------------------------------------------------------------- культуры

CROPS = {
    "wheat": {
        "name": "Пшеница",
        "name_gen": "пшеницы",
        "icon": "🌾",
        "color": "#E0A828",
        "seed_price": 10,
        "sell_price": 18,
        "grow_seconds": 30 * MINUTE,
        "yield": 3,
        "xp": 4,
        "min_level": 1,
    },
    "carrot": {
        "name": "Морковь",
        "name_gen": "моркови",
        "icon": "🥕",
        "color": "#E8752A",
        "seed_price": 15,
        "sell_price": 28,
        "grow_seconds": 45 * MINUTE,
        "yield": 3,
        "xp": 6,
        "min_level": 2,
    },
    "corn": {
        "name": "Кукуруза",
        "name_gen": "кукурузы",
        "icon": "🌽",
        "color": "#F2C230",
        "seed_price": 20,
        "sell_price": 40,
        "grow_seconds": 1 * HOUR,
        "yield": 2,
        "xp": 9,
        "min_level": 3,
    },
    "pumpkin": {
        "name": "Тыква",
        "name_gen": "тыквы",
        "icon": "🎃",
        "color": "#E86A20",
        "seed_price": 25,
        "sell_price": 62,
        "grow_seconds": 2 * HOUR,
        "yield": 2,
        "xp": 14,
        "min_level": 5,
    },
    "tomato": {
        "name": "Помидор",
        "name_gen": "помидоров",
        "icon": "🍅",
        "color": "#DC4335",
        "seed_price": 35,
        "sell_price": 96,
        "grow_seconds": 3 * HOUR,
        "yield": 2,
        "xp": 20,
        "min_level": 7,
    },
    "strawberry": {
        "name": "Клубника",
        "name_gen": "клубники",
        "icon": "🍓",
        "color": "#E1355A",
        "seed_price": 50,
        "sell_price": 170,
        "grow_seconds": 5 * HOUR,
        "yield": 2,
        "xp": 30,
        "min_level": 9,
    },
}


# --------------------------------------------------------------- улучшения

UPGRADES = {
    "watering_can": {
        "name": "Хорошая лейка",
        "icon": "🪣",
        "desc": "Полив ускоряет рост на 30% вместо 20%",
        "price": 900,
        "max_level": 1,
        "min_level": 2,
    },
    "fertilizer": {
        "name": "Удобрение",
        "icon": "🧪",
        "desc": "Все культуры растут на 6% быстрее",
        "price": 1400,
        "max_level": 3,
        "min_level": 3,
    },
    "market_stall": {
        "name": "Торговая лавка",
        "icon": "🏪",
        "desc": "+8% к цене продажи урожая",
        "price": 2000,
        "max_level": 3,
        "min_level": 4,
    },
    "energy_drink": {
        "name": "Запас энергии",
        "icon": "⚡",
        "desc": "+20 к максимуму энергии",
        "price": 1200,
        "max_level": 3,
        "min_level": 2,
    },
}


# -------------------------------------------------------------------- декор

DECOR = {
    "flowers": {"name": "Клумба", "icon": "🌷", "price": 400, "min_level": 1},
    "tree": {"name": "Яблоня", "icon": "🌳", "price": 600, "min_level": 2},
    "well": {"name": "Колодец", "icon": "🪵", "price": 900, "min_level": 3},
    "pond": {"name": "Пруд", "icon": "🦆", "price": 1300, "min_level": 4},
    "barn": {"name": "Амбар", "icon": "🛖", "price": 2000, "min_level": 6},
    "windmill": {"name": "Мельница", "icon": "🌬️", "price": 3200, "min_level": 8},
}


# ------------------------------------------------------------------ грядки

TOTAL_PLOTS = 12
STARTING_PLOTS = 6

# Стоимость открытия грядки по её номеру (slot).
PLOT_UNLOCK = {
    6: {"price": 500, "min_level": 2},
    7: {"price": 900, "min_level": 3},
    8: {"price": 1500, "min_level": 4},
    9: {"price": 2400, "min_level": 5},
    10: {"price": 3600, "min_level": 7},
    11: {"price": 5200, "min_level": 9},
}


# ---------------------------------------------------------- энергия и опыт

ENERGY_BASE_CAP = 100
ENERGY_PER_LEVEL = 4
ENERGY_REGEN_SECONDS = 60
ENERGY_PER_UPGRADE = 20

COST_PLANT = 2
COST_WATER = 1
COST_HARVEST = 0

XP_BASE = 100
XP_STEP = 125

LEVEL_UP_REWARD_COINS = 150
LEVEL_UP_REWARD_GEMS = 1


# --------------------------------------------------------------- ускорение

# Сколько секунд роста снимает один кристалл.
SECONDS_PER_GEM = 360
MAX_SPEEDUP_GEMS = 40

WATER_BONUS = 0.20
WATER_BONUS_UPGRADED = 0.30
FERTILIZER_BONUS = 0.06
MARKET_BONUS = 0.08


# ---------------------------------------------------------------- стартовые

START_COINS = 500
START_GEMS = 10
START_SEEDS = {"wheat": 5}


# ---------------------------------------------------------------- задания

QUEST_TEMPLATES = [
    {
        "code": "daily_harvest",
        "title": "Собери {amount} {crop_name}",
        "goal_kind": "harvest",
        "amount": 10,
        "reward_coins": 50,
        "reward_xp": 15,
        "reward_gems": 0,
    },
    {
        "code": "daily_plant",
        "title": "Посади {amount} семян",
        "goal_kind": "plant",
        "amount": 8,
        "reward_coins": 40,
        "reward_xp": 12,
        "reward_gems": 0,
    },
    {
        "code": "daily_sell",
        "title": "Продай {amount} единиц урожая",
        "goal_kind": "sell",
        "amount": 15,
        "reward_coins": 70,
        "reward_xp": 18,
        "reward_gems": 1,
    },
]


# ------------------------------------------------------------ достижения

ACHIEVEMENTS = {
    "first_sprout": {
        "name": "Первый росток",
        "desc": "Посади первое семя",
        "icon": "🌱",
        "stat": "planted",
        "goal": 1,
        "reward_coins": 50,
        "reward_gems": 0,
    },
    "first_harvest": {
        "name": "Первый урожай",
        "desc": "Собери первый урожай",
        "icon": "🌾",
        "stat": "harvested",
        "goal": 1,
        "reward_coins": 80,
        "reward_gems": 1,
    },
    "harvester_100": {
        "name": "Работяга",
        "desc": "Собери 100 единиц урожая",
        "icon": "🧑‍🌾",
        "stat": "harvested",
        "goal": 100,
        "reward_coins": 400,
        "reward_gems": 2,
    },
    "harvester_1000": {
        "name": "Хозяин полей",
        "desc": "Собери 1000 единиц урожая",
        "icon": "🚜",
        "stat": "harvested",
        "goal": 1000,
        "reward_coins": 2500,
        "reward_gems": 10,
    },
    "trader_200": {
        "name": "Торговец",
        "desc": "Продай 200 единиц урожая",
        "icon": "⚖️",
        "stat": "sold",
        "goal": 200,
        "reward_coins": 600,
        "reward_gems": 3,
    },
    "rich_10000": {
        "name": "Первые тысячи",
        "desc": "Заработай 10 000 монет",
        "icon": "💰",
        "stat": "coins_earned",
        "goal": 10000,
        "reward_coins": 1000,
        "reward_gems": 5,
    },
    "level_5": {
        "name": "Опытный фермер",
        "desc": "Достигни 5 уровня",
        "icon": "⭐",
        "stat": "level",
        "goal": 5,
        "reward_coins": 300,
        "reward_gems": 2,
    },
    "level_10": {
        "name": "Легенда деревни",
        "desc": "Достигни 10 уровня",
        "icon": "🏆",
        "stat": "level",
        "goal": 10,
        "reward_coins": 1500,
        "reward_gems": 8,
    },
    "full_farm": {
        "name": "Вся земля моя",
        "desc": "Открой все 12 грядок",
        "icon": "🗺️",
        "stat": "plots_unlocked",
        "goal": TOTAL_PLOTS,
        "reward_coins": 2000,
        "reward_gems": 6,
    },
    "decorator": {
        "name": "Уют",
        "desc": "Купи 4 предмета декора",
        "icon": "🏡",
        "stat": "decor_owned",
        "goal": 4,
        "reward_coins": 500,
        "reward_gems": 2,
    },
}


# Пополнение энергии за кристаллы (кнопка «+» в шапке).
ENERGY_REFILL_GEMS = 15
