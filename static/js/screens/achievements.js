// Экран «Достижения».

import { esc, fmtNum } from "../ui.js";

export default {
    id: "achievements",
    title: "Достижения",

    render(ctx) {
        const list = ctx.state.achievements || [];

        const done = list.filter((item) => item.done).length;

        const cards = list.map((item) => {
            const percent = Math.min(100, (item.progress / item.goal) * 100);
            const canClaim = item.done && !item.claimed;

            return `
                <div class="ach ${item.done ? "done" : ""}">
                    <span class="ach-ico">${item.icon}</span>
                    <div class="ach-name">${esc(item.name)}</div>
                    <div class="ach-desc">${esc(item.desc)}</div>
                    <div class="bar bar-sm"><i style="width:${percent}%"></i></div>
                    <div class="quest-count">${fmtNum(item.progress)} / ${fmtNum(item.goal)}</div>
                    ${item.claimed
                        ? '<span class="owned-tag">Награда получена</span>'
                        : `<button class="btn btn-sm btn-block" data-claim="${item.code}"
                                ${canClaim ? "" : "disabled"}>
                                🪙 ${fmtNum(item.reward_coins)}${item.reward_gems ? ` · 💎 ${item.reward_gems}` : ""}
                           </button>`}
                </div>
            `;
        }).join("");

        return `
            <h1 class="section-title">⭐ Достижения</h1>
            <p class="muted" style="margin-bottom:14px">
                Открыто ${done} из ${list.length}
            </p>
            <div class="grid-auto grid-ach">${cards}</div>
        `;
    },

    mount(root, ctx) {
        root.querySelectorAll("[data-claim]").forEach((button) => {
            button.addEventListener("click", () => {
                ctx.act(
                    () => ctx.api.claimAchievement(button.dataset.claim),
                    { anchor: button },
                );
            });
        });
    },
};
