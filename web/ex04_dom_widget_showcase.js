// 04 DOMWidgetShowcase — DOMベースのカスタムウィジェット
//
// 対応する Python: nodes/ex04_dom_widget_showcase.py
//
// ここで扱う JS API:
//   - node.addDOMWidget(name, type, element, options)
//       HTML 要素を ComfyUI ノード上のウィジェットとして登録する
//   - node.addWidget("button", name, value, callback)
//       標準の button ウィジェットを追加する (カラー/テキストピッカー等と違い
//       ボタンは V1 の addWidget API で足せる)
//   - options.serialize: false
//       このウィジェットの値をワークフロー JSON に保存しない。
//       今回はカラー値の保存は元の STRING ウィジェットに任せるためこれを指定する。

import { app } from "../../scripts/app.js";

// --- 色ユーティリティ ---
function complementaryHex(hex) {
    const m = /^#([0-9A-Fa-f]{6})$/.exec(hex);
    if (!m) return "#808080";
    const r = 255 - parseInt(m[1].slice(0, 2), 16);
    const g = 255 - parseInt(m[1].slice(2, 4), 16);
    const b = 255 - parseInt(m[1].slice(4, 6), 16);
    return "#" + [r, g, b].map((v) => v.toString(16).padStart(2, "0").toUpperCase()).join("");
}

function randomHex() {
    return "#" + Math.floor(Math.random() * 0x1000000)
        .toString(16).padStart(6, "0").toUpperCase();
}

app.registerExtension({
    name: "SGCustomNodeSample.DOMWidgetShowcase",

    async nodeCreated(node) {
        // NODE_CLASS_MAPPINGS のキー
        if (node.comfyClass !== "SG_SolidColorImage") return;

        // 元の STRING ウィジェット (hex 値の実体はこちらが保持する)
        const colorWidget = node.widgets?.find((w) => w.name === "color");
        if (!colorWidget) return;

        // --- 1) HTML5 カラーピッカー ---
        const picker = document.createElement("input");
        picker.type = "color";
        picker.value = colorWidget.value || "#FFAA00";
        picker.style.width = "100%";
        picker.style.height = "28px";
        picker.style.boxSizing = "border-box";
        picker.style.cursor = "pointer";
        picker.style.border = "none";
        picker.style.padding = "0";

        picker.oninput = () => {
            // DOM → STRING ウィジェット値の同期 (保存対象はこちら)
            colorWidget.value = picker.value.toUpperCase();
            updateComplementary();
            // setDirtyCanvas はここでは呼ばない:
            //   <input type="color"> の oninput はドラッグ中に連続発火するため、
            //   毎回 setDirtyCanvas(true, true) を呼ぶと LiteGraph のキャンバス全体
            //   (グリッド + 全ノード) が毎フレーム再描画され FPS が著しく落ちる。
            //   picker と comp は DOM 要素なのでブラウザ側で自動再ペイントされ、
            //   元の STRING ウィジェットの表示は LiteGraph の通常再描画で追従する。
        };

        // --- 2) 補色プレビュー (read-only DOM ウィジェット) ---
        const comp = document.createElement("div");
        Object.assign(comp.style, {
            height: "18px",
            border: "1px solid #000",
            fontSize: "11px",
            textAlign: "center",
            color: "#fff",
            fontFamily: "monospace",
            lineHeight: "18px",
            textShadow: "0 0 2px rgba(0,0,0,0.9)",
        });

        function updateComplementary() {
            const c = complementaryHex(colorWidget.value);
            comp.style.background = c;
            comp.textContent = `comp ${c}`;
        }
        updateComplementary();

        // --- addDOMWidget でノードに貼り付け ---
        // serialize: false にしないと DOM ウィジェットの値もワークフロー JSON に
        // 書かれてしまい、元の STRING ウィジェットと二重保存になる
        node.addDOMWidget("color_picker_ui", "color_picker", picker, {
            serialize: false,
            getValue: () => picker.value.toUpperCase(),
            setValue: (v) => {
                picker.value = v;
                colorWidget.value = v.toUpperCase();
                updateComplementary();
            },
        });
        node.addDOMWidget("complementary_ui", "complementary", comp, {
            serialize: false,
            getValue: () => comp.textContent,
        });

        // --- 3) Randomize ボタン (標準の button ウィジェット) ---
        node.addWidget("button", "🎲 Randomize", null, () => {
            const h = randomHex();
            colorWidget.value = h;
            picker.value = h;
            updateComplementary();
            node.setDirtyCanvas(true, true);
        });

        // ワークフロー復元時に DOM 要素を STRING 値と同期させる
        const origOnConfigure = node.onConfigure;
        node.onConfigure = function (info) {
            origOnConfigure?.apply(this, arguments);
            if (colorWidget.value && /^#[0-9A-Fa-f]{6}$/.test(colorWidget.value)) {
                picker.value = colorWidget.value;
                updateComplementary();
            }
        };
    },
});
