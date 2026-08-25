// Экран «Задания»: ежедневные цели и награды.

import { esc, fmtNum } from "../ui.js";

export default {
    id: "tasks",
    title: "Задания",

    render(ctx) {
        const quests = ctx.state.quests || [];

        const rows = quests.map((quest) => {
            const percent = Math.min(
                100,
                (quest.progress / quest.goal_amount) * 100,
            );

            const claimed = quest.status === "claimed";

            return `
                <div class="quest ${claimed ? "claimed" : quest.done ? "done" : ""}">
                    <span class="item-ico">${claimed ? "✅" : quest.done ? "🎁" : "📋"}</span>
                    <div class="quest-body">
                        <div class="quest-title">${esc(quest.title)}</div>
                        <div class="quest-progress">
                            <div class="bar bar-sm"><i style="width:${percent}%"></i></div>
                            <span class="quest-count">${quest.progress} / ${quest.goal_amount}</span>
                        </div>
                        <div class="quest-reward">
                            <span class="chip chip-gold">🪙 ${fmtNum(quest.reward_coins)}</span>
                            ${quest.reward_gems
                                ? `<span class="chip chip-gem">💎 ${quest.reward_gems}</span>`
                                : ""}
                            <span class="chip">✨ ${quest.reward_xp} XP</span>
                        </div>
                    </div>
                    ${claimed
                        ? '<span class="owned-tag">Получено</span>'
                        : `<button class="btn btn-sm" data-claim="${quest.id}"
                                ${quest.done ? "" : "disabled"}>Забрать</button>`}
                </div>
            `;
        }).join("");

        return `
            <h1 class="section-title">📋 Задания дня</h1>
            <p class="muted" style="margin-bottom:14px">
                Обновляются каждый день. Награда растёт вместе с уровнем.
            </p>
            <div class="stack">${rows}</div>
        `;
    },

    mount(root, ctx) {
        root.querySelectorAll("[data-claim]").forEach((button) => {
            button.addEventListener("click", () => {
                ctx.act(() => ctx.api.claimQuest(Number(button.dataset.claim)), {
                    anchor: button,
                });
            });
        });
    },
};
