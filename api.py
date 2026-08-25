# -*- coding: utf-8 -*-
"""HTTP-слой Mini Farm: FastAPI + отдача статики фронтенда."""

import contextlib
import os
import pathlib
import secrets

from fastapi import Depends, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

import auth
import config
import db
import game_service
from game_service import GameError


STATIC_DIR = pathlib.Path(__file__).parent / "static"


@contextlib.asynccontextmanager
async def lifespan(app):
    await db.connect()

    yield

    await db.close()


app = FastAPI(title="Mini Farm", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(GameError)
async def game_error_handler(request: Request, error: GameError):
    return JSONResponse(
        status_code=400,
        content={"ok": False, "message": str(error)},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, error: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={"ok": False, "message": "Неверные данные запроса"},
    )


# ------------------------------------------------------------ авторизация

async def current_player(
    x_telegram_init_data: str = Header(default=None),
    x_guest_id: str = Header(default=None),
):
    """Определяет игрока по заголовкам запроса."""
    if x_telegram_init_data:
        user = auth.check_init_data(x_telegram_init_data)

        if user is None and auth.dev_mode() and not auth.bot_token():
            user = auth.parse_init_data_unsafe(x_telegram_init_data)

        if user is None:
            raise GameError("Подпись Telegram не прошла проверку")

        return await game_service.ensure_player(
            tg_user=user["id"],
            profile=auth.profile_from_user(user),
        )

    if x_guest_id:
        if not auth.valid_guest_key(x_guest_id):
            raise GameError("Неверный гостевой ключ")

        return await game_service.ensure_player(guest_key=x_guest_id)

    raise GameError("Нужен вход: открой игру в Telegram или получи гостевой ключ")


PlayerId = Depends(current_player)


# ------------------------------------------------------------------ схемы

class BuySeedIn(BaseModel):
    code: str
    quantity: int = Field(default=1, ge=1, le=999)


class PlantIn(BaseModel):
    slot: int = Field(ge=0, le=config.TOTAL_PLOTS - 1)
    code: str


class PlantAllIn(BaseModel):
    code: str


class SlotIn(BaseModel):
    slot: int = Field(ge=0, le=config.TOTAL_PLOTS - 1)


class SellIn(BaseModel):
    code: str
    quantity: int = Field(default=1, ge=1, le=9999)


class CodeIn(BaseModel):
    code: str


class QuestIn(BaseModel):
    id: int


class RenameIn(BaseModel):
    name: str


# ----------------------------------------------------------------- страницы

@app.get("/", include_in_schema=False)
def index():
    # Саму страницу не кешируем, чтобы новая версия приезжала сразу.
    # Файлы css/js подключены с ?v=N — увеличивай номер после правок.
    return FileResponse(
        STATIC_DIR / "index.html",
        headers={"Cache-Control": "no-store"},
    )


@app.get("/health", include_in_schema=False)
async def health():
    try:
        async with db.acquire() as connection:
            await connection.fetchval("SELECT 1")

        return {"ok": True, "database": "up"}
    except Exception as error:
        return JSONResponse(
            status_code=503,
            content={"ok": False, "database": "down", "error": str(error)},
        )


# ------------------------------------------------------------------- API

@app.post("/api/guest")
async def create_guest():
    """Выдаёт гостевой ключ для игры на сайте (без Telegram)."""
    guest_key = secrets.token_urlsafe(24)

    player_id = await game_service.ensure_player(guest_key=guest_key)

    return {
        "ok": True,
        "guest_key": guest_key,
        "state": await game_service.get_state(player_id),
    }


@app.get("/api/config")
def game_config():
    return {
        "crops": config.CROPS,
        "upgrades": config.UPGRADES,
        "decor": config.DECOR,
        "plot_unlock": config.PLOT_UNLOCK,
        "total_plots": config.TOTAL_PLOTS,
        "costs": {
            "plant": config.COST_PLANT,
            "water": config.COST_WATER,
            "harvest": config.COST_HARVEST,
        },
        "water_bonus": config.WATER_BONUS,
        "seconds_per_gem": config.SECONDS_PER_GEM,
        "energy_regen_seconds": config.ENERGY_REGEN_SECONDS,
        "energy_refill_gems": config.ENERGY_REFILL_GEMS,
    }


@app.get("/api/state")
async def state(player_id: int = PlayerId):
    return {"ok": True, "state": await game_service.get_state(player_id)}


@app.post("/api/buy/seed")
async def buy_seed(body: BuySeedIn, player_id: int = PlayerId):
    return await game_service.buy_seed(player_id, body.code, body.quantity)


@app.post("/api/buy/upgrade")
async def buy_upgrade(body: CodeIn, player_id: int = PlayerId):
    return await game_service.buy_upgrade(player_id, body.code)


@app.post("/api/buy/decor")
async def buy_decor(body: CodeIn, player_id: int = PlayerId):
    return await game_service.buy_decor(player_id, body.code)


@app.post("/api/plant")
async def plant(body: PlantIn, player_id: int = PlayerId):
    return await game_service.plant(player_id, body.slot, body.code)


@app.post("/api/plant/all")
async def plant_all(body: PlantAllIn, player_id: int = PlayerId):
    return await game_service.plant_all(player_id, body.code)


@app.post("/api/water")
async def water(body: SlotIn, player_id: int = PlayerId):
    return await game_service.water(player_id, body.slot)


@app.post("/api/speedup")
async def speedup(body: SlotIn, player_id: int = PlayerId):
    return await game_service.speedup(player_id, body.slot)


@app.post("/api/harvest")
async def harvest(body: SlotIn, player_id: int = PlayerId):
    return await game_service.harvest(player_id, body.slot)


@app.post("/api/harvest/all")
async def harvest_all(player_id: int = PlayerId):
    return await game_service.harvest_all(player_id)


@app.post("/api/sell")
async def sell(body: SellIn, player_id: int = PlayerId):
    return await game_service.sell(player_id, body.code, body.quantity)


@app.post("/api/sell/all")
async def sell_all(player_id: int = PlayerId):
    return await game_service.sell_all(player_id)


@app.post("/api/plots/unlock")
async def unlock_plot(body: SlotIn, player_id: int = PlayerId):
    return await game_service.unlock_plot(player_id, body.slot)


@app.post("/api/quests/claim")
async def claim_quest(body: QuestIn, player_id: int = PlayerId):
    return await game_service.claim_quest(player_id, body.id)


@app.post("/api/achievements/claim")
async def claim_achievement(body: CodeIn, player_id: int = PlayerId):
    return await game_service.claim_achievement(player_id, body.code)


@app.post("/api/profile/rename")
async def rename(body: RenameIn, player_id: int = PlayerId):
    return await game_service.rename(player_id, body.name)


@app.post("/api/energy/refill")
async def refill_energy(player_id: int = PlayerId):
    return await game_service.refill_energy(player_id)


@app.get("/api/leaderboard")
async def leaderboard():
    return {"ok": True, "players": await game_service.leaderboard()}


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
