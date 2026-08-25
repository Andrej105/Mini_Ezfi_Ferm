# -*- coding: utf-8 -*-
"""Офлайн-версия Mini Farm для терминала: python game.py

Работает на тех же правилах, что и веб-версия (calculator.py),
но состояние живёт только в памяти — база тут не нужна.
"""

import time

import calculator
import config
from player import new_player


player = new_player()


def ask_int(prompt, default=1):
    raw = input(prompt).strip()

    if not raw:
        return default

    try:
        value = int(raw)
    except ValueError:
        print("Нужно число.")
        return None

    if value <= 0:
        print("Число должно быть больше нуля.")
        return None

    return value


def find_plot(slot):
    for plot in player["plots"]:
        if plot["slot"] == slot:
            return plot

    return None


def show_status():
    print("\n--- ФЕРМА ---")
    print(f"Монеты: {player['coins']}   Кристаллы: {player['gems']}")
    print(f"Уровень: {player['level']}  "
          f"Опыт: {player['xp']}/{calculator.xp_to_next(player['level'])}")
    print(f"Семена: {player['seeds'] or 'пусто'}")
    print(f"Склад: {player['storage'] or 'пусто'}")

    print("\nГрядки:")

    for plot in player["plots"]:
        if plot["state"] == "locked":
            print(f"  [{plot['slot']}] закрыта "
                  f"({calculator.plot_unlock_price(plot['slot'])} монет)")

        elif plot["state"] == "empty":
            print(f"  [{plot['slot']}] пусто")

        else:
            crop = config.CROPS[plot["crop"]]
            left = calculator.remaining_seconds(plot["ready_at"])

            if left <= 0:
                print(f"  [{plot['slot']}] {crop['name']} — готово к сбору")
            else:
                print(f"  [{plot['slot']}] {crop['name']} — ещё {left // 60} мин "
                      f"{left % 60} сек")


def handle_buy():
    print("Культуры:", ", ".join(config.CROPS))

    code = input("Что купить: ").strip()
    crop = config.CROPS.get(code)

    if not crop:
        print("Такой культуры нет.")
        return

    quantity = ask_int("Сколько семян (по умолчанию 1): ")

    if quantity is None:
        return

    total = calculator.calculate_cost(crop["seed_price"], quantity)

    if not calculator.can_buy(player["coins"], total):
        print("Не хватает монет.")
        return

    player["coins"] = calculator.buy_seed(player["coins"], total)

    calculator.add_to_inventory(player["seeds"], code, quantity)

    print(f"Куплено: {crop['name']} x{quantity} за {total} монет.")


def handle_plant():
    slot = ask_int("Номер грядки: ", default=None)

    if slot is None:
        return

    plot = find_plot(slot)

    if plot is None or plot["state"] != "empty":
        print("Грядка занята или закрыта.")
        return

    code = input("Что сажаем: ").strip()

    if code not in config.CROPS:
        print("Такой культуры нет.")
        return

    if not calculator.take_from_inventory(player["seeds"], code, 1):
        print("Нет семян.")
        return

    now = time.time()

    plot["state"] = "growing"
    plot["crop"] = code
    plot["planted_at"] = now
    plot["ready_at"] = now + calculator.grow_seconds(code)
    plot["watered"] = False

    print(f"{config.CROPS[code]['name']} посажена на грядку {slot}.")


def handle_water():
    slot = ask_int("Номер грядки: ", default=None)

    if slot is None:
        return

    plot = find_plot(slot)

    if plot is None or plot["state"] != "growing":
        print("Поливать нечего.")
        return

    if plot["watered"]:
        print("Уже полито.")
        return

    plot["ready_at"] = calculator.watered_ready_at(
        plot["planted_at"], plot["ready_at"]
    )

    plot["watered"] = True

    print("Полито — урожай поспеет быстрее.")


def handle_harvest():
    collected = 0

    for plot in player["plots"]:
        if plot["state"] != "growing":
            continue

        if not calculator.is_ready(plot["ready_at"]):
            continue

        crop = config.CROPS[plot["crop"]]
        amount = crop["yield"]

        calculator.add_to_inventory(player["storage"], plot["crop"], amount)

        player["level"], player["xp"], ups = calculator.apply_xp(
            player["level"], player["xp"], crop["xp"]
        )

        if ups:
            print(f"Новый уровень: {player['level']}!")

        plot["state"] = "empty"
        plot["crop"] = None
        plot["planted_at"] = None
        plot["ready_at"] = None
        plot["watered"] = False

        collected += amount

    if collected:
        print(f"Собрано: {collected} шт.")
    else:
        print("Готового урожая пока нет.")


def handle_sell():
    code = input("Что продаём: ").strip()

    if code not in config.CROPS:
        print("Такой культуры нет.")
        return

    quantity = ask_int("Сколько (по умолчанию всё): ",
                       default=player["storage"].get(code, 0))

    if not quantity:
        print("На складе пусто.")
        return

    if not calculator.take_from_inventory(player["storage"], code, quantity):
        print("На складе столько нет.")
        return

    earned = calculator.calculate_cost(calculator.sell_price(code), quantity)

    player["coins"] += earned

    print(f"Продано за {earned} монет. Баланс: {player['coins']}.")


def run_game():
    while True:
        print("\n--- MINI FARM ---")
        print("1. Купить семена")
        print("2. Посадить")
        print("3. Полить")
        print("4. Собрать урожай")
        print("5. Продать урожай")
        print("6. Статус фермы")
        print("0. Выход")

        choice = input("Действие: ").strip()

        if choice == "1":
            handle_buy()
        elif choice == "2":
            handle_plant()
        elif choice == "3":
            handle_water()
        elif choice == "4":
            handle_harvest()
        elif choice == "5":
            handle_sell()
        elif choice == "6":
            show_status()
        elif choice == "0":
            print("Пока!")
            break
        else:
            print("Неизвестная команда.")


if __name__ == "__main__":
    run_game()
