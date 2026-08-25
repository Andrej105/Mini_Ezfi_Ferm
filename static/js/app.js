// Точка входа: сборка оболочки, роутинг между экранами, обновление состояния.

import { api, tg, inTelegram, ensureSession } from "./api.js";
import {
    fmtNum, toast, haptic, flyText, showLevelUp, bump,
    closeSheet, sheetIsOpen,
} from "./ui.js";

import farm from "./screens/farm.js";
import shop from "./screens/shop.js";
import storage from "./screens/storage.js";
import tasks from "./screens/tasks.js";
import achievements from "./screens/achievements.js";
import profile from "./screens/profile.js";

const screens = { farm, shop, storage, tasks, achievements, profile };

const app = {
    config: null,
    state: null,
    screen: "farm",
    offset: 0,       // разница между часами сервера и браузера
    live: { energy: 0, nextIn: 0 },
    busy: false,
};

/* --------------------------------------------------------------- время */

function now() {
    return Date.now() / 1000 + app.offset;
}

function syncClock(state) {
    app.offset = state.server_time - Date.now() / 1000;
}

/* ---------------------------------------------------------------- тема */

function applyTheme() {
    const saved = localStorage.getItem("minifarm.theme") || "auto";

    let dark;

    if (saved === "auto") {
        dark = tg && tg.colorScheme
            ? tg.colorScheme === "dark"
            : window.matchMedia("(prefers-color-scheme: dark)").matches;
    } else {
        dark = saved === "dark";
    }

    document.documentElement.dataset.theme = dark ? "dark" : "light";

    if (inTelegram && tg.setHeaderColor) {
        try {
            tg.setHeaderColor(dark ? "#221E18" : "#FFFDF7");
            tg.setBackgroundColor(dark ? "#16130F" : "#F2E9D6");
        } catch (error) {
            /* старые версии Telegram не умеют менять цвет */
        }
    }
}

function setTheme(mode) {
    localStorage.setItem("minifarm.theme", mode);
    applyTheme();
}

/* ------------------------------------------------------------ контекст */

const ctx = {
    api,
    get state() {
        return app.state;
    },
    get config() {
        return app.config;
    },
    now,
    setTheme,
    go: navigate,
    rerender: renderScreen,
    act,
};

/* ------------------------------------------------------------ действия */

async function act(call, options = {}) {
    if (app.busy) {
        return;
    }

    app.busy = true;

    try {
        const data = await call();

        applyState(data.state);

        if (data.message) {
            toast(data.message, "ok");
        }

        playEvents(data.events || [], options.anchor);
        haptic("light");
    } catch (error) {
        toast(error.message, "err");
        haptic("error");
    } finally {
        app.busy = false;
    }
}

function playEvents(events, anchor) {
    const coinsEl = document.getElementById("res-coins");
    const gemsEl = document.getElementById("res-gems");

    events.forEach((event) => {
        if (event.type === "coins") {
            flyText(
                `${event.amount > 0 ? "+" : ""}${fmtNum(event.amount)} 🪙`,
                coinsEl,
                event.amount < 0 ? "neg" : "",
            );

            bump(coinsEl);
        } else if (event.type === "gems") {
            flyText(`${fmtNum(event.amount)} 💎`, gemsEl, "gem neg");
            bump(gemsEl);
        } else if (event.type === "xp") {
            flyText(`+${event.amount} XP`, anchor, "xp");
        } else if (event.type === "harvest") {
            const crop = app.config.crops[event.code];

            flyText(`+${event.amount} ${crop ? crop.icon : "🌾"}`, anchor);
        } else if (event.type === "reward") {
            flyText(`+${fmtNum(event.coins)} 🪙`, anchor);
            bump(coinsEl);
        } else if (event.type === "level_up") {
            showLevelUp(event.level, event);
        }
    });
}

/* -------------------------------------------------------------- рендер */

function applyState(state) {
    app.state = state;

    syncClock(state);

    app.live.energy = state.player.energy;
    app.live.nextIn = state.player.next_energy_in;

    renderTop();
    renderScreen();
}

