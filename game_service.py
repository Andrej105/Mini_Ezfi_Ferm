# -*- coding: utf-8 -*-
"""Игровые сценарии: покупка, посадка, полив, ускорение, сбор, продажа.

Каждое действие выполняется в одной транзакции и возвращает
(результат, полное состояние) — фронтенд просто перерисовывает экран.
"""

import datetime
import random
import time

import calculator
import config
import db
import repository


UTC = datetime.timezone.utc


class GameError(Exception):
    """Ошибка правил игры: сообщение уходит игроку как есть."""


def _dt(epoch):
    return datetime.datetime.fromtimestamp(epoch, UTC)


def _today():
    return datetime.datetime.now(UTC).date()


# ----------------------------------------------------------------- вход

async def ensure_player(tg_user=None, guest_key=None, profile=None):
    """Находит игрока или создаёт нового. Возвращает id."""
    async with db.acquire() as connection:
        async with connection.transaction():
            row = None

            if tg_user is not None:
                row = await repository.find_player_by_tg(connection, tg_user)

                if row is None:
                    row = await repository.create_player(
                        connection, tg_id=tg_user, profile=profile
                    )
                elif profile:
                    await repository.update_profile(
                        connection, row["id"], profile
                    )

            elif guest_key is not None:
                row = await repository.find_player_by_guest(connection, guest_key)

                if row is None:
                    row = await repository.create_player(
                        connection, guest_key=guest_key, profile=profile
                    )

            if row is None:
                raise GameError("Не удалось определить игрока")

            return row["id"]


# ------------------------------------------------------- ресурсы игрока

async def _load_resources(connection, player_id, lock=False):
    if lock:
        row = await repository.lock_player(connection, player_id)
    else:
        row = await repository.get_player(connection, player_id)

    if row is None:
        raise GameError("Игрок не найден")

    upgrades = await _upgrades(connection, player_id)

    cap = calculator.energy_cap(row["level"], upgrades)

    energy, energy_at = calculator.regen_energy(
        row["energy"],
        row["energy_at"].timestamp(),
        cap,
    )

    return {
        "row": row,
        "coins": int(row["coins"]),
        "gems": int(row["gems"]),
        "energy": energy,
        "energy_at": energy_at,
        "energy_max": cap,
        "level": int(row["level"]),
        "xp": int(row["xp"]),
        "upgrades": upgrades,
        "events": [],
    }


async def _save_resources(connection, player_id, res):
    await repository.save_resources(
        connection,
        player_id,
        res["coins"],
        res["gems"],
        res["energy"],
        res["energy_at"],
        res["level"],
        res["xp"],
    )


async def _upgrades(connection, player_id):
    rows = await repository.get_inventory(connection, player_id)

    return {
        row["code"]: row["quantity"]
        for row in rows
        if row["kind"] == "upgrade"
    }


def _spend_energy(res, amount):
    if amount <= 0:
        return

    if res["energy"] < amount:
        raise GameError("Не хватает энергии — она восстанавливается сама")

    if res["energy"] >= res["energy_max"]:
        # Пока энергия была полной, отсчёт не шёл — запускаем его сейчас.
        res["energy_at"] = time.time()

    res["energy"] -= amount


def _spend_coins(res, amount):
    if res["coins"] < amount:
        raise GameError("Не хватает монет")

    res["coins"] -= amount


def _spend_gems(res, amount):
    if res["gems"] < amount:
        raise GameError("Не хватает кристаллов")

    res["gems"] -= amount


def _give_xp(res, amount):
    if amount <= 0:
        return

    level, xp, ups = calculator.apply_xp(res["level"], res["xp"], amount)

    res["level"] = level
    res["xp"] = xp
    res["events"].append({"type": "xp", "amount": amount})

    for step in range(ups):
        res["coins"] += config.LEVEL_UP_REWARD_COINS
        res["gems"] += config.LEVEL_UP_REWARD_GEMS

        res["events"].append({
            "type": "level_up",
            "level": level - ups + step + 1,
            "coins": config.LEVEL_UP_REWARD_COINS,
            "gems": config.LEVEL_UP_REWARD_GEMS,
        })

    if ups:
        res["energy_max"] = calculator.energy_cap(level, res["upgrades"])


# ---------------------------------------------------------------- задания

def _quest_amount(template, level):
    return int(template["amount"] + (level - 1) * 2)


