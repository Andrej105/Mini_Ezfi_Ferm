# -*- coding: utf-8 -*-
"""Запросы к базе. Каждая функция принимает соединение asyncpg."""

import datetime

import config


# ------------------------------------------------------------------ игрок

PLAYER_FIELDS = """
    id, tg_id, guest_key, username, first_name, photo_url,
    coins, gems, energy, energy_at, level, xp, created_at, last_seen_at
"""


async def find_player_by_tg(connection, tg_id):
    return await connection.fetchrow(
        f"SELECT {PLAYER_FIELDS} FROM players WHERE tg_id = $1",
        tg_id,
    )


async def find_player_by_guest(connection, guest_key):
    return await connection.fetchrow(
        f"SELECT {PLAYER_FIELDS} FROM players WHERE guest_key = $1",
        guest_key,
    )


async def get_player(connection, player_id):
    return await connection.fetchrow(
        f"SELECT {PLAYER_FIELDS} FROM players WHERE id = $1",
        player_id,
    )


async def lock_player(connection, player_id):
    """Берёт строку игрока под блокировку — защита от гонок при быстрых кликах."""
    return await connection.fetchrow(
        f"SELECT {PLAYER_FIELDS} FROM players WHERE id = $1 FOR UPDATE",
        player_id,
    )


async def create_player(connection, tg_id=None, guest_key=None, profile=None):
    profile = profile or {}

    row = await connection.fetchrow(
        f"""
        INSERT INTO players (
            tg_id, guest_key, username, first_name, photo_url,
            coins, gems, energy, level, xp
        )
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, 1, 0)
        RETURNING {PLAYER_FIELDS}
        """,
        tg_id,
        guest_key,
        profile.get("username"),
        profile.get("first_name") or "Фермер",
        profile.get("photo_url"),
        config.START_COINS,
        config.START_GEMS,
        config.ENERGY_BASE_CAP + config.ENERGY_PER_LEVEL,
    )

    player_id = row["id"]

    await connection.execute(
        "INSERT INTO player_stats (player_id, plots_unlocked) VALUES ($1, $2)",
        player_id,
        config.STARTING_PLOTS,
    )

    values = []

    for slot in range(config.TOTAL_PLOTS):
        state = "empty" if slot < config.STARTING_PLOTS else "locked"
        values.append((player_id, slot, state))

    await connection.executemany(
        "INSERT INTO plots (player_id, slot, state) VALUES ($1, $2, $3)",
        values,
    )

    for code, quantity in config.START_SEEDS.items():
        await add_item(connection, player_id, "seed", code, quantity)

    return row


async def update_profile(connection, player_id, profile):
    await connection.execute(
        """
        UPDATE players
           SET username     = COALESCE($2, username),
               first_name   = COALESCE($3, first_name),
               photo_url    = COALESCE($4, photo_url),
               last_seen_at = now()
         WHERE id = $1
        """,
        player_id,
        profile.get("username"),
        profile.get("first_name"),
        profile.get("photo_url"),
    )


async def save_resources(connection, player_id, coins, gems, energy, energy_at,
                         level, xp):
    await connection.execute(
        """
        UPDATE players
           SET coins     = $2,
               gems      = $3,
               energy    = $4,
               energy_at = $5,
               level     = $6,
               xp        = $7,
               last_seen_at = now()
         WHERE id = $1
        """,
        player_id,
        int(coins),
        int(gems),
        int(energy),
        datetime.datetime.fromtimestamp(energy_at, datetime.timezone.utc),
        int(level),
        int(xp),
    )


async def rename_player(connection, player_id, first_name):
    await connection.execute(
        "UPDATE players SET first_name = $2 WHERE id = $1",
        player_id,
        first_name,
    )


# ----------------------------------------------------------------- грядки

async def get_plots(connection, player_id):
    return await connection.fetch(
        """
        SELECT slot, state, crop_code, planted_at, ready_at, watered
          FROM plots
         WHERE player_id = $1
         ORDER BY slot
        """,
        player_id,
    )


async def get_plot(connection, player_id, slot, for_update=False):
    suffix = " FOR UPDATE" if for_update else ""

    return await connection.fetchrow(
        """
        SELECT slot, state, crop_code, planted_at, ready_at, watered
          FROM plots
         WHERE player_id = $1 AND slot = $2
        """ + suffix,
        player_id,
        slot,
    )


async def set_plot_growing(connection, player_id, slot, crop_code,
                           planted_at, ready_at):
    await connection.execute(
        """
        UPDATE plots
           SET state      = 'growing',
               crop_code  = $3,
               planted_at = $4,
               ready_at   = $5,
               watered    = FALSE
         WHERE player_id = $1 AND slot = $2
        """,
        player_id,
        slot,
        crop_code,
        planted_at,
        ready_at,
    )


async def set_plot_ready_at(connection, player_id, slot, ready_at, watered):
    await connection.execute(
        """
        UPDATE plots
           SET ready_at = $3,
               watered  = $4
         WHERE player_id = $1 AND slot = $2
        """,
        player_id,
        slot,
        ready_at,
        watered,
    )


async def clear_plot(connection, player_id, slot):
    await connection.execute(
        """
        UPDATE plots
           SET state      = 'empty',
               crop_code  = NULL,
               planted_at = NULL,
               ready_at   = NULL,
               watered    = FALSE
         WHERE player_id = $1 AND slot = $2
        """,
        player_id,
        slot,
    )


async def unlock_plot(connection, player_id, slot):
    await connection.execute(
        """
        UPDATE plots
           SET state = 'empty'
         WHERE player_id = $1 AND slot = $2 AND state = 'locked'
        """,
        player_id,
        slot,
    )


