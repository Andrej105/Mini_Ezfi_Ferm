// Экран «Ферма»: поле с грядками, действия, быстрые кнопки, задание дня.

import {
    esc, fmtNum, fmtTimer, fmtDuration, openSheet, toast, haptic,
} from "../ui.js";

let selected = null;

function plotById(state, slot) {
    return state.plots.find((plot) => plot.slot === slot) || null;
}

function remaining(plot, ctx) {
    if (plot.state !== "growing" || !plot.ready_at) {
        return 0;
    }

    return Math.max(0, plot.ready_at - ctx.now());
}

function isReady(plot, ctx) {
    return plot.state === "growing" && remaining(plot, ctx) <= 0;
}

function progressOf(plot, ctx) {
    if (plot.state !== "growing" || !plot.total) {
        return 0;
    }

    const done = (ctx.now() - plot.planted_at) / plot.total;

    return Math.max(0, Math.min(1, done));
}

/** Что показываем на грядке в зависимости от стадии роста. */
function stageOf(progress, ready) {
    if (ready) {
        return 2;
    }

    if (progress < 0.4) {
        return 0;
    }

    return 1;
}

function stageIcon(crop, stage) {
    if (stage === 0) {
        return "🌱";
    }

    if (stage === 1) {
        return "🌿";
    }

    return crop ? crop.icon : "🌾";
}

function stageScale(stage) {
    return [0.55, 0.78, 1][stage];
}

function plotHtml(plot, ctx) {
    const crop = plot.crop ? ctx.config.crops[plot.crop] : null;
    const classes = ["plot"];

    if (selected === plot.slot) {
        classes.push("selected");
    }

    if (plot.state === "locked") {
        classes.push("is-locked");

        const price = plot.unlock_price;

        return `
            <button class="${classes.join(" ")}" data-slot="${plot.slot}">
                <span class="plot-lock">
                    <span class="lock-ico">🔒</span>
                    ${price ? `<span>🪙 ${fmtNum(price)}</span>` : ""}
                </span>
            </button>
        `;
    }

    if (plot.state === "empty") {
        classes.push("is-empty");

        return `
            <button class="${classes.join(" ")}" data-slot="${plot.slot}">
                <span class="plot-hint">＋</span>
            </button>
        `;
    }

    const left = remaining(plot, ctx);
    const ready = left <= 0;
    const progress = progressOf(plot, ctx);
    const stage = stageOf(progress, ready);

    classes.push("is-growing");

    if (ready) {
        classes.push("is-ready");
    }

    return `
        <button class="${classes.join(" ")}" data-slot="${plot.slot}"
                data-stage="${stage}">
            ${plot.watered ? '<span class="plot-badge water">💧</span>' : ""}
            ${ready ? '<span class="plot-badge">✓</span>' : ""}
            <span class="plot-crop" style="--scale:${stageScale(stage)}">
                ${stageIcon(crop, stage)}
            </span>
            <span class="plot-timer">${ready ? "Готово" : fmtTimer(left)}</span>
            <span class="plot-progress"><i style="width:${progress * 100}%"></i></span>
        </button>
    `;
}

function sceneHtml(ctx) {
    const owned = Object.keys(ctx.state.decor || {});
    const icons = owned.map((code) => ctx.config.decor[code]?.icon || "🌳");

    const left = icons.slice(0, Math.ceil(icons.length / 2));
    const right = icons.slice(Math.ceil(icons.length / 2));

    const render = (list) => list
        .map((icon) => `<span class="scene-item">${icon}</span>`)
        .join("");

    return `
        <div class="board-scene">
            <div class="scene-side">${render(left)}</div>
            <div class="scene-side">${render(right)}<span class="scene-item">🏡</span></div>
        </div>
    `;
}