def _quest_reward(value, level):
    return int(round(value * (1 + (level - 1) * 0.15)))


async def _ensure_quests(connection, player_id, level):
    day = _today()

    existing = await repository.get_quests(connection, player_id, day)

    if existing:
        return existing

    rnd = random.Random(f"{player_id}-{day.isoformat()}")

    available = [
        code for code, crop in config.CROPS.items()
        if crop["min_level"] <= level
    ] or ["wheat"]

    crop_code = rnd.choice(available)

    for template in config.QUEST_TEMPLATES:
        amount = _quest_amount(template, level)
        goal_code = crop_code if template["goal_kind"] == "harvest" else None

        title = template["title"].format(
            amount=amount,
            crop_name=config.CROPS[crop_code]["name_gen"],
        )

        await repository.create_quest(
            connection,
            player_id,
            {
                "code": template["code"],
                "title": title,
                "goal_kind": template["goal_kind"],
                "goal_code": goal_code,
                "goal_amount": amount,
                "reward_coins": _quest_reward(template["reward_coins"], level),
                "reward_gems": template["reward_gems"],
                "reward_xp": _quest_reward(template["reward_xp"], level),
            },
            day,
        )

    return await repository.get_quests(connection, player_id, day)


async def _progress(connection, player_id, goal_kind, code, amount):
    await repository.progress_quests(
        connection, player_id, _today(), goal_kind, code, amount
    )


# ------------------------------------------------------------- состояние

def _serialize_plot(row, now):
    slot = row["slot"]
    state = row["state"]

    plot = {
        "slot": slot,
        "state": state,
        "crop": row["crop_code"],
        "watered": row["watered"],
        "planted_at": None,
        "ready_at": None,
        "total": 0,
        "remaining": 0,
        "progress": 0.0,
        "speedup_gems": 0,
        "unlock_price": None,
        "unlock_level": None,
    }

    if state == "locked":
        plot["unlock_price"] = calculator.plot_unlock_price(slot)
        plot["unlock_level"] = calculator.plot_unlock_level(slot)

    if state == "growing" and row["ready_at"] is not None:
        planted_at = row["planted_at"].timestamp()
        ready_at = row["ready_at"].timestamp()

        plot["planted_at"] = planted_at
        plot["ready_at"] = ready_at
        plot["total"] = int(ready_at - planted_at)
        plot["remaining"] = calculator.remaining_seconds(ready_at, now)
        plot["progress"] = calculator.growth_progress(planted_at, ready_at, now)
        plot["speedup_gems"] = calculator.speedup_cost(ready_at, now)
        plot["ready"] = calculator.is_ready(ready_at, now)

    return plot


def _achievement_value(code, stats, level):
    spec = config.ACHIEVEMENTS[code]
    stat = spec["stat"]

    if stat == "level":
        return level

    return int(stats[stat] or 0)


