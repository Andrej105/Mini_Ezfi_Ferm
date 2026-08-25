// Экран «Профиль»: игрок, статистика, настройки, рейтинг.

import { esc, fmtNum, toast, openSheet } from "../ui.js";
import { isTelegram } from "../api.js";

let leaders = null;

function avatarHtml(player) {
    if (player.photo) {
        return `<span class="avatar"><img src="${esc(player.photo)}" alt=""></span>`;
    }

    return '<span class="avatar">🧑‍🌾</span>';
}

function daysPlayed(state) {
    const days = (Date.now() / 1000 - state.stats.since) / 86400;

    return Math.max(1, Math.floor(days) + 1);
}

export default {
    id: "profile",
    title: "Профиль",

    render(ctx) {
        const player = ctx.state.player;
        const stats = ctx.state.stats;
        const percent = Math.min(100, (player.xp / player.xp_next) * 100);
        const theme = localStorage.getItem("minifarm.theme") || "auto";

        return `
            <h1 class="section-title">👤 Профиль</h1>

            <div class="card">
                <div class="profile-head">
                    ${avatarHtml(player)}
                    <div style="flex:1;min-width:0">
                        <div class="profile-name">${esc(player.name)}</div>
                        ${player.username
                            ? `<div class="muted">@${esc(player.username)}</div>`
                            : ""}
                        <span class="level-pill">⭐ Уровень ${player.level}</span>
                    </div>
                    <button class="icon-btn" data-rename="1" title="Изменить имя">✏️</button>
                </div>

                <div class="bar bar-xp"><i style="width:${percent}%"></i></div>
                <div class="item-meta" style="justify-content:space-between;margin-top:6px">
                    <span>Опыт</span>
                    <span>${fmtNum(player.xp)} / ${fmtNum(player.xp_next)}</span>
                </div>
            </div>

            <div class="card" style="margin-top:14px">
                <div class="card-head"><h3>📊 Статистика</h3></div>
                <div class="stat-grid">
                    <div class="stat">
                        <div class="stat-value">${fmtNum(stats.planted)}</div>
                        <div class="stat-label">посажено</div>
                    </div>
                    <div class="stat">
                        <div class="stat-value">${fmtNum(stats.harvested)}</div>
                        <div class="stat-label">собрано</div>
                    </div>
                    <div class="stat">
                        <div class="stat-value">${fmtNum(stats.sold)}</div>
                        <div class="stat-label">продано</div>
                    </div>
                    <div class="stat">
                        <div class="stat-value">${fmtNum(stats.coins_earned)}</div>
                        <div class="stat-label">заработано</div>
                    </div>
                    <div class="stat">
                        <div class="stat-value">${fmtNum(stats.watered)}</div>
                        <div class="stat-label">поливов</div>
                    </div>
                    <div class="stat">
                        <div class="stat-value">${fmtNum(stats.plots_unlocked)}</div>
                        <div class="stat-label">грядок</div>
                    </div>
                    <div class="stat">
                        <div class="stat-value">${fmtNum(stats.decor_owned)}</div>
                        <div class="stat-label">декора</div>
                    </div>
                    <div class="stat">
                        <div class="stat-value">${fmtNum(daysPlayed(ctx.state))}</div>
                        <div class="stat-label">дней на ферме</div>
                    </div>
                </div>
            </div>

            <div class="card" style="margin-top:14px">
                <div class="card-head"><h3>🗂 Разделы</h3></div>
                <button class="seed-row" data-go="achievements">
                    <span class="item-ico">⭐</span>
                    <span class="item-body">
                        <span class="item-name">Достижения</span>
                        <span class="item-meta">Награды за большие цели</span>
                    </span>
                    <span class="muted">›</span>
                </button>
                <button class="seed-row" data-go="tasks" style="margin-top:8px">
                    <span class="item-ico">📋</span>
                    <span class="item-body">
                        <span class="item-name">Задания дня</span>
                        <span class="item-meta">Ежедневные цели и награды</span>
                    </span>
                    <span class="muted">›</span>
                </button>
            </div>

            <div class="card" style="margin-top:14px">
                <div class="card-head"><h3>⚙️ Настройки</h3></div>

                <div class="setting-row">
                    <span class="item-ico">🌗</span>
                    <div class="item-body">
                        <div class="item-name">Тема</div>
                        <div class="item-meta">Светлая, тёмная или как в системе</div>
                    </div>
                    <div class="tabs" style="margin:0;flex:none">
                        <button data-theme="auto" class="${theme === "auto" ? "active" : ""}">Авто</button>
                        <button data-theme="light" class="${theme === "light" ? "active" : ""}">☀️</button>
                        <button data-theme="dark" class="${theme === "dark" ? "active" : ""}">🌙</button>
                    </div>
                </div>

                <div class="setting-row">
                    <span class="item-ico">📳</span>
                    <div class="item-body">
                        <div class="item-name">Вибрация</div>
                        <div class="item-meta">Отклик при действиях в Telegram</div>
                    </div>
                    <button class="switch ${localStorage.getItem("minifarm.haptics") !== "0" ? "on" : ""}"
                            data-haptics="1"></button>
                </div>

                <div class="setting-row">
                    <span class="item-ico">${isTelegram() ? "✈️" : "🌐"}</span>
                    <div class="item-body">
                        <div class="item-name">${isTelegram() ? "Аккаунт Telegram" : "Гостевой аккаунт"}</div>
                        <div class="item-meta">
                            ${isTelegram()
                                ? "Прогресс привязан к твоему Telegram"
                                : "Прогресс хранится в этом браузере. Открой игру в Telegram, чтобы играть с любого устройства."}
                        </div>
                    </div>
                </div>
            </div>

            <div class="card" style="margin-top:14px">
                <div class="card-head">
                    <h3>🏆 Лучшие фермеры</h3>
                    <span class="spacer"></span>
                    <button class="btn btn-sm btn-ghost" data-leaders="1">Обновить</button>
                </div>
                <div id="leaders">
                    ${leaders ? leadersHtml(leaders) : '<p class="muted">Нажми «Обновить», чтобы увидеть рейтинг</p>'}
                </div>
            </div>
        `;
    },

    mount(root, ctx) {
        root.querySelectorAll("[data-go]").forEach((button) => {
            button.addEventListener("click", () => ctx.go(button.dataset.go));
        });

        root.querySelectorAll("[data-theme]").forEach((button) => {
            button.addEventListener("click", () => {
                ctx.setTheme(button.dataset.theme);
                ctx.rerender();
            });
        });

        const haptics = root.querySelector("[data-haptics]");

        if (haptics) {
            haptics.addEventListener("click", () => {
                const on = haptics.classList.toggle("on");

                localStorage.setItem("minifarm.haptics", on ? "1" : "0");
            });
        }

        const rename = root.querySelector("[data-rename]");

        if (rename) {
            rename.addEventListener("click", () => {
                openSheet({
                    title: "✏️ Имя фермера",
                    body: `
                        <input class="input" id="rename-input" maxlength="24"
                               value="${esc(ctx.state.player.name)}">
                        <button class="btn btn-block" style="margin-top:12px"
                                data-save="1">Сохранить</button>
                    `,
                    onMount(sheet, close) {
                        const input = sheet.querySelector("#rename-input");

                        sheet.querySelector("[data-save]")
                            .addEventListener("click", () => {
                                const value = input.value.trim();

                                if (value.length < 2) {
                                    toast("Слишком короткое имя", "err");
                                    return;
                                }

                                close();
                                ctx.act(() => ctx.api.rename(value));
                            });
                    },
                });
            });
        }

        const button = root.querySelector("[data-leaders]");

        if (button) {
            button.addEventListener("click", async () => {
                try {
                    const data = await ctx.api.leaderboard();

                    leaders = data.players;

                    document.getElementById("leaders").innerHTML =
                        leadersHtml(leaders);
                } catch (error) {
                    toast(error.message, "err");
                }
            });
        }
    },
};

function leadersHtml(list) {
    if (!list.length) {
        return '<p class="muted">Пока пусто</p>';
    }

    return list.map((player, index) => `
        <div class="lb-row ${index < 3 ? "top" : ""}">
            <span class="lb-place">${index + 1}</span>
            <span class="avatar" style="width:32px;height:32px;font-size:16px">🧑‍🌾</span>
            <span class="item-body">
                <span class="item-name">${esc(player.name)}</span>
                <span class="item-meta">Уровень ${player.level} · собрано ${fmtNum(player.harvested)}</span>
            </span>
            <span class="price">🪙 ${fmtNum(player.coins)}</span>
        </div>
    `).join("");
}
