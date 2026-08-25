-- Схема Mini Farm. Скрипт идемпотентный: выполняется при каждом старте сервера.

CREATE TABLE IF NOT EXISTS players (
    id            BIGSERIAL PRIMARY KEY,
    tg_id         BIGINT UNIQUE,
    guest_key     TEXT UNIQUE,
    username      TEXT,
    first_name    TEXT        NOT NULL DEFAULT 'Фермер',
    photo_url     TEXT,
    coins         BIGINT      NOT NULL DEFAULT 500 CHECK (coins >= 0),
    gems          INTEGER     NOT NULL DEFAULT 10  CHECK (gems >= 0),
    energy        INTEGER     NOT NULL DEFAULT 100 CHECK (energy >= 0),
    energy_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    level         INTEGER     NOT NULL DEFAULT 1   CHECK (level >= 1),
    xp            INTEGER     NOT NULL DEFAULT 0   CHECK (xp >= 0),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_seen_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT players_identity CHECK (tg_id IS NOT NULL OR guest_key IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS plots (
    id          BIGSERIAL PRIMARY KEY,
    player_id   BIGINT      NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    slot        SMALLINT    NOT NULL,
    state       TEXT        NOT NULL DEFAULT 'locked'
                CHECK (state IN ('locked', 'empty', 'growing')),
    crop_code   TEXT,
    planted_at  TIMESTAMPTZ,
    ready_at    TIMESTAMPTZ,
    watered     BOOLEAN     NOT NULL DEFAULT FALSE,
    UNIQUE (player_id, slot)
);

CREATE INDEX IF NOT EXISTS plots_player_idx ON plots (player_id, slot);

CREATE TABLE IF NOT EXISTS inventory (
    player_id BIGINT  NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    kind      TEXT    NOT NULL CHECK (kind IN ('seed', 'crop', 'upgrade', 'decor')),
    code      TEXT    NOT NULL,
    quantity  INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    PRIMARY KEY (player_id, kind, code)
);

CREATE TABLE IF NOT EXISTS player_stats (
    player_id       BIGINT PRIMARY KEY REFERENCES players(id) ON DELETE CASCADE,
    planted         INTEGER NOT NULL DEFAULT 0,
    harvested       INTEGER NOT NULL DEFAULT 0,
    sold            INTEGER NOT NULL DEFAULT 0,
    coins_earned    BIGINT  NOT NULL DEFAULT 0,
    coins_spent     BIGINT  NOT NULL DEFAULT 0,
    gems_spent      INTEGER NOT NULL DEFAULT 0,
    watered         INTEGER NOT NULL DEFAULT 0,
    plots_unlocked  INTEGER NOT NULL DEFAULT 0,
    decor_owned     INTEGER NOT NULL DEFAULT 0,
    days_played     INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS quests (
    id            BIGSERIAL PRIMARY KEY,
    player_id     BIGINT  NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    code          TEXT    NOT NULL,
    title         TEXT    NOT NULL,
    goal_kind     TEXT    NOT NULL CHECK (goal_kind IN ('harvest', 'plant', 'sell')),
    goal_code     TEXT,
    goal_amount   INTEGER NOT NULL CHECK (goal_amount > 0),
    progress      INTEGER NOT NULL DEFAULT 0,
    reward_coins  INTEGER NOT NULL DEFAULT 0,
    reward_gems   INTEGER NOT NULL DEFAULT 0,
    reward_xp     INTEGER NOT NULL DEFAULT 0,
    status        TEXT    NOT NULL DEFAULT 'active'
                  CHECK (status IN ('active', 'claimed')),
    day           DATE    NOT NULL DEFAULT CURRENT_DATE,
    UNIQUE (player_id, code, day)
);

CREATE INDEX IF NOT EXISTS quests_player_day_idx ON quests (player_id, day);

CREATE TABLE IF NOT EXISTS achievements (
    player_id   BIGINT      NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    code        TEXT        NOT NULL,
    claimed_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (player_id, code)
);
