// Экран «Склад»: собранный урожай и продажа.

import { esc, fmtNum, plural } from "../ui.js";

const quantity = {};

function getQty(code, max) {
    const value = quantity[code] || 1;

    return Math.max(1, Math.min(max, value));
}

export default {
    id: "storage",
    title: "Склад",

    render(ctx) {
        const storage = ctx.state.storage || {};
        const codes = Object.keys(storage).filter((code) => storage[code] > 0);
        const multiplier = ctx.state.sell_multiplier || 1;

        if (!codes.length) {
            return `
                <h1 class="section-title">📦 Склад</h1>
                <div class="card empty-state">
                    <span class="empty-ico">🧺</span>
                    Склад пуст. Собери урожай на ферме — он появится здесь.
                </div>
            `;
        }

        let total = 0;
        let count = 0;

        const cards = codes.map((code) => {
            const crop = ctx.config.crops[code];
            const amount = storage[code];
            const price = Math.round(crop.sell_price * multiplier);
            const qty = getQty(code, amount);

            total += price * amount;
            count += amount;

            return `
                <div class="storage-card">
                    <div class="storage-head">
                        <span class="item-ico">${crop.icon}</span>
                        <span class="item-body">
                            <span class="item-name">${esc(crop.name)}</span>
                            <span class="item-meta">🪙 ${price} за шт.</span>
                        </span>
                        <span class="storage-qty">${fmtNum(amount)}</span>
                    </div>
                    <div class="storage-foot">
                        <div class="stepper" data-stepper="${code}" data-max="${amount}">
                            <button data-step="-1">−</button>
                            <span class="qty">${qty}</span>
                            <button data-step="1">+</button>
                        </div>
                        <button class="btn btn-sm" data-sell="${code}">
                            Продать 🪙 ${fmtNum(price * qty)}
                        </button>
                    </div>
                </div>
            `;
        }).join("");

        return `
            <h1 class="section-title">📦 Склад</h1>
            <div class="summary">
                <span style="font-size:22px">🪙</span>
                <span>
                    ${fmtNum(count)} ${plural(count, "единица", "единицы", "единиц")}
                    урожая на ${fmtNum(total)} монет
                </span>
                <span class="spacer"></span>
                <button class="btn btn-sm" data-sell-all="1">Продать всё</button>
            </div>
            <div class="grid-auto">${cards}</div>
        `;
    },

    mount(root, ctx) {
        root.querySelectorAll("[data-stepper]").forEach((node) => {
            const code = node.dataset.stepper;
            const max = Number(node.dataset.max);

            node.querySelectorAll("[data-step]").forEach((button) => {
                button.addEventListener("click", () => {
                    const step = Number(button.dataset.step);

                    quantity[code] = Math.max(
                        1,
                        Math.min(max, getQty(code, max) + step),
                    );

                    ctx.rerender();
                });
            });
        });

        root.querySelectorAll("[data-sell]").forEach((button) => {
            button.addEventListener("click", () => {
                const code = button.dataset.sell;
                const max = ctx.state.storage[code] || 0;

                ctx.act(() => ctx.api.sell(code, getQty(code, max)), {
                    anchor: button,
                });
            });
        });

        const sellAll = root.querySelector("[data-sell-all]");

        if (sellAll) {
            sellAll.addEventListener("click", () => {
                ctx.act(() => ctx.api.sellAll(), { anchor: sellAll });
            });
        }
    },
};
