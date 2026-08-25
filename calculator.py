# -*- coding: utf-8 -*-
"""Чистая игровая математика Mini Farm.

Функции ничего не знают про базу и про сеть: получают числа — возвращают числа.
Их использует и веб-API (game_service.py), и офлайн-версия в game.py.
"""

import math
import time

import config


# ------------------------------------------------------------------ деньги

def can_buy(balance, price):
    return balance >= price


def calculate_cost(price, quantity):
    return price * quantity


def buy_seed(balance, total_cost):
    if can_buy(balance, total_cost):
        return balance - total_cost

    return balance


def add_to_inventory(inventory, code, quantity):
    inventory[code] = inventory.get(code, 0) + quantity
    return inventory


def take_from_inventory(inventory, code, quantity):
    if inventory.get(code, 0) < quantity:
        return False

    inventory[code] -= quantity

    if inventory[code] == 0:
        del inventory[code]

    return True


# ------------------------------------------------------------------- опыт

def xp_to_next(level):
    """Сколько опыта нужно, чтобы уйти с текущего уровня на следующий."""
    return config.XP_BASE + (level - 1) * config.XP_STEP


def apply_xp(level, xp, gained):
    """Возвращает (уровень, опыт, сколько уровней подняли)."""
    level_ups = 0
    xp += gained

    while xp >= xp_to_next(level):
        xp -= xp_to_next(level)
        level += 1
        level_ups += 1

    return level, xp, level_ups


# ---------------------------------------------------------------- энергия

def energy_cap(level, upgrades=None):
    upgrades = upgrades or {}

    bonus = upgrades.get("energy_drink", 0) * config.ENERGY_PER_UPGRADE

    return config.ENERGY_BASE_CAP + level * config.ENERGY_PER_LEVEL + bonus


def regen_energy(energy, energy_at, cap, now=None):
    """Лениво начисляет энергию за прошедшее время.

    Возвращает (энергия, новая отметка времени).
    """
    now = now or time.time()

    if energy >= cap:
        return min(energy, cap), now

    passed = max(0.0, now - energy_at)
    gained = int(passed // config.ENERGY_REGEN_SECONDS)

    if gained <= 0:
        return energy, energy_at

    energy = min(cap, energy + gained)

    if energy >= cap:
        return energy, now

    return energy, energy_at + gained * config.ENERGY_REGEN_SECONDS


def seconds_to_next_energy(energy, energy_at, cap, now=None):
    now = now or time.time()

    if energy >= cap:
        return 0

    passed = (now - energy_at) % config.ENERGY_REGEN_SECONDS

    return int(config.ENERGY_REGEN_SECONDS - passed)


# ------------------------------------------------------------ рост культур

def grow_seconds(crop_code, upgrades=None):
    """Время роста с учётом удобрений."""
    upgrades = upgrades or {}

    crop = config.CROPS[crop_code]
    base = crop["grow_seconds"]

    speedup = upgrades.get("fertilizer", 0) * config.FERTILIZER_BONUS
    speedup = min(speedup, 0.5)

    return int(base * (1 - speedup))


def water_bonus(upgrades=None):
    upgrades = upgrades or {}

    if upgrades.get("watering_can", 0) > 0:
        return config.WATER_BONUS_UPGRADED

    return config.WATER_BONUS


def sell_multiplier(upgrades=None):
    upgrades = upgrades or {}

    bonus = upgrades.get("market_stall", 0) * config.MARKET_BONUS

    return 1 + bonus


def sell_price(crop_code, upgrades=None):
    base = config.CROPS[crop_code]["sell_price"]

    return int(round(base * sell_multiplier(upgrades)))


def remaining_seconds(ready_at, now=None):
    now = now or time.time()

    return max(0, int(math.ceil(ready_at - now)))


def is_ready(ready_at, now=None):
    return remaining_seconds(ready_at, now) <= 0


def growth_progress(planted_at, ready_at, now=None):
    """0.0 … 1.0 — насколько культура выросла."""
    now = now or time.time()

    total = max(1.0, ready_at - planted_at)
    done = (now - planted_at) / total

    return max(0.0, min(1.0, done))


def speedup_cost(ready_at, now=None):
    """Сколько кристаллов стоит мгновенно дорастить грядку."""
    left = remaining_seconds(ready_at, now)

    if left <= 0:
        return 0

    gems = math.ceil(left / config.SECONDS_PER_GEM)

    return int(max(1, min(config.MAX_SPEEDUP_GEMS, gems)))


def watered_ready_at(planted_at, ready_at, upgrades=None, now=None):
    """Новое время готовности после полива."""
    now = now or time.time()

    total = max(1.0, ready_at - planted_at)
    cut = total * water_bonus(upgrades)

    return max(now, ready_at - cut)


# ------------------------------------------------------------------ грядки

def plot_unlock_price(slot):
    rule = config.PLOT_UNLOCK.get(slot)

    if not rule:
        return None

    return rule["price"]


def plot_unlock_level(slot):
    rule = config.PLOT_UNLOCK.get(slot)

    if not rule:
        return None

    return rule["min_level"]


def crop_available(crop_code, level):
    crop = config.CROPS.get(crop_code)

    if not crop:
        return False

    return level >= crop["min_level"]
