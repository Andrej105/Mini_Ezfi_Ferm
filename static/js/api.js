// Клиент API: Telegram Mini App или гостевой вход с сайта.

const GUEST_STORAGE_KEY = "minifarm.guest";

export const tg = window.Telegram && window.Telegram.WebApp
    ? window.Telegram.WebApp
    : null;

// Скрипт telegram-web-app.js подключается и в обычном браузере, поэтому
// «мы в Telegram» определяем по наличию initData, а не по самому объекту.
export const inTelegram = Boolean(tg && tg.initData);

let guestKey = localStorage.getItem(GUEST_STORAGE_KEY) || null;

export class ApiError extends Error {}

function headers() {
    const value = { "Content-Type": "application/json" };

    if (tg && tg.initData) {
        value["X-Telegram-Init-Data"] = tg.initData;
    } else if (guestKey) {
        value["X-Guest-Id"] = guestKey;
    }

    return value;
}

async function request(path, body) {
    let response;

    try {
        response = await fetch(path, {
            method: body === undefined ? "GET" : "POST",
            headers: headers(),
            body: body === undefined ? undefined : JSON.stringify(body),
        });
    } catch (error) {
        throw new ApiError("Нет связи с сервером");
    }

    let data = null;

    try {
        data = await response.json();
    } catch (error) {
        throw new ApiError("Сервер вернул неожиданный ответ");
    }

    if (!response.ok || data.ok === false) {
        throw new ApiError(data.message || data.detail || "Что-то пошло не так");
    }

    return data;
}

export function isTelegram() {
    return inTelegram;
}

export async function ensureSession() {
    if (isTelegram()) {
        return "telegram";
    }

    if (guestKey) {
        return "guest";
    }

    const data = await request("/api/guest", {});

    guestKey = data.guest_key;
    localStorage.setItem(GUEST_STORAGE_KEY, guestKey);

    return "guest";
}

export const api = {
    config: () => request("/api/config"),
    state: () => request("/api/state"),

    buySeed: (code, quantity) => request("/api/buy/seed", { code, quantity }),
    buyUpgrade: (code) => request("/api/buy/upgrade", { code }),
    buyDecor: (code) => request("/api/buy/decor", { code }),

    plant: (slot, code) => request("/api/plant", { slot, code }),
    plantAll: (code) => request("/api/plant/all", { code }),
    water: (slot) => request("/api/water", { slot }),
    speedup: (slot) => request("/api/speedup", { slot }),
    harvest: (slot) => request("/api/harvest", { slot }),
    harvestAll: () => request("/api/harvest/all", {}),

    sell: (code, quantity) => request("/api/sell", { code, quantity }),
    sellAll: () => request("/api/sell/all", {}),

    unlockPlot: (slot) => request("/api/plots/unlock", { slot }),
    claimQuest: (id) => request("/api/quests/claim", { id }),
    claimAchievement: (code) => request("/api/achievements/claim", { code }),

    refillEnergy: () => request("/api/energy/refill", {}),
    rename: (name) => request("/api/profile/rename", { name }),
    leaderboard: () => request("/api/leaderboard"),
};
