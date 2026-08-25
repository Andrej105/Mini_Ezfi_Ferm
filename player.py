# -*- coding: utf-8 -*-
"""Игрок для офлайн-версии (game.py). Веб-версия хранит игроков в PostgreSQL."""

import config


def new_plots():
    plots = []

    for slot in range(config.TOTAL_PLOTS):
        plots.append({
            "slot": slot,
            "state": "empty" if slot < config.STARTING_PLOTS else "locked",
            "crop": None,
            "planted_at": None,
            "ready_at": None,
            "watered": False,
        })

    return plots


def new_player():
    return {
        "coins": config.START_COINS,
        "gems": config.START_GEMS,
        "level": 1,
        "xp": 0,
        "seeds": dict(config.START_SEEDS),
        "storage": {},
        "plots": new_plots(),
    }


player = new_player()