# --------------------------------------------------------------- инвентарь

async def get_inventory(connection, player_id):
    return await connection.fetch(
        "SELECT kind, code, quantity FROM inventory WHERE player_id = $1",
        player_id,
    )


async def get_quantity(connection, player_id, kind, code):
    value = await connection.fetchval(
        """
        SELECT quantity FROM inventory
         WHERE player_id = $1 AND kind = $2 AND code = $3
        """,
        player_id,
        kind,
        code,
    )

    return value or 0


async def add_item(connection, player_id, kind, code, quantity):
    await connection.execute(
        """
        INSERT INTO inventory (player_id, kind, code, quantity)
        VALUES ($1, $2, $3, $4)
        ON CONFLICT (player_id, kind, code)
        DO UPDATE SET quantity = inventory.quantity + EXCLUDED.quantity
        """,
        player_id,
        kind,
        code,
        quantity,
    )


async def take_item(connection, player_id, kind, code, quantity):
    """Списывает предмет. Возвращает False, если не хватило."""
    row = await connection.fetchrow(
        """
        UPDATE inventory
           SET quantity = quantity - $4
         WHERE player_id = $1 AND kind = $2 AND code = $3
           AND quantity >= $4
        RETURNING quantity
        """,
        player_id,
        kind,
        code,
        quantity,
    )

    if row is None:
        return False

    if row["quantity"] == 0:
        await connection.execute(
            """
            DELETE FROM inventory
             WHERE player_id = $1 AND kind = $2 AND code = $3 AND quantity = 0
            """,
            player_id,
            kind,
            code,
        )

    return True


# ------------------------------------------------------------- статистика

async def get_stats(connection, player_id):
    row = await connection.fetchrow(
        "SELECT * FROM player_stats WHERE player_id = $1",
        player_id,
    )

    if row is None:
        await connection.execute(
            "INSERT INTO player_stats (player_id) VALUES ($1)",
            player_id,
        )

        row = await connection.fetchrow(
            "SELECT * FROM player_stats WHERE player_id = $1",
            player_id,
        )

    return row


STAT_COLUMNS = (
    "planted", "harvested", "sold", "coins_earned", "coins_spent",
    "gems_spent", "watered", "plots_unlocked", "decor_owned",
)


async def bump_stats(connection, player_id, **changes):
    parts = []
    values = [player_id]

    for column, amount in changes.items():
        if column not in STAT_COLUMNS or not amount:
            continue

        values.append(amount)
        parts.append(f"{column} = player_stats.{column} + ${len(values)}")

    if not parts:
        return

    await connection.execute(
        "UPDATE player_stats SET " + ", ".join(parts) + " WHERE player_id = $1",
        *values,
    )


# ---------------------------------------------------------------- задания

async def get_quests(connection, player_id, day):
    return await connection.fetch(
        """
        SELECT id, code, title, goal_kind, goal_code, goal_amount, progress,
               reward_coins, reward_gems, reward_xp, status
          FROM quests
         WHERE player_id = $1 AND day = $2
         ORDER BY id
        """,
        player_id,
        day,
    )


async def create_quest(connection, player_id, quest, day):
    await connection.execute(
        """
        INSERT INTO quests (
            player_id, code, title, goal_kind, goal_code, goal_amount,
            reward_coins, reward_gems, reward_xp, day
        )
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
        ON CONFLICT (player_id, code, day) DO NOTHING
        """,
        player_id,
        quest["code"],
        quest["title"],
        quest["goal_kind"],
        quest.get("goal_code"),
        quest["goal_amount"],
        quest["reward_coins"],
        quest["reward_gems"],
        quest["reward_xp"],
        day,
    )


async def progress_quests(connection, player_id, day, goal_kind, code, amount):
    """Двигает прогресс всех активных заданий подходящего типа."""
    await connection.execute(
        """
        UPDATE quests
           SET progress = LEAST(progress + $5, goal_amount)
         WHERE player_id = $1
           AND day = $2
           AND status = 'active'
           AND goal_kind = $3
           AND (goal_code IS NULL OR goal_code = $4)
        """,
        player_id,
        day,
        goal_kind,
        code,
        amount,
    )


async def claim_quest(connection, player_id, quest_id):
    """Помечает задание выполненным. Возвращает строку с наградой или None."""
    return await connection.fetchrow(
        """
        UPDATE quests
           SET status = 'claimed'
         WHERE id = $2
           AND player_id = $1
           AND status = 'active'
           AND progress >= goal_amount
        RETURNING reward_coins, reward_gems, reward_xp, title
        """,
        player_id,
        quest_id,
    )


# -------------------------------------------------------------- достижения

async def get_claimed_achievements(connection, player_id):
    rows = await connection.fetch(
        "SELECT code FROM achievements WHERE player_id = $1",
        player_id,
    )

    return {row["code"] for row in rows}


async def claim_achievement(connection, player_id, code):
    """True, если награда выдана впервые."""
    row = await connection.fetchrow(
        """
        INSERT INTO achievements (player_id, code)
        VALUES ($1, $2)
        ON CONFLICT (player_id, code) DO NOTHING
        RETURNING code
        """,
        player_id,
        code,
    )

    return row is not None


# ------------------------------------------------------------------ рейтинг

async def leaderboard(connection, limit=20):
    return await connection.fetch(
        """
        SELECT p.first_name, p.level, p.xp, p.coins, s.harvested
          FROM players p
          LEFT JOIN player_stats s ON s.player_id = p.id
         ORDER BY p.level DESC, p.xp DESC, s.harvested DESC NULLS LAST
         LIMIT $1
        """,
        limit,
    )
