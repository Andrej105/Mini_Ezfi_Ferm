// Мелкие помощники интерфейса: форматирование, тосты, шторки, анимации.

import { tg, inTelegram } from "./api.js";

const toastHost = () => document.getElementById("toast-host");
const sheetHost = () => document.getElementById("sheet-host");

export function esc(value) {
    return String(value === null || value === undefined ? "" : value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

export function fmtNum(value) {
    return Math.round(Number(value) || 0)
        .toString()
        .replace(/\B(?=(\d{3})+(?!\d))/g, " ");
}

function pad(value) {
    return String(value).padStart(2, "0");
}

/** Обратный отсчёт: 29:45 или 1:29:45 */
export function fmtTimer(seconds) {
    seconds = Math.max(0, Math.ceil(seconds));

    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;

    if (hours > 0) {
        return `${hours}:${pad(minutes)}:${pad(secs)}`;
    }

    return `${pad(minutes)}:${pad(secs)}`;
}

/** Человеческая длительность: «30 мин», «1 ч», «2 ч 30 мин» */
export function fmtDuration(seconds) {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.round((seconds % 3600) / 60);

    if (hours && minutes) {
        return `${hours} ч ${minutes} мин`;
    }

    if (hours) {
        return `${hours} ч`;
    }

    return `${minutes} мин`;
}

export function plural(count, one, few, many) {
    const mod10 = count % 10;
    const mod100 = count % 100;

    if (mod10 === 1 && mod100 !== 11) {
        return one;
    }

    if (mod10 >= 2 && mod10 <= 4 && (mod100 < 10 || mod100 >= 20)) {
        return few;
    }

    return many;
}

export function toast(message, kind = "") {
    const host = toastHost();

    if (!host) {
        return;
    }

    const node = document.createElement("div");

    node.className = `toast ${kind}`.trim();
    node.textContent = message;

    host.appendChild(node);

    setTimeout(() => node.remove(), 2800);
}

export function haptic(kind = "light") {
    if (!inTelegram || !tg.HapticFeedback) {
        return;
    }

    if (localStorage.getItem("minifarm.haptics") === "0") {
        return;
    }

    try {
        if (kind === "success" || kind === "error" || kind === "warning") {
            tg.HapticFeedback.notificationOccurred(kind);
        } else {
            tg.HapticFeedback.impactOccurred(kind);
        }
    } catch (error) {
        /* тактильная отдача не критична */
    }
}

let sheetCloser = null;

export function openSheet({ title, body, onMount }) {
    const host = sheetHost();

    host.innerHTML = `
        <div class="sheet-backdrop" data-close="1"></div>
        <div class="sheet">
            <div class="sheet-grip"></div>
            <div class="sheet-title">${title}</div>
            <div class="sheet-body">${body}</div>
        </div>
    `;

    host.classList.remove("hidden");

    const close = () => closeSheet();

    host.querySelector("[data-close]").addEventListener("click", close);

    sheetCloser = close;

    if (inTelegram && tg.BackButton) {
        tg.BackButton.show();
    }

    if (onMount) {
        onMount(host.querySelector(".sheet-body"), close);
    }

    return close;
}

export function closeSheet() {
    const host = sheetHost();

    host.classList.add("hidden");
    host.innerHTML = "";

    sheetCloser = null;

    if (inTelegram && tg.BackButton) {
        tg.BackButton.hide();
    }
}

export function sheetIsOpen() {
    return Boolean(sheetCloser);
}

/** Всплывающее «+54» рядом с точкой клика или у ресурса в шапке. */
export function flyText(text, anchor, kind = "") {
    const node = document.createElement("div");

    node.className = `fly ${kind}`.trim();
    node.textContent = text;

    let x = window.innerWidth / 2;
    let y = window.innerHeight / 2;

    if (anchor && anchor.getBoundingClientRect) {
        const box = anchor.getBoundingClientRect();

        x = box.left + box.width / 2;
        y = box.top + box.height / 2;
    }

    node.style.left = `${x}px`;
    node.style.top = `${y}px`;

    document.body.appendChild(node);

    setTimeout(() => node.remove(), 1000);
}

export function showLevelUp(level, reward) {
    const node = document.createElement("div");

    node.className = "levelup";
    node.innerHTML = `
        <div class="levelup-card">
            <div style="font-size:34px">🎉</div>
            <div style="font-weight:800">Новый уровень</div>
            <b>${level}</b>
            <div style="margin-top:6px">🪙 +${fmtNum(reward.coins)} · 💎 +${reward.gems}</div>
        </div>
    `;

    document.body.appendChild(node);

    haptic("success");

    setTimeout(() => node.remove(), 2600);
}

export function bump(element) {
    if (!element) {
        return;
    }

    element.classList.remove("bump");
    void element.offsetWidth;
    element.classList.add("bump");
}
