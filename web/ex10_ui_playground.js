// 10 UIPlayground — フロントエンド UI 拡張の網羅 (Bonus)
//
// 対応する Python: nodes/ex10_ui_playground.py (ノード登録なし)
//
// ここで扱う JS API (app.registerExtension に渡す宣言形):
//   - settings        ComfyUI 設定ダイアログに項目を追加
//   - commands        コマンドパレット項目を追加
//   - keybindings     コマンドにショートカットを割り当てる
//   - menuCommands    トップバーメニューに項目を追加
//   - aboutPageBadges About 画面に外部リンクバッジを追加
//   - bottomPanelTabs 下部パネルにタブを追加
//   - getSelectionToolboxCommands
//                     ノード選択時のフローティングツールボックスにコマンドを追加
//
// ライフサイクルフック内で使う API:
//   - app.extensionManager.setting.get(id)
//   - app.extensionManager.toast.add({severity, summary, detail, life})
//   - app.extensionManager.dialog.confirm({title, message})
//   - app.extensionManager.registerSidebarTab({...})
//
// 複数の拡張ポイントを 1 つの registerExtension 呼び出しで宣言できることに注目。

import { app } from "../../scripts/app.js";

const SETTING_GREETING = "SGCustomNodeSample.Playground.Greeting";
const CMD_SAY_HI = "sg.playground.sayHi";
const CMD_LOG_SELECTION = "sg.playground.logSelection";

