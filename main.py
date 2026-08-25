# -*- coding: utf-8 -*-
"""Запуск сервера Mini Farm: python main.py"""

import os

import uvicorn

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


def run():
    uvicorn.run(
        "api:app",
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8000")),
        reload=os.getenv("RELOAD", "1") == "1",
    )


if __name__ == "__main__":
    run()