async def build_state(connection, player_id):
    now = time.time()

    res = await _load_resources(connection, player_id)
    row = res["row"]

    plots = await repository.get_plots(connection, player_id)
    inventory = await repository.get_inventory(connection, player_id)
    stats = await repository.get_stats(connection, player_id)
    quests = await _ensure_quests(connection, player_id, res["level"])
    claimed = await repository.get_claimed_achievements(connection, player_id)

    seeds = {}
    storage = {}
    upgrades = {}
    decor = {}

    buckets = {
        "seed": seeds,
        "crop": storage,
        "upgrade": upgrades,
        "decor": decor,
    }

    for item in inventory:
        bucket = buckets.get(item["kind"])

        if bucket is not None and item["quantity"] > 0:
            bucket[item["code"]] = item["quantity"]

    achievements = []

    for code, spec in config.ACHIEVEMENTS.items():
        value = _achievement_value(code, stats, res["level"])
        done = value >= spec["goal"]

        achievements.append({
            "code": code,
            "name": spec["name"],
            "desc": spec["desc"],
            "icon": spec["icon"],
            "progress": min(value, spec["goal"]),
            "goal": spec["goal"],
            "done": done,
            "claimed": code in claimed,
            "reward_coins": spec["reward_coins"],
            "reward_gems": spec["reward_gems"],
        })

    return {
        "server_time": now,
        "player": {
            "id": player_id,
            "name": row["first_name"],
            "username": row["username"],
            "photo": row["photo_url"],
            "level": res["level"],
            "xp": res["xp"],
            "xp_next": calculator.xp_to_next(res["level"]),
            "coins": res["coins"],
            "gems": res["gems"],
            "energy": res["energy"],
            "energy_max": res["energy_max"],
            "next_energy_in": calculator.seconds_to_next_energy(
                res["energy"], res["energy_at"], res["energy_max"], now
            ),
            "energy_regen_seconds": config.ENERGY_REGEN_SECONDS,
            "is_guest": row["tg_id"] is None,
        },
        "plots": [
            _serialize_plot(plot, now) for plot in plots
        ],
        "seeds": seeds,
        "storage": storage,
        "upgrades": upgrades,
        "decor": decor,
        "sell_multiplier": calculator.sell_multiplier(upgrades),
        "stats": {
            "planted": stats["planted"],
            "harvested": stats["harvested"],
            "sold": stats["sold"],
            "coins_earned": int(stats["coins_earned"]),
            "coins_spent": int(stats["coins_spent"]),
            "gems_spent": stats["gems_spent"],
            "watered": stats["watered"],
            "plots_unlocked": stats["plots_unlocked"],
            "decor_owned": stats["decor_owned"],
            "since": row["created_at"].timestamp(),
        },
        "quests": [
            {
                "id": quest["id"],
                "title": quest["title"],
                "goal_kind": quest["goal_kind"],
                "goal_code": quest["goal_code"],
                "goal_amount": quest["goal_amount"],
                "progress": quest["progress"],
                "done": quest["progress"] >= quest["goal_amount"],
                "status": quest["status"],
                "reward_coins": quest["reward_coins"],
                "reward_gems": quest["reward_gems"],
                "reward_xp": quest["reward_xp"],
            }
            for quest in quests
        ],
        "achievements": achievements,
    }


async def get_state(player_id):
    async with db.acquire() as connection:
        async with connection.transaction():
            state = await build_state(connection, player_id)

            # Регенерация энергии должна сохраняться между заходами.
            res = await _load_resources(connection, player_id, lock=True)
            await _save_resources(connection, player_id, res)

            return state


# ------------------------------------------------------------- действия

async def _run(player_id, handler):
    """Общая обёртка: транзакция, блокировка игрока, сбор состояния."""
    async with db.acquire() as connection:
        async with connection.transaction():
            res = await _load_resources(connection, player_id, lock=True)

            message = await handler(connection, res)

            await _save_resources(connection, player_id, res)

            state = await build_state(connection, player_id)

            return {
                "ok": True,
                "message": message,
                "events": res["events"],
                "state": state,
            }


async def buy_seed(player_id, code, quantity):
    crop = config.CROPS.get(code)

    if not crop:
        raise GameError("Такой культуры нет")

    quantity = int(quantity)

    if quantity <= 0 or quantity > 999:
        raise GameError("Неверное количество")

    async def handler(connection, res):
        if not calculator.crop_available(code, res["level"]):
            raise GameError(f"Откроется на {crop['min_level']} уровне")

        total = calculator.calculate_cost(crop["seed_price"], quantity)

        _spend_coins(res, total)

        await repository.add_item(connection, player_id, "seed", code, quantity)
        await repository.bump_stats(connection, player_id, coins_spent=total)

        res["events"].append({"type": "coins", "amount": -total})

        return f"Куплено: {crop['name']} ×{quantity}"

    return await _run(player_id, handler)


async def plant(player_id, slot, code):
    crop = config.CROPS.get(code)

    if not crop:
        raise GameError("Такой культуры нет")

    async def handler(connection, res):
        plot = await repository.get_plot(connection, player_id, slot, True)

        if plot is None:
            raise GameError("Грядки не существует")

        if plot["state"] == "locked":
            raise GameError("Грядка ещё закрыта")

        if plot["state"] == "growing":
            raise GameError("Грядка занята")

        if not calculator.crop_available(code, res["level"]):
            raise GameError(f"Откроется на {crop['min_level']} уровне")

        _spend_energy(res, config.COST_PLANT)

        taken = await repository.take_item(
            connection, player_id, "seed", code, 1
        )

        if not taken:
            raise GameError("Нет семян — загляни в магазин")

        now = time.time()
        grow = calculator.grow_seconds(code, res["upgrades"])

        await repository.set_plot_growing(
            connection, player_id, slot, code, _dt(now), _dt(now + grow)
        )

        await repository.bump_stats(connection, player_id, planted=1)
        await _progress(connection, player_id, "plant", code, 1)

        return f"{crop['name']} посажена"

    return await _run(player_id, handler)