function renderTop() {
    const player = app.state.player;

    document.getElementById("res-coins").textContent = fmtNum(player.coins);
    document.getElementById("res-gems").textContent = fmtNum(player.gems);

    renderEnergy();

    // Карточка игрока в сайдбаре
    const percent = Math.min(100, (player.xp / player.xp_next) * 100);

    document.getElementById("sp-name").textContent = player.name;
    document.getElementById("sp-level").textContent = `Уровень ${player.level}`;
    document.getElementById("sp-xp-bar").style.width = `${percent}%`;
    document.getElementById("sp-xp").textContent =
        `${fmtNum(player.xp)} / ${fmtNum(player.xp_next)}`;

    const avatar = document.getElementById("sp-avatar");

    if (player.photo && !avatar.querySelector("img")) {
        avatar.innerHTML = `<img src="${player.photo}" alt="">`;
    }

    // Значок «есть готовое задание»
    const readyQuest = (app.state.quests || [])
        .some((quest) => quest.done && quest.status === "active");

    document.querySelectorAll("[data-badge='tasks']").forEach((node) => {
        node.classList.toggle("hidden", !readyQuest);
    });
}

function renderEnergy() {
    const player = app.state.player;
    const value = document.getElementById("res-energy");

    value.textContent = `${app.live.energy} / ${player.energy_max}`;

    const add = document.getElementById("energy-add");

    add.classList.toggle("hidden", app.live.energy >= player.energy_max);
}

function renderScreen() {
    const screen = screens[app.screen];
    const root = document.getElementById("content");

    root.innerHTML = screen.render(ctx);

    if (screen.mount) {
        screen.mount(root, ctx);
    }

    document.querySelectorAll("[data-screen]").forEach((node) => {
        node.classList.toggle("active", node.dataset.screen === app.screen);
    });

    if (inTelegram && tg.BackButton) {
        if (app.screen === "farm") {
            tg.BackButton.hide();
        } else {
            tg.BackButton.show();
        }
    }
}

function navigate(name) {
    if (!screens[name] || app.screen === name) {
        return;
    }

    app.screen = name;

    haptic("light");
    renderScreen();

    document.getElementById("content").scrollTo?.({ top: 0 });
    window.scrollTo({ top: 0, behavior: "smooth" });
}

/* --------------------------------------------------------------- цикл */

function tick() {
    if (!app.state) {
        return;
    }

    // Энергия восстанавливается сама — показываем это в реальном времени.
    const max = app.state.player.energy_max;

    if (app.live.energy < max) {
        app.live.nextIn -= 1;

        if (app.live.nextIn <= 0) {
            app.live.energy = Math.min(max, app.live.energy + 1);
            app.live.nextIn = app.state.player.energy_regen_seconds;
        }

        renderEnergy();
    }

    const screen = screens[app.screen];

    if (screen.tick) {
        screen.tick(document.getElementById("content"), ctx);
    }
}

async function refresh(silent = true) {
    try {
        const data = await api.state();

        applyState(data.state);
    } catch (error) {
        if (!silent) {
            toast(error.message, "err");
        }
    }
}

/* --------------------------------------------------------------- старт */

function wireShell() {
    document.querySelectorAll("[data-screen]").forEach((node) => {
        node.addEventListener("click", () => navigate(node.dataset.screen));
    });

    document.getElementById("energy-add").addEventListener("click", () => {
        act(() => api.refillEnergy(), {
            anchor: document.getElementById("res-energy"),
        });
    });

    document.getElementById("btn-settings").addEventListener("click", () => {
        navigate("profile");
    });

    document.addEventListener("visibilitychange", () => {
        if (!document.hidden) {
            refresh();
        }
    });

    window.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && sheetIsOpen()) {
            closeSheet();
        }
    });

    if (inTelegram) {
        tg.onEvent("themeChanged", applyTheme);

        if (tg.BackButton) {
            tg.BackButton.onClick(() => {
                if (sheetIsOpen()) {
                    closeSheet();
                } else {
                    navigate("farm");
                }
            });
        }
    }
}

function showFatal(message) {
    document.getElementById("content").innerHTML = `
        <div class="card empty-state">
            <span class="empty-ico">🚧</span>
            <h3 style="margin-bottom:6px">Ферма не открылась</h3>
            <p class="muted">${message}</p>
            <button class="btn" style="margin-top:14px"
                    onclick="location.reload()">Попробовать снова</button>
        </div>
    `;
}

async function boot() {
    applyTheme();

    if (inTelegram) {
        tg.ready();
        tg.expand();
    }

    wireShell();

    try {
        await ensureSession();

        const [configData, stateData] = await Promise.all([
            api.config(),
            api.state(),
        ]);

        app.config = configData;

        document.getElementById("loader").classList.add("hidden");
        document.getElementById("app").classList.remove("hidden");

        applyState(stateData.state);

        setInterval(tick, 1000);
        setInterval(() => refresh(true), 60000);
    } catch (error) {
        document.getElementById("loader").classList.add("hidden");
        document.getElementById("app").classList.remove("hidden");

        showFatal(error.message);
    }
}

boot();