function questCardHtml(ctx) {
    const quests = ctx.state.quests || [];
    const active = quests.find((quest) => quest.status === "active");

    if (!active) {
        return `
            <div class="card">
                <div class="card-head"><h3>📋 Задание дня</h3></div>
                <p class="muted">Все задания на сегодня выполнены. Возвращайся завтра!</p>
            </div>
        `;
    }

    const percent = Math.min(100, (active.progress / active.goal_amount) * 100);

    return `
        <div class="card">
            <div class="card-head">
                <h3>📋 Задание дня</h3>
                <span class="spacer"></span>
                <span class="chip chip-gold">🪙 ${fmtNum(active.reward_coins)}</span>
            </div>
            <div class="quest-title">${esc(active.title)}</div>
            <div class="quest-progress">
                <div class="bar bar-sm"><i style="width:${percent}%"></i></div>
                <span class="quest-count">${active.progress} / ${active.goal_amount}</span>
            </div>
            ${active.done
                ? `<button class="btn btn-block btn-sm" style="margin-top:10px"
                        data-claim="${active.id}">Забрать награду</button>`
                : ""}
        </div>
    `;
}

function actionsHtml(ctx) {
    const plot = selected === null ? null : plotById(ctx.state, selected);

    const ready = plot && isReady(plot, ctx);
    const growing = plot && plot.state === "growing" && !ready;
    const anyReady = ctx.state.plots.some((item) => isReady(item, ctx));
    const anyEmpty = ctx.state.plots.some((item) => item.state === "empty");

    const gems = plot && growing ? plot.speedup_gems : 0;

    return `
        <div class="actions">
            <button class="btn" data-act="plant" ${anyEmpty ? "" : "disabled"}>
                🌱 Посадить
            </button>
            <button class="btn btn-blue" data-act="water"
                    ${growing && !plot.watered ? "" : "disabled"}>
                💧 Полить
            </button>
            <button class="btn btn-amber" data-act="speedup"
                    ${growing ? "" : "disabled"}>
                ⚡ Ускорить ${gems ? `<span class="gem-cost">💎${gems}</span>` : ""}
            </button>
            <button class="btn btn-ghost" data-act="harvest"
                    ${ready || anyReady ? "" : "disabled"}>
                🧺 Собрать
            </button>
        </div>
        <div class="action-hint">${hintText(ctx, plot, ready, growing)}</div>
    `;
}

function hintText(ctx, plot, ready, growing) {
    if (!plot) {
        return "Выбери грядку, чтобы полить или ускорить";
    }

    if (plot.state === "empty") {
        return `Грядка ${plot.slot + 1}: пусто — можно сажать`;
    }

    if (ready) {
        return `Грядка ${plot.slot + 1}: урожай готов!`;
    }

    if (growing) {
        const crop = ctx.config.crops[plot.crop];

        return `Грядка ${plot.slot + 1}: ${crop ? crop.name : "растёт"} — ${fmtTimer(remaining(plot, ctx))}`;
    }

    return "";
}

/* ------------------------------------------------------------ шторки */

function seedSheet(ctx, slot, mode) {
    const crops = ctx.config.crops;
    const seeds = ctx.state.seeds || {};
    const level = ctx.state.player.level;

    const rows = Object.entries(crops).map(([code, crop]) => {
        const owned = seeds[code] || 0;
        const locked = level < crop.min_level;
        const disabled = locked || owned <= 0;

        return `
            <button class="seed-row" data-code="${code}" ${disabled ? "disabled" : ""}>
                <span class="item-ico">${crop.icon}</span>
                <span class="item-body">
                    <span class="item-name">${esc(crop.name)}</span>
                    <span class="item-meta">
                        <span>⏱ ${fmtDuration(crop.grow_seconds)}</span>
                        <span>🧺 ${crop.yield} шт</span>
                    </span>
                </span>
                <span class="${owned > 0 ? "owned-tag" : "level-tag"}">
                    ${locked ? `${crop.min_level} ур.` : `${owned} шт`}
                </span>
            </button>
        `;
    }).join("");

    const hasSeeds = Object.values(seeds).some((value) => value > 0);

    openSheet({
        title: mode === "all" ? "🌱 Засеять все грядки" : "🌱 Что посадить?",
        body: `
            <div class="seed-list">${rows}</div>
            ${hasSeeds ? "" : `
                <p class="muted" style="margin-top:12px;text-align:center">
                    Семена закончились — купи их в магазине
                </p>
                <button class="btn btn-block" style="margin-top:10px" data-go-shop="1">
                    🛒 В магазин
                </button>
            `}
        `,
        onMount(root, close) {
            root.querySelectorAll(".seed-row").forEach((button) => {
                button.addEventListener("click", () => {
                    const code = button.dataset.code;

                    close();

                    if (mode === "all") {
                        ctx.act(() => ctx.api.plantAll(code));
                    } else {
                        ctx.act(() => ctx.api.plant(slot, code));
                    }
                });
            });

            const shop = root.querySelector("[data-go-shop]");

            if (shop) {
                shop.addEventListener("click", () => {
                    close();
                    ctx.go("shop");
                });
            }
        },
    });
}