async def plant_all(player_id, code):
    crop = config.CROPS.get(code)

    if not crop:
        raise GameError("Такой культуры нет")

    async def handler(connection, res):
        if not calculator.crop_available(code, res["level"]):
            raise GameError(f"Откроется на {crop['min_level']} уровне")

        plots = await repository.get_plots(connection, player_id)
        free = [plot["slot"] for plot in plots if plot["state"] == "empty"]

        if not free:
            raise GameError("Свободных грядок нет")

        planted = 0
        now = time.time()
        grow = calculator.grow_seconds(code, res["upgrades"])

        for slot in free:
            if res["energy"] < config.COST_PLANT:
                break

            taken = await repository.take_item(
                connection, player_id, "seed", code, 1
            )

            if not taken:
                break

            _spend_energy(res, config.COST_PLANT)

            await repository.set_plot_growing(
                connection, player_id, slot, code, _dt(now), _dt(now + grow)
            )

            planted += 1

        if planted == 0:
            raise GameError("Нет семян или энергии")

        await repository.bump_stats(connection, player_id, planted=planted)
        await _progress(connection, player_id, "plant", code, planted)

        return f"Засеяно грядок: {planted}"

    return await _run(player_id, handler)


async def water(player_id, slot):
    async def handler(connection, res):
        plot = await repository.get_plot(connection, player_id, slot, True)

        if plot is None or plot["state"] != "growing":
            raise GameError("Поливать нечего")

        if plot["watered"]:
            raise GameError("Эта грядка уже полита")

        ready_at = plot["ready_at"].timestamp()

        if calculator.is_ready(ready_at):
            raise GameError("Урожай уже готов")

        _spend_energy(res, config.COST_WATER)

        new_ready = calculator.watered_ready_at(
            plot["planted_at"].timestamp(),
            ready_at,
            res["upgrades"],
        )

        await repository.set_plot_ready_at(
            connection, player_id, slot, _dt(new_ready), True
        )

        await repository.bump_stats(connection, player_id, watered=1)

        saved = int(ready_at - new_ready)

        return f"Полито: −{saved // 60} мин к росту"

    return await _run(player_id, handler)


async def speedup(player_id, slot):
    async def handler(connection, res):
        plot = await repository.get_plot(connection, player_id, slot, True)

        if plot is None or plot["state"] != "growing":
            raise GameError("Ускорять нечего")

        ready_at = plot["ready_at"].timestamp()
        cost = calculator.speedup_cost(ready_at)

        if cost == 0:
            raise GameError("Урожай уже готов")

        _spend_gems(res, cost)

        now = time.time()

        await repository.set_plot_ready_at(
            connection, player_id, slot, _dt(now), plot["watered"]
        )

        await repository.bump_stats(connection, player_id, gems_spent=cost)

        res["events"].append({"type": "gems", "amount": -cost})

        return f"Ускорено за 💎{cost}"

    return await _run(player_id, handler)


async def _harvest_plot(connection, player_id, res, plot):
    """Собирает одну готовую грядку. Возвращает (код культуры, количество)."""
    code = plot["crop_code"]
    crop = config.CROPS.get(code)

    if crop is None:
        await repository.clear_plot(connection, player_id, plot["slot"])
        return None, 0

    amount = crop["yield"]

    await repository.add_item(connection, player_id, "crop", code, amount)
    await repository.clear_plot(connection, player_id, plot["slot"])

    _give_xp(res, crop["xp"])

    return code, amount


async def harvest(player_id, slot):
    async def handler(connection, res):
        plot = await repository.get_plot(connection, player_id, slot, True)

        if plot is None or plot["state"] != "growing":
            raise GameError("Тут нечего собирать")

        if not calculator.is_ready(plot["ready_at"].timestamp()):
            raise GameError("Урожай ещё не созрел")

        _spend_energy(res, config.COST_HARVEST)

        code, amount = await _harvest_plot(connection, player_id, res, plot)

        if amount == 0:
            raise GameError("Тут нечего собирать")

        await repository.bump_stats(connection, player_id, harvested=amount)
        await _progress(connection, player_id, "harvest", code, amount)

        res["events"].append({"type": "harvest", "code": code, "amount": amount})

        crop = config.CROPS[code]

        return f"Собрано: {crop['name']} ×{amount}"

    return await _run(player_id, handler)


