// 05 InteractivePulse — サーバ⇔クライアント双方向通信
//
// 対応する Python: nodes/ex05_interactive_pulse.py
//
// ここで扱う JS API:
//   - api.addEventListener(name, handler)
//       サーバ側 send_sync(name, data) で送られるイベントを購読
//   - api.fetchApi(path, options)
//       カスタム HTTP エンドポイントを叩く (fetch のラッパ)
//   - app.extensionManager.toast.add({severity, summary, detail, life})
//       トースト通知
//   - node.addWidget("button", name, value, callback)
//       標準 button ウィジェットの追加

import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

// --- サーバ → クライアント進捗イベント受信 ---
api.addEventListener("sg_pulse.progress", (ev) => {
    const d = ev.detail;
    const node = app.graph.getNodeById?.(Number(d.node_id));
    if (!node || node.comfyClass !== "SG_InteractivePulse") return;
    node._sgPulseProgress = { i: d.i, total: d.total };
    node.setDirtyCanvas(true, false);
});

api.addEventListener("sg_pulse.done", (ev) => {
    const d = ev.detail;
    const node = app.graph.getNodeById?.(Number(d.node_id));
    if (!node || node.comfyClass !== "SG_InteractivePulse") return;
    node._sgPulseRun = d.run_count;
    // 完了後 0.8 秒バーを残してから消す
    setTimeout(() => {
        node._sgPulseProgress = null;
        node.setDirtyCanvas(true, false);
    }, 800);
});

app.registerExtension({
    name: "SGCustomNodeSample.InteractivePulse",

    async nodeCreated(node) {
        if (node.comfyClass !== "SG_InteractivePulse") return;

        node._sgPulseRun = 0;
        node._sgPulseProgress = null;

        // --- Ping: GET エンドポイントを叩いてトースト表示 ---
        node.addWidget("button", "Ping server", null, async () => {
            try {
                const res = await api.fetchApi("/sg_pulse/ping");
                const data = await res.json();
                app.extensionManager.toast.add({
                    severity: "info",
                    summary: "Pulse Ping",
                    detail: `server_time=${data.server_time.toFixed(2)} | total=${data.total_pulses}`,
                    life: 3000,
                });
            } catch (e) {
                app.extensionManager.toast.add({
                    severity: "error",
                    summary: "Ping failed",
                    detail: String(e),
                    life: 4000,
                });
            }
        });

        // --- Reset: POST エンドポイントでカウンタリセット ---
        node.addWidget("button", "Reset all counters", null, async () => {
            await api.fetchApi("/sg_pulse/reset", { method: "POST" });
            for (const n of app.graph._nodes ?? []) {
                if (n.comfyClass === "SG_InteractivePulse") {
                    n._sgPulseRun = 0;
                    n._sgPulseProgress = null;
                    n.setDirtyCanvas(true, false);
                }
            }
            app.extensionManager.toast.add({
                severity: "success",
                summary: "Pulse",
                detail: "All counters reset",
                life: 2000,
            });
        });
    },

    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== "SG_InteractivePulse") return;

        const origDraw = nodeType.prototype.onDrawForeground;
        nodeType.prototype.onDrawForeground = function (ctx) {
            origDraw?.apply(this, arguments);
            if (this.flags?.collapsed) return;

            // プログレスバーを下部に描画
            const barH = 8;
            const barY = this.size[1] - barH - 6;
            const barX = 6;
            const barW = this.size[0] - 12;

            ctx.save();
            ctx.fillStyle = "rgba(0, 0, 0, 0.35)";
            ctx.fillRect(barX, barY, barW, barH);

            const p = this._sgPulseProgress;
            if (p && p.total > 0) {
                const ratio = Math.min(1, p.i / p.total);
                ctx.fillStyle = "#4ec9b0";
                ctx.fillRect(barX, barY, barW * ratio, barH);
            }

            // runs + progress テキスト
            ctx.font = "11px sans-serif";
            ctx.fillStyle = "#ffffff";
            ctx.textBaseline = "bottom";
            ctx.textAlign = "left";
            const runs = this._sgPulseRun ?? 0;
            const label = p ? `runs: ${runs} | pulse ${p.i}/${p.total}` : `runs: ${runs}`;
            ctx.fillText(label, barX, barY - 2);
            ctx.restore();
        };
    },
});