function unlockSheet(ctx, plot) {
    const level = ctx.state.player.level;

    if (!plot.unlock_price) {
        toast("Эту грядку открыть нельзя", "err");
        return;
    }

    const enough = ctx.state.player.coins >= plot.unlock_price;
    const levelOk = level >= (plot.unlock_level || 1);

    openSheet({
        title: "🚜 Распахать грядку",
        body: `
            <p class="muted">
                Новая грядка №${plot.slot + 1} — больше места для урожая.
            </p>
            <div class="shop-row" style="margin:14px 0">
                <span class="item-ico">🟫</span>
                <span class="item-body">
                    <span class="item-name">Грядка ${plot.slot + 1}</span>
                    <span class="item-meta">Нужен ${plot.unlock_level} уровень</span>
                </span>
                <span class="price">🪙 ${fmtNum(plot.unlock_price)}</span>
            </div>
            <button class="btn btn-block" data-unlock="1"
                    ${enough && levelOk ? "" : "disabled"}>
                ${!levelOk ? `Нужен ${plot.unlock_level} уровень`
                    : enough ? "Распахать" : "Не хватает монет"}
            </button>
        `,
        onMount(root, close) {
            const button = root.querySelector("[data-unlock]");

            if (button) {
                button.addEventListener("click", () => {
                    close();
                    ctx.act(() => ctx.api.unlockPlot(plot.slot));
                });
            }
        },
    });
}

/* ------------------------------------------------------------- экран */

