// 03 ImageInspector — フロントエンド拡張
//
// Python 側 (nodes/ex03_image_inspector.py) が
//   return {"ui": {"stats": [stats_dict]}, "result": (image,)}
// の形で画像統計を送出するので、それを JS 側 onExecuted で受け取り、
// onDrawForeground でノードに重ねて描画する。

import { app } from "../../scripts/app.js";

app.registerExtension({
    name: "SGCustomNodeSample.ImageInspector",

    async beforeRegisterNodeDef(nodeType, nodeData) {
        // NODE_CLASS_MAPPINGS のキーと一致するかで判定する
        if (nodeData.name !== "SG_ImageInspector") return;

        const origExec = nodeType.prototype.onExecuted;
        nodeType.prototype.onExecuted = function (message) {
            origExec?.apply(this, arguments);
            const stats = message?.stats?.[0];
            if (!stats) return;
            this._sgStats = stats;
            this.setDirtyCanvas(true, true);
        };

        const origDraw = nodeType.prototype.onDrawForeground;
        nodeType.prototype.onDrawForeground = function (ctx) {
            origDraw?.apply(this, arguments);
            if (this.flags?.collapsed) return;
            const s = this._sgStats;
            if (!s) return;

            ctx.save();

            // onDrawForeground の座標系はノード本体(タイトル下)の左上原点。
            // 上部は入出力ソケットのラベルがあるので避け、下部にまとめて描画する。
            const barH = 18;
            const padX = 6;
            const barY = this.size[1] - barH - 6;

            ctx.font = "12px sans-serif";
            ctx.textBaseline = "middle";

            // --- 左: 画像サイズ + 平均明度 ---
            const label = `${s.width}x${s.height} | B ${s.mean_brightness.toFixed(2)}`;
            const labelW = ctx.measureText(label).width + padX * 2;
            const labelX = 6;

            ctx.fillStyle = "rgba(0, 0, 0, 0.65)";
            ctx.fillRect(labelX, barY, labelW, barH);
            ctx.fillStyle = "#ffffff";
            ctx.textAlign = "left";
            ctx.fillText(label, labelX + padX, barY + barH / 2);

            // --- 右: dominant color のスウォッチ + hex ---
            const sw = 14;
            const swatchX = this.size[0] - sw - 6;
            const swatchY = barY + (barH - sw) / 2;
            ctx.fillStyle = s.dominant_color;
            ctx.fillRect(swatchX, swatchY, sw, sw);
            ctx.strokeStyle = "#000000";
            ctx.lineWidth = 1;
            ctx.strokeRect(swatchX, swatchY, sw, sw);

            const hexW = ctx.measureText(s.dominant_color).width + padX * 2;
            const hexX = swatchX - hexW - 4;
            ctx.fillStyle = "rgba(0, 0, 0, 0.65)";
            ctx.fillRect(hexX, barY, hexW, barH);
            ctx.fillStyle = "#ffffff";
            ctx.textAlign = "left";
            ctx.fillText(s.dominant_color, hexX + padX, barY + barH / 2);

            ctx.restore();
        };
    },
});