async def harvest_all(player_id):
    async def handler(connection, res):
        plots = await repository.get_plots(connection, player_id)

        now = time.time()
        collected = {}

        for plot in plots:
            if plot["state"] != "growing" or plot["ready_at"] is None:
                continue

            if not calculator.is_ready(plot["ready_at"].timestamp(), now):
                continue

            code, amount = await _harvest_plot(connection, player_id, res, plot)

            if amount:
                collected[code] = collected.get(code, 0) + amount

        if not collected:
            raise GameError("Готового урожая пока нет")

        total = sum(collected.values())

        await repository.bump_stats(connection, player_id, harvested=total)

        for code, amount in collected.items():
            await _progress(connection, player_id, "harvest", code, amount)

            res["events"].append({
                "type": "harvest",
                "code": code,
                "amount": amount,
            })

        return f"Собрано всего: {total}"

    return await _run(player_id, handler)


async def sell(player_id, code, quantity):
    crop = config.CROPS.get(code)

    if not crop:
        raise GameError("Такой культуры нет")

    quantity = int(quantity)

    if quantity <= 0 or quantity > 9999:
        raise GameError("Неверное количество")

    async def handler(connection, res):
        taken = await repository.take_item(
            connection, player_id, "crop", code, quantity
        )

        if not taken:
            raise GameError("На складе столько нет")

        price = calculator.sell_price(code, res["upgrades"])
        earned = calculator.calculate_cost(price, quantity)

        res["coins"] += earned

        await repository.bump_stats(
            connection, player_id, sold=quantity, coins_earned=earned
        )

        await _progress(connection, player_id, "sell", code, quantity)

        res["events"].append({"type": "coins", "amount": earned})

        return f"Продано: {crop['name']} ×{quantity} за {earned} монет"

    return await _run(player_id, handler)


async def sell_all(player_id):
    async def handler(connection, res):
        rows = await repository.get_inventory(connection, player_id)

        earned = 0
        sold = 0

        for row in rows:
            if row["kind"] != "crop" or row["quantity"] <= 0:
                continue

            code = row["code"]
            quantity = row["quantity"]

            if code not in config.CROPS:
                continue

            taken = await repository.take_item(
                connection, player_id, "crop", code, quantity
            )

            if not taken:
                continue

            price = calculator.sell_price(code, res["upgrades"])

            earned += calculator.calculate_cost(price, quantity)
            sold += quantity

            await _progress(connection, player_id, "sell", code, quantity)

        if sold == 0:
            raise GameError("Склад пуст")

        res["coins"] += earned

        await repository.bump_stats(
            connection, player_id, sold=sold, coins_earned=earned
        )

        res["events"].append({"type": "coins", "amount": earned})

        return f"Продано {sold} шт. за {earned} монет"

    return await _run(player_id, handler)


async def unlock_plot(player_id, slot):
    rule = config.PLOT_UNLOCK.get(int(slot))

    if not rule:
        raise GameError("Эту грядку нельзя открыть")

    async def handler(connection, res):
        plot = await repository.get_plot(connection, player_id, slot, True)

        if plot is None:
            raise GameError("Грядки не существует")

        if plot["state"] != "locked":
            raise GameError("Грядка уже открыта")

        if res["level"] < rule["min_level"]:
            raise GameError(f"Нужен {rule['min_level']} уровень")

        _spend_coins(res, rule["price"])

        await repository.unlock_plot(connection, player_id, slot)

        await repository.bump_stats(
            connection,
            player_id,
            plots_unlocked=1,
            coins_spent=rule["price"],
        )

        res["events"].append({"type": "coins", "amount": -rule["price"]})

        return "Новая грядка распахана!"

    return await _run(player_id, handler)


