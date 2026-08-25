// Экран «Магазин»: семена, улучшения, декор.

import { esc, fmtNum, fmtDuration } from "../ui.js";

let tab = "seeds";
const quantity = {};

function getQty(code) {
    return quantity[code] || 1;
}

function stepperHtml(code) {
    return `
        <div class="stepper" data-stepper="${code}">
            <button data-step="-1">−</button>
            <span class="qty">${getQty(code)}</span>
            <button data-step="1">+</button>
        </div>
    `;
}

function seedRows(ctx) {
    const level = ctx.state.player.level;
    const coins = ctx.state.player.coins;
    const seeds = ctx.state.seeds || {};

    return Object.entries(ctx.config.crops).map(([code, crop]) => {
        const locked = level < crop.min_level;
        const total = crop.seed_price * getQty(code);
        const poor = coins < total;
        const owned = seeds[code] || 0;

        return `
            <div class="shop-row ${locked ? "locked" : ""}">
                <span class="item-ico">${crop.icon}</span>
                <div class="item-body">
                    <div class="item-name">
                        ${esc(crop.name)}
                        ${owned ? `<span class="owned-tag">${owned} шт</span>` : ""}
                    </div>
                    <div class="item-meta">
                        <span>Время роста: ${fmtDuration(crop.grow_seconds)}</span>
                        <span>🧺 ${crop.yield} шт</span>
                        <span class="hide-sm">Продажа 🪙 ${crop.sell_price}</span>
                    </div>
                    <div class="price" style="margin-top:3px">🪙 ${fmtNum(crop.seed_price)}</div>
                </div>
                <div class="shop-actions">
                    ${locked ? "" : stepperHtml(code)}
                    <button class="btn btn-sm" data-buy-seed="${code}"
                            ${locked || poor ? "disabled" : ""}>
                        ${locked ? `${crop.min_level} ур.` : "Купить"}
                    </button>
                </div>
            </div>
        `;
    }).join("");
}

function upgradeRows(ctx) {
    const level = ctx.state.player.level;
    const coins = ctx.state.player.coins;
    const owned = ctx.state.upgrades || {};

    return Object.entries(ctx.config.upgrades).map(([code, item]) => {
        const have = owned[code] || 0;
        const maxed = have >= item.max_level;
        const locked = level < item.min_level;
        const price = item.price * (have + 1);
        const poor = coins < price;

        return `
            <div class="shop-row ${locked || maxed ? "locked" : ""}">
                <span class="item-ico">${item.icon}</span>
                <div class="item-body">
                    <div class="item-name">
                        ${esc(item.name)}
                        ${item.max_level > 1
                            ? `<span class="${have ? "owned-tag" : "level-tag"}">${have}/${item.max_level}</span>`
                            : have ? '<span class="owned-tag">куплено</span>' : ""}
                    </div>
                    <div class="item-meta"><span>${esc(item.desc)}</span></div>
                    ${maxed ? "" : `<div class="price" style="margin-top:3px">🪙 ${fmtNum(price)}</div>`}
                </div>
                <div class="shop-actions">
                    <button class="btn btn-sm" data-buy-upgrade="${code}"
                            ${locked || maxed || poor ? "disabled" : ""}>
                        ${maxed ? "Максимум" : locked ? `${item.min_level} ур.` : "Купить"}
                    </button>
                </div>
            </div>
        `;
    }).join("");
}

function decorRows(ctx) {
    const level = ctx.state.player.level;
    const coins = ctx.state.player.coins;
    const owned = ctx.state.decor || {};

    return Object.entries(ctx.config.decor).map(([code, item]) => {
        const have = (owned[code] || 0) > 0;
        const locked = level < item.min_level;
        const poor = coins < item.price;

        return `
            <div class="shop-row ${locked || have ? "locked" : ""}">
                <span class="item-ico">${item.icon}</span>
                <div class="item-body">
                    <div class="item-name">
                        ${esc(item.name)}
                        ${have ? '<span class="owned-tag">на ферме</span>' : ""}
                    </div>
                    <div class="item-meta"><span>Украшение фермы</span></div>
                    ${have ? "" : `<div class="price" style="margin-top:3px">🪙 ${fmtNum(item.price)}</div>`}
                </div>
                <div class="shop-actions">
                    <button class="btn btn-sm" data-buy-decor="${code}"
                            ${locked || have || poor ? "disabled" : ""}>
                        ${have ? "Куплено" : locked ? `${item.min_level} ур.` : "Купить"}
                    </button>
                </div>
            </div>
        `;
    }).join("");
}

export default {
    id: "shop",
    title: "Магазин",

    render(ctx) {
        const body = tab === "seeds" ? seedRows(ctx)
            : tab === "upgrades" ? upgradeRows(ctx)
            : decorRows(ctx);

        return `
            <h1 class="section-title">🛒 Магазин</h1>
            <div class="tabs">
                <button data-tab="seeds" class="${tab === "seeds" ? "active" : ""}">Семена</button>
                <button data-tab="upgrades" class="${tab === "upgrades" ? "active" : ""}">Улучшения</button>
                <button data-tab="decor" class="${tab === "decor" ? "active" : ""}">Декор</button>
            </div>
            <div class="shop-list">${body}</div>
        `;
    },

    mount(root, ctx) {
        root.querySelectorAll("[data-tab]").forEach((button) => {
            button.addEventListener("click", () => {
                tab = button.dataset.tab;
                ctx.rerender();
            });
        });

        root.querySelectorAll("[data-stepper]").forEach((node) => {
            const code = node.dataset.stepper;

            node.querySelectorAll("[data-step]").forEach((button) => {
                button.addEventListener("click", () => {
                    const step = Number(button.dataset.step);
                    const next = Math.max(1, Math.min(99, getQty(code) + step));

                    quantity[code] = next;
                    node.querySelector(".qty").textContent = next;

                    ctx.rerender();
                });
            });
        });

        root.querySelectorAll("[data-buy-seed]").forEach((button) => {
            button.addEventListener("click", () => {
                const code = button.dataset.buySeed;

                ctx.act(() => ctx.api.buySeed(code, getQty(code)), {
                    anchor: button,
                });
            });
        });

        root.querySelectorAll("[data-buy-upgrade]").forEach((button) => {
            button.addEventListener("click", () => {
                ctx.act(() => ctx.api.buyUpgrade(button.dataset.buyUpgrade), {
                    anchor: button,
                });
            });
        });

        root.querySelectorAll("[data-buy-decor]").forEach((button) => {
            button.addEventListener("click", () => {
                ctx.act(() => ctx.api.buyDecor(button.dataset.buyDecor), {
                    anchor: button,
                });
            });
        });
    },

    openTab(name) {
        tab = name;
    },
};
