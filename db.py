# -*- coding: utf-8 -*-
"""Подключение к PostgreSQL."""

import os
import pathlib

import asyncpg


DEFAULT_URL = "postgresql://postgres:postgres@localhost:5432/minifarm"

SCHEMA_PATH = pathlib.Path(__file__).parent / "schema.sql"

_pool = None


def database_url():
    return os.getenv("DATABASE_URL", DEFAULT_URL)


async def connect():
    """Создаёт пул соединений и накатывает схему."""
    global _pool

    if _pool is not None:
        return _pool

    try:
        _pool = await asyncpg.create_pool(
            dsn=database_url(),
            min_size=1,
            max_size=10,
            command_timeout=10,
        )
    except Exception as error:
        raise RuntimeError(
            "Не удалось подключиться к PostgreSQL по адресу "
            f"{database_url()}\n"
            "Проверь, что сервер запущен и база создана:\n"
            "  createdb minifarm\n"
            f"Исходная ошибка: {error}"
        ) from error

    await init_schema()

    return _pool


async def init_schema():
    sql = SCHEMA_PATH.read_text(encoding="utf-8")

    async with _pool.acquire() as connection:
        await connection.execute(sql)


async def close():
    global _pool

    if _pool is not None:
        await _pool.close()
        _pool = None


def pool():
    if _pool is None:
        raise RuntimeError("Пул соединений не инициализирован")

    return _pool


def acquire():
    """async with db.acquire() as connection: ..."""
    return pool().acquire()


def transaction(connection):
    return connection.transaction()