app.registerExtension({
    name: "SGCustomNodeSample.UIPlayground",

    // --- 設定項目 ---
    settings: [
        {
            id: SETTING_GREETING,
            name: "Playground greeting text",
            type: "text",
            defaultValue: "Hello from SG Playground!",
            tooltip: "10 UIPlayground の Say Hi コマンドで表示されるテキスト",
            category: ["Other", "SG Sample", "Playground"],
        },
    ],

    // --- コマンドとキーバインド ---
    commands: [
        {
            id: CMD_SAY_HI,
            label: "SG Playground: Say Hi (toast)",
            // PrimeVue のアイコンクラス。選択ツールボックスやメニュー上で表示される。
            icon: "pi pi-comment",
            function: () => {
                const text = app.extensionManager.setting.get(SETTING_GREETING);
                app.extensionManager.toast.add({
                    severity: "info",
                    summary: "SG Playground",
                    detail: text || "(empty greeting)",
                    life: 3000,
                });
            },
        },
        {
            id: CMD_LOG_SELECTION,
            label: "SG Playground: Log selected nodes to console",
            icon: "pi pi-bolt",
            function: () => {
                const sel = app.graph?.getSelectedNodes?.() ?? {};
                const arr = Object.values(sel);
                console.log("[SGPlayground] selected nodes:", arr);
                app.extensionManager.toast.add({
                    severity: "success",
                    summary: "SG Playground",
                    detail: `Logged ${arr.length} selected node(s)`,
                    life: 2000,
                });
            },
        },
    ],
    keybindings: [
        {
            combo: { key: "h", ctrl: true, alt: true },
            commandId: CMD_SAY_HI,
        },
    ],

    // --- トップバーメニュー ---
    menuCommands: [
        {
            path: ["SG Extensions", "SG Playground"],
            commands: [CMD_SAY_HI, CMD_LOG_SELECTION],
        },
    ],

    // --- About 画面バッジ ---
    aboutPageBadges: [
        {
            label: "SG Sample Pack",
            url: "https://github.com/shutosg/SGCustomNodeSample",
            icon: "pi pi-github",
        },
    ],

    // --- ボトムパネルタブ ---
    bottomPanelTabs: [
        {
            id: "sg-playground-bottom",
            title: "SG Playground Log",
            type: "custom",
            render: (el) => {
                el.innerHTML = `
                    <div style="padding:8px; font-family:monospace; color:#ccc;
                                line-height:1.5;">
                        <b>SG Playground</b> bottom panel tab<br>
                        実際のプラグインではここに履歴やログを流し込む用途。
                    </div>`;
            },
        },
    ],

    // --- 選択ツールボックス (選択ノードの近くにフロートするツールバー) ---
    getSelectionToolboxCommands: (_selectedNode) => {
        // 選択されている間だけ出てくるコマンド。
        // 既に登録済みの commands の id を返すことでボタンが生える。
        return [CMD_LOG_SELECTION];
    },

    // --- ヘルプノード (SG_PlaygroundHelp) の DOM ウィジェット描画 ---
    async nodeCreated(node) {
        if (node.comfyClass !== "SG_PlaygroundHelp") return;

        const help = document.createElement("div");
        Object.assign(help.style, {
            padding: "10px 12px",
            fontFamily: "sans-serif",
            fontSize: "11px",
            lineHeight: "1.5",
            color: "#ddd",
            background: "rgba(0,0,0,0.25)",
            borderRadius: "3px",
            boxSizing: "border-box",
            overflow: "auto",
        });
        help.innerHTML = `
            <div style="font-size:13px; font-weight:bold; color:#fff; margin-bottom:6px;">
                🔰 SG Playground — 拡張機能リファレンス
            </div>
            <div style="color:#aaa; margin-bottom:10px;">
                この拡張が ComfyUI 本体に追加している機能一覧です。
            </div>

            <div style="color:#4ec9b0; font-weight:bold; margin-top:4px;">⚙ 設定項目</div>
            <div>Settings → Other → SG Sample → Playground<br>
                 &nbsp;&nbsp;• Playground greeting text (text)</div>

            <div style="color:#4ec9b0; font-weight:bold; margin-top:8px;">⌨ コマンド</div>
            <div>&nbsp;&nbsp;• SG Playground: Say Hi (toast)<br>
                 &nbsp;&nbsp;• SG Playground: Log selected nodes to console</div>

            <div style="color:#4ec9b0; font-weight:bold; margin-top:8px;">⌨ キーバインド</div>
            <div>&nbsp;&nbsp;<kbd style="background:#333;padding:1px 4px;border-radius:2px;">Ctrl</kbd>
                +<kbd style="background:#333;padding:1px 4px;border-radius:2px;">Alt</kbd>
                +<kbd style="background:#333;padding:1px 4px;border-radius:2px;">H</kbd>
                 → Say Hi</div>

            <div style="color:#4ec9b0; font-weight:bold; margin-top:8px;">📋 メニュー</div>
            <div>トップバー SG Extensions → SG Playground (Say Hi / Log Selection)</div>

            <div style="color:#4ec9b0; font-weight:bold; margin-top:8px;">📂 サイドバータブ</div>
            <div>左サイドバーに <b>SG</b> ⭐ タブ<br>
                 &nbsp;&nbsp;→ confirm ダイアログ + トーストのデモボタン</div>

            <div style="color:#4ec9b0; font-weight:bold; margin-top:8px;">📑 ボトムパネル</div>
            <div>下部パネルに <b>SG Playground Log</b> タブ</div>

            <div style="color:#4ec9b0; font-weight:bold; margin-top:8px;">🎛 選択ツールボックス</div>
            <div>任意ノード選択時 → <b>Log selected nodes</b> ボタンが出現</div>

            <div style="color:#4ec9b0; font-weight:bold; margin-top:8px;">🏷 About バッジ</div>
            <div>About 画面に <b>SG Sample Pack</b> GitHub リンクバッジ</div>
        `;

        node.addDOMWidget("help_card", "playground_help", help, {
            serialize: false,
            getValue: () => "",
        });

        // 初期サイズを少し大きめに (help が収まるように)
        node.size = [360, 440];
    },

    // --- setup: extensionManager が使えるようになるタイミング ---
    async setup() {
        // サイドバータブの登録はここで (登録宣言型の API がないため)
        app.extensionManager.registerSidebarTab({
            id: "sg-playground-sidebar",
            title: "SG",
            icon: "pi pi-star",
            type: "custom",
            render: (el) => {
                el.innerHTML = `
                    <div style="padding:12px; color:#ddd; line-height:1.6;">
                        <h3 style="margin:0 0 8px 0;">SG Playground</h3>
                        <p style="margin:0 0 10px 0; font-size:12px; color:#aaa;">
                            ボタンを押すと confirm ダイアログ → 結果をトーストで表示。
                        </p>
                        <button id="sg-pg-btn"
                            style="padding:6px 12px; cursor:pointer;
                                   background:#4ec9b0; color:#000;
                                   border:none; border-radius:3px;">
                            Show confirm dialog
                        </button>
                    </div>`;
                el.querySelector("#sg-pg-btn").addEventListener("click", async () => {
                    const ok = await app.extensionManager.dialog.confirm({
                        title: "SG Playground",
                        message: "This is a confirm dialog demo.\nClick OK?",
                    });
                    app.extensionManager.toast.add({
                        severity: ok ? "success" : "info",
                        summary: "Dialog result",
                        detail: ok ? "OK pressed" : "Cancelled",
                        life: 2000,
                    });
                });
            },
        });
    },
});