async def buy_upgrade(player_id, code):
    spec = config.UPGRADES.get(code)

    if not spec:
        raise GameError("Такого улучшения нет")

    async def handler(connection, res):
        owned = await repository.get_quantity(
            connection, player_id, "upgrade", code
        )

        if owned >= spec["max_level"]:
            raise GameError("Уже максимальный уровень")

        if res["level"] < spec["min_level"]:
            raise GameError(f"Нужен {spec['min_level']} уровень")

        price = spec["price"] * (owned + 1)

        _spend_coins(res, price)

        await repository.add_item(connection, player_id, "upgrade", code, 1)
        await repository.bump_stats(connection, player_id, coins_spent=price)

        res["upgrades"][code] = owned + 1
        res["energy_max"] = calculator.energy_cap(res["level"], res["upgrades"])

        res["events"].append({"type": "coins", "amount": -price})

        return f"Улучшение куплено: {spec['name']}"

    return await _run(player_id, handler)


async def buy_decor(player_id, code):
    spec = config.DECOR.get(code)

    if not spec:
        raise GameError("Такого декора нет")

    async def handler(connection, res):
        owned = await repository.get_quantity(
            connection, player_id, "decor", code
        )

        if owned > 0:
            raise GameError("Уже стоит на ферме")

        if res["level"] < spec["min_level"]:
            raise GameError(f"Нужен {spec['min_level']} уровень")

        _spend_coins(res, spec["price"])

        await repository.add_item(connection, player_id, "decor", code, 1)

        await repository.bump_stats(
            connection,
            player_id,
            coins_spent=spec["price"],
            decor_owned=1,
        )

        res["events"].append({"type": "coins", "amount": -spec["price"]})

        return f"{spec['name']} теперь на ферме"

    return await _run(player_id, handler)


async def claim_quest(player_id, quest_id):
    async def handler(connection, res):
        reward = await repository.claim_quest(connection, player_id, quest_id)

        if reward is None:
            raise GameError("Задание ещё не выполнено")

        res["coins"] += reward["reward_coins"]
        res["gems"] += reward["reward_gems"]

        await repository.bump_stats(
            connection, player_id, coins_earned=reward["reward_coins"]
        )

        _give_xp(res, reward["reward_xp"])

        res["events"].append({
            "type": "reward",
            "coins": reward["reward_coins"],
            "gems": reward["reward_gems"],
            "xp": reward["reward_xp"],
        })

        return f"Награда получена: {reward['title']}"

    return await _run(player_id, handler)


async def claim_achievement(player_id, code):
    spec = config.ACHIEVEMENTS.get(code)

    if not spec:
        raise GameError("Такого достижения нет")

    async def handler(connection, res):
        stats = await repository.get_stats(connection, player_id)
        value = _achievement_value(code, stats, res["level"])

        if value < spec["goal"]:
            raise GameError("Достижение ещё не выполнено")

        first_time = await repository.claim_achievement(
            connection, player_id, code
        )

        if not first_time:
            raise GameError("Награда уже получена")

        res["coins"] += spec["reward_coins"]
        res["gems"] += spec["reward_gems"]

        await repository.bump_stats(
            connection, player_id, coins_earned=spec["reward_coins"]
        )

        res["events"].append({
            "type": "reward",
            "coins": spec["reward_coins"],
            "gems": spec["reward_gems"],
            "xp": 0,
        })

        return f"Достижение: {spec['name']}"

    return await _run(player_id, handler)


async def rename(player_id, name):
    name = (name or "").strip()

    if not 2 <= len(name) <= 24:
        raise GameError("Имя от 2 до 24 символов")

    async def handler(connection, res):
        await repository.rename_player(connection, player_id, name)

        return "Имя обновлено"

    return await _run(player_id, handler)


async def refill_energy(player_id):
    async def handler(connection, res):
        if res["energy"] >= res["energy_max"]:
            raise GameError("Энергия и так полная")

        _spend_gems(res, config.ENERGY_REFILL_GEMS)

        res["energy"] = res["energy_max"]
        res["energy_at"] = time.time()

        await repository.bump_stats(
            connection, player_id, gems_spent=config.ENERGY_REFILL_GEMS
        )

        res["events"].append({
            "type": "gems",
            "amount": -config.ENERGY_REFILL_GEMS,
        })

        return "Энергия восстановлена"

    return await _run(player_id, handler)


async def leaderboard(limit=20):
    async with db.acquire() as connection:
        rows = await repository.leaderboard(connection, limit)

        return [
            {
                "name": row["first_name"],
                "level": row["level"],
                "xp": row["xp"],
                "coins": int(row["coins"]),
                "harvested": row["harvested"] or 0,
            }
            for row in rows
        ]