export default {
    id: "farm",
    title: "Ферма",

    render(ctx) {
        const plots = ctx.state.plots
            .map((plot) => plotHtml(plot, ctx))
            .join("");

        return `
            <div class="farm-layout">
                <div class="stack">
                    <div>
                        <h1 class="section-title">🌾 Моя ферма</h1>
                        <div class="board">
                            ${sceneHtml(ctx)}
                            <div class="plots">${plots}</div>
                        </div>
                        <div id="farm-actions">${actionsHtml(ctx)}</div>
                    </div>
                </div>

                <div class="stack">
                    <div class="card">
                        <div class="card-head"><h3>⚡ Быстрые действия</h3></div>
                        <div class="quick">
                            <button class="quick-btn" data-quick="harvest">
                                <span class="q-ico">🧺</span> Собрать всё
                            </button>
                            <button class="quick-btn" data-quick="plant">
                                <span class="q-ico">🌱</span> Засеять всё
                            </button>
                            <button class="quick-btn" data-quick="sell">
                                <span class="q-ico">💰</span> Продать всё
                            </button>
                            <button class="quick-btn" data-quick="tasks">
                                <span class="q-ico">📋</span> Задания
                            </button>
                        </div>
                    </div>

                    ${questCardHtml(ctx)}
                </div>
            </div>
        `;
    },

    mount(root, ctx) {
        // Сброс выбора, если грядка изменилась.
        if (selected !== null && !plotById(ctx.state, selected)) {
            selected = null;
        }

        root.querySelectorAll(".plot").forEach((node) => {
            node.addEventListener("click", () => {
                const slot = Number(node.dataset.slot);
                const plot = plotById(ctx.state, slot);

                if (!plot) {
                    return;
                }

                haptic("light");

                if (plot.state === "locked") {
                    unlockSheet(ctx, plot);
                    return;
                }

                selected = slot;

                if (plot.state === "empty") {
                    this.refreshActions(ctx);
                    seedSheet(ctx, slot, "one");
                    return;
                }

                if (isReady(plot, ctx)) {
                    ctx.act(() => ctx.api.harvest(slot), { anchor: node });
                    return;
                }

                this.refreshActions(ctx);
            });
        });

        root.querySelectorAll("[data-act]").forEach((button) => {
            button.addEventListener("click", () => {
                this.onAction(button.dataset.act, ctx, button);
            });
        });

        root.querySelectorAll("[data-quick]").forEach((button) => {
            button.addEventListener("click", () => {
                const kind = button.dataset.quick;

                if (kind === "harvest") {
                    ctx.act(() => ctx.api.harvestAll(), { anchor: button });
                } else if (kind === "plant") {
                    seedSheet(ctx, null, "all");
                } else if (kind === "sell") {
                    ctx.act(() => ctx.api.sellAll(), { anchor: button });
                } else if (kind === "tasks") {
                    ctx.go("tasks");
                }
            });
        });

        const claim = root.querySelector("[data-claim]");

        if (claim) {
            claim.addEventListener("click", () => {
                ctx.act(() => ctx.api.claimQuest(Number(claim.dataset.claim)), {
                    anchor: claim,
                });
            });
        }
    },

    onAction(kind, ctx, button) {
        const plot = selected === null ? null : plotById(ctx.state, selected);

        if (kind === "plant") {
            const target = plot && plot.state === "empty"
                ? plot
                : ctx.state.plots.find((item) => item.state === "empty");

            if (!target) {
                toast("Свободных грядок нет", "err");
                return;
            }

            selected = target.slot;
            seedSheet(ctx, target.slot, "one");
            return;
        }

        if (!plot) {
            toast("Сначала выбери грядку", "err");
            return;
        }

        if (kind === "water") {
            ctx.act(() => ctx.api.water(plot.slot), { anchor: button });
        } else if (kind === "speedup") {
            ctx.act(() => ctx.api.speedup(plot.slot), { anchor: button });
        } else if (kind === "harvest") {
            if (isReady(plot, ctx)) {
                ctx.act(() => ctx.api.harvest(plot.slot), { anchor: button });
            } else {
                ctx.act(() => ctx.api.harvestAll(), { anchor: button });
            }
        }
    },

    refreshActions(ctx) {
        const host = document.getElementById("farm-actions");

        if (!host) {
            return;
        }

        host.innerHTML = actionsHtml(ctx);

        host.querySelectorAll("[data-act]").forEach((button) => {
            button.addEventListener("click", () => {
                this.onAction(button.dataset.act, ctx, button);
            });
        });

        document.querySelectorAll(".plot").forEach((node) => {
            node.classList.toggle(
                "selected",
                Number(node.dataset.slot) === selected,
            );
        });
    },

    /** Каждую секунду: таймеры, стадии роста, состояние кнопок. */
    tick(root, ctx) {
        let changed = false;

        ctx.state.plots.forEach((plot) => {
            const node = root.querySelector(`.plot[data-slot="${plot.slot}"]`);

            if (!node || plot.state !== "growing") {
                return;
            }

            const left = remaining(plot, ctx);
            const ready = left <= 0;
            const progress = progressOf(plot, ctx);
            const stage = stageOf(progress, ready);

            const timer = node.querySelector(".plot-timer");
            const bar = node.querySelector(".plot-progress > i");

            if (timer) {
                timer.textContent = ready ? "Готово" : fmtTimer(left);
            }

            if (bar) {
                bar.style.width = `${progress * 100}%`;
            }

            if (Number(node.dataset.stage) !== stage) {
                node.dataset.stage = stage;

                const crop = ctx.config.crops[plot.crop];
                const icon = node.querySelector(".plot-crop");

                if (icon) {
                    icon.textContent = stageIcon(crop, stage);
                    icon.style.setProperty("--scale", stageScale(stage));
                }

                if (ready) {
                    node.classList.add("is-ready");

                    if (!node.querySelector(".plot-badge:not(.water)")) {
                        node.insertAdjacentHTML(
                            "afterbegin",
                            '<span class="plot-badge">✓</span>',
                        );
                    }
                }

                changed = true;
            }
        });

        if (changed) {
            this.refreshActions(ctx);
        }
    },

    reset() {
        selected = null;
    },
};
