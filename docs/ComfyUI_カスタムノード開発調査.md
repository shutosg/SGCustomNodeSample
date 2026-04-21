# ComfyUI カスタムノード開発 技術調査まとめ

本資料は、ComfyUI のカスタムノードを開発するために必要な知識を「概要 → 詳細」の順で整理したものです。公式ドキュメント (docs.comfy.org)、公式リポジトリ、関連する GitHub Discussions/Issues をベースにしています。

### 調査時点

| 項目 | 値 |
|---|---|
| 調査日 | 2026-04 |
| ComfyUI (バックエンド) | master 相当 (2026-04 時点) |
| ComfyUI_frontend | v1.42.12 |
| `comfy_api` | `comfy_api.latest` (`STABLE = False`。固定したい場合は `comfy_api.v0_0_3` 等) |

> ⚠ **この資料は陳腐化する可能性があります**: V3 API は実験的段階で API が変わる可能性があり、フロントエンド側も頻繁に更新されています。具体的なコード片・リンクは上記バージョン時点の情報なので、読む時点の最新版と齟齬がある可能性があります。

---

## 目次

1. [全体アーキテクチャ（概要）](#1-全体アーキテクチャ概要)
2. [カスタムノードでできること（能力の俯瞰）](#2-カスタムノードでできること能力の俯瞰)
3. [最小構成のノード (V1 API)](#3-最小構成のノード-v1-api)
4. [`INPUT_TYPES` の詳細](#4-input_types-の詳細)
5. [実行以外に定義できる特殊クラス属性・メソッド（V1）](#5-実行以外に定義できる特殊クラス属性メソッドv1)
6. [V3 スキーマ（新しい公式 API）](#6-v3-スキーマ新しい公式-api)
7. [JavaScript 側拡張 (フロントエンド)](#7-javascript-側拡張-フロントエンド)
8. [サーバ ⇔ クライアント通信](#8-サーバ--クライアント通信)
9. [モデル・パス管理](#9-モデルパス管理)
10. [依存関係とパッケージング](#10-依存関係とパッケージング)
11. [学習の進め方（推奨ルート）](#11-学習の進め方推奨ルート)
12. [注意点 / つまずきやすいポイント](#12-注意点--つまずきやすいポイント)
13. [参考 URL](#参考-url)

---

## 1. 全体アーキテクチャ（概要）

ComfyUI は以下の2層構造で構成されています。

- **バックエンド (Python)**: `aiohttp` ベースの HTTP/WebSocket サーバ。ワークフローグラフの解釈と実行、モデル管理、ノード定義の配信を担当。
- **フロントエンド (TypeScript/Vue 3 + LiteGraph.js)**: キャンバス上のグラフ編集 UI。バックエンドから取得したノード定義を描画。

カスタムノードは、この両側に対して拡張ポイントを差し込むことができます。具体的には、

1. **Python 側でノードクラスを定義** してワークフロー上の計算単位を追加
2. **（任意）JavaScript 側で UI・振る舞いを拡張**（ウィジェット・プレビュー・コンテキストメニューなど）
3. **（任意）カスタム HTTP/WebSocket エンドポイントを追加** してフロント ⇔ バックエンドの独自通信を実現

カスタムノードは `ComfyUI/custom_nodes/<your_node_package>/` というフォルダに配置され、ComfyUI 起動時に自動的に読み込まれます。

---

## 2. カスタムノードでできること（能力の俯瞰）

§1 で示した拡張ポイントを組み合わせることで、以下のような多様なことが実現できます。各項目の具体的な実装は §3 以降で詳しく扱います。

1. **計算処理の追加**: 画像処理・数値演算・外部 API 呼び出し（LLM、翻訳、クラウドアップスケーラ等）
2. **新しい型の定義**: `io.Custom("MY_PIPE")` や文字列型名で独自データを運ぶ「パイプ」型を作り、複数値をまとめて配線する（ComfyUI-Easy-Use の `PIPE_LINE` が好例）
3. **制御フロー**: Lazy Evaluation + ExecutionBlocker で条件分岐、Node Expansion + GraphBuilder でループやマクロ展開
4. **動的 I/O**: `"*"` ワイルドカード + JS の `onConnectionsChange` で、接続に応じて入出力スロットが増減するノード
5. **リッチな UI**:
   - カスタムウィジェット（スライダー、カラーピッカー、プレビュー領域、Vue コンポーネント）
   - ノード上の Canvas 描画、マウス操作ハンドリング
   - トースト・ダイアログ・サイドバーパネル・ボトムパネル・トップバーメニュー
   - 選択ツールボックスへのコマンド追加
6. **双方向通信**:
   - `send_sync` + JS `addEventListener` で実行中の進捗・中間結果をライブ更新
   - `@routes.post(...)` でカスタム HTTP エンドポイントを生やし、独自 REST サービスを追加
7. **永続化の制御**: `IS_CHANGED` によるキャッシュ制御、`onSerialize`/`onConfigure` によるワークフロー JSON への独自データ埋め込み
8. **設定・コマンド**: ComfyUI の Settings ダイアログへの設定追加、キーバインド、コマンドパレット項目の追加
9. **モデル管理連携**: `folder_paths` による統一的なモデル一覧、Manager に対するメタデータ公開

---

## 3. 最小構成のノード (V1 API)

現在でも広く使われている「従来 (Legacy / V1) プロトコル」では、Python クラスに特定のクラス属性・メソッドを持たせるだけでノードとして認識されます。

### 3.1 必須要素

ノードクラスは以下の4つを定義する必要があります。

- `INPUT_TYPES` (classmethod): 入力の型と UI ウィジェットの仕様を返す辞書
- `RETURN_TYPES` (タプル): 出力の型
- `FUNCTION` (文字列): 実行時に呼ばれるメソッド名
- `CATEGORY` (文字列): ノード追加メニュー上のカテゴリ

### 3.2 最小例

```python
class TimesTwo:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "input1": ("INT", {"default": 1, "min": 0, "max": 1000}),
            }
        }

    RETURN_TYPES = ("INT",)
    RETURN_NAMES = ("result",)  # 任意
    FUNCTION = "run"
    CATEGORY = "MyCategory/Basic"

    def run(self, input1):
        return (input1 * 2,)  # 必ずタプルで返す（末尾カンマに注意）
```

### 3.3 パッケージ登録 (`__init__.py`)

```python
from .my_node import TimesTwo

NODE_CLASS_MAPPINGS = {
    "TimesTwo": TimesTwo,                   # 内部ID（ワークフロー JSON に保存される）
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "TimesTwo": "Times Two (x2)",           # UI 表示名
}

# JavaScript 拡張を含める場合
WEB_DIRECTORY = "./web/js"

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]
```

`NODE_CLASS_MAPPINGS` の **キーはワークフロー JSON に永続化されるため、後から変更するとユーザの既存ワークフローが壊れます**。慎重に命名する必要があります。

---

## 4. `INPUT_TYPES` の詳細

### 4.1 3種類の入力カテゴリ

```python
{
    "required": {...},   # 必須入力。未接続ならノードは実行されない
    "optional": {...},   # 任意入力。None で実行され得る
    "hidden":   {...},   # UI に出さず、実行コンテキストから自動注入される
}
```

### 4.2 基本データ型（タプル第1要素）

| 型名 | 意味 |
|---|---|
| `INT` / `FLOAT` / `STRING` / `BOOLEAN` | プリミティブ |
| `IMAGE` | バッチ画像テンソル `[B, H, W, C]` (float 0–1) |
| `MASK` | マスクテンソル `[B, H, W]` |
| `LATENT` | `{"samples": tensor}` の辞書 |
| `MODEL` / `CLIP` / `VAE` / `CONDITIONING` / `CONTROL_NET` | Stable Diffusion 関連オブジェクト |
| `"*"` （後述のトリック付き） | 任意の型を受け取るワイルドカード |
| リスト `["a", "b", "c"]` | ドロップダウン選択肢（COMBO） |

ComfyUI では「画像 1 枚」は常に `[1, H, W, C]` のバッチとして扱われます。

### 4.3 ウィジェットオプション（タプル第2要素）

```python
"seed": ("INT", {
    "default": 0, "min": 0, "max": 0xFFFFFFFFFFFFFFFF,
    "step": 1, "display": "number",  # "number" | "slider"
    "lazy": False,                   # 遅延評価（後述）
    "tooltip": "乱数シード",
}),
"prompt": ("STRING", {
    "default": "", "multiline": True, "dynamicPrompts": True,
}),
"mode": (["fast", "balanced", "quality"], {"default": "balanced"}),
```

### 4.4 `hidden` 入力で取得できるメタ情報

`hidden` に特定のキーワード文字列を指定するだけで、実行時に自動注入されます。

| キー | 内容 |
|---|---|
| `UNIQUE_ID` | グラフ上のノード ID |
| `PROMPT` | 送信されたワークフロー全体 (API フォーマット) |
| `EXTRA_PNGINFO` | PNG に埋め込まれるメタ情報（`workflow` キー含む）|
| `DYNPROMPT` | 動的プロンプト評価済みの情報 |

これらを使うと、実行中のノードが「自分がグラフのどこにいて、どんな入力と繋がっているか」を知ることができます。

---

## 5. 実行以外に定義できる特殊クラス属性・メソッド（V1）

カスタムノードが「ただの関数」にとどまらず多彩な振る舞いを実装できるのは、以下の拡張ポイントがあるためです。

### 5.1 クラス属性フラグ

- `OUTPUT_NODE = True`
  終端ノード扱い。出力が消費されなくても必ず実行される（Save Image 等）
- `OUTPUT_IS_LIST = (True, False, ...)`
  タプル要素ごとに「リストを展開してバッチ処理するか」を制御
- `INPUT_IS_LIST = True`
  入力をリストでまとめて受け取る（バッチをまとめて処理したい場合）
- `DEPRECATED = True` / `EXPERIMENTAL = True`
  UI 上でノードにマークを付ける

### 5.2 `IS_CHANGED` (classmethod)

```python
@classmethod
def IS_CHANGED(cls, image, seed, **kwargs):
    # 同じ値を返す限りキャッシュされる。毎回変えたいなら float("NaN") を返す
    return hash((seed,))
```

実行グラフのキャッシュキーを制御します。**乱数シードやファイル内容のハッシュなど、入力引数だけでは判定できない変化を反映させたい場合に使用**。

### 5.3 `VALIDATE_INPUTS` (classmethod)

```python
@classmethod
def VALIDATE_INPUTS(cls, my_path):
    if not os.path.exists(my_path):
        return f"File not found: {my_path}"
    return True
```

実行前の検証。`True` を返せば OK、文字列を返すとエラーメッセージ。
（注: Primitive ノード経由で繋がれた `required` 入力には `None` が渡ってくる既知の挙動があり、引数側で `None` 考慮が必要なケースがあります。）

### 5.4 `check_lazy_status` と 遅延評価 (Lazy Evaluation)

入力の一部を「評価を遅らせる」ことで、不要なブランチの計算をスキップできます。これは If/Switch のような制御フローや、比率 0/1 の blend で片側のモデルを読まないといった最適化に有効。

```python
@classmethod
def INPUT_TYPES(cls):
    return {"required": {
        "image1": ("IMAGE", {"lazy": True}),
        "image2": ("IMAGE", {"lazy": True}),
        "mask":   ("MASK",),
    }}

def check_lazy_status(self, mask, image1, image2):
    # 未評価の lazy 入力は None で渡ってくる
    needed = []
    if image1 is None and mask.max() != 0.0:
        needed.append("image1")
    if image2 is None and mask.min() != 1.0:
        needed.append("image2")
    return needed  # 必要な入力名のリスト。空なら実行可能
```

関連機能に `comfy_execution.graph.ExecutionBlocker` があり、出力として返すと下流の全ノードの実行がスキップされます（他人作のノードを条件付きで無効化したい時の抜け道）。

### 5.5 ノード拡張 (Node Expansion) — 実行時サブグラフ生成

`execute` 関数から **「もう一段のグラフ」を返して動的に挿入できる** 強力な仕組み。ループや条件分岐を実装する上で中核となる機能です。

```python
def load_and_merge(self, ckpt1, ckpt2, ratio):
    from comfy_execution.graph_utils import GraphBuilder
    graph = GraphBuilder()
    n1 = graph.node("CheckpointLoaderSimple", ckpt_name=ckpt1)
    n2 = graph.node("CheckpointLoaderSimple", ckpt_name=ckpt2)
    mm = graph.node("ModelMergeSimple", model1=n1.out(0), model2=n2.out(0), ratio=ratio)
    return {
        "result": (mm.out(0), n1.out(1), n1.out(2)),  # サブグラフの出力へのリンク
        "expand": graph.finalize(),
    }
```

`result` に入れた値は「サブグラフ内ノードの出力ソケットへのリンク」であり、**即値ではない** 点に注意（「future link」的な位置づけ）。サブグラフ内ノードもキャッシュ対象になります。

---

## 6. V3 スキーマ（新しい公式 API）

本資料調査時点 (2026-04) で推進中の新しいノード定義形式。2025 年頃に初出し、現時点でも API は `STABLE = False` で発展途上。目的は以下の通り。

- **公開 API の明確化と後方互換保証** (`comfy_api.v0_0_2` / `v0_0_3` / `latest`)
- **オブジェクト指向・型付きスキーマ** で IDE 補完が効く
- **async 実行** のネイティブサポート
- **動的入出力** (AutogrowDynamic, MultiType) の正式サポート
- 将来的な **プロセス隔離による依存衝突回避** への布石

### 6.1 V3 の書き方

```python
from comfy_api.latest import ComfyExtension, io, ui

class InvertImage(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="MyPack_InvertImage",
            display_name="Invert Image",
            category="my_pack/image",
            description="色を反転",
            inputs=[
                io.Image.Input("image"),
                io.Int.Input("offset", default=0, min=0, max=255),
                io.Custom("MY_TYPE").Input("custom_in", optional=True),
            ],
            outputs=[io.Image.Output(display_name="inverted")],
            is_output_node=False,
        )

    @classmethod
    async def execute(cls, image, offset) -> io.NodeOutput:
        inverted = 1.0 - image
        # UI プレビューも同時に返せる
        return io.NodeOutput(inverted, ui=ui.PreviewImage(inverted, cls=cls))


class MyExtension(ComfyExtension):
    async def on_load(self) -> None: ...
    async def get_node_list(self) -> list[type[io.ComfyNode]]:
        return [InvertImage]

async def comfy_entrypoint() -> ComfyExtension:
    return MyExtension()
```

### 6.2 V1 との主な違い

| V1 | V3 |
|---|---|
| `INPUT_TYPES` 辞書 / `RETURN_TYPES` タプル | `define_schema()` が `io.Schema` を返す |
| インスタンスメソッドで `FUNCTION` 名を指定 | `classmethod execute`（名前固定、ステートレス推奨）|
| `return (value,)` | `return io.NodeOutput(value, ui=...)` |
| `NODE_CLASS_MAPPINGS` | `ComfyExtension` + `comfy_entrypoint()` |
| 文字列 `"INT"` など | `io.Int`, `io.Image` 等の型クラス |
| 動的入力はハック | `Autogrow`, `MultiType` が正式サポート |

V1 と V3 を併用することは可能ですが、**1 つの custom_nodes パック内で共存させることはできません**（詳細は §12 の「V1/V3 の同一パック共存不可」参照）。既存ノードを V3 に移行する必要はありません。新規開発は V3 が推奨されます。

### 6.3 V3 にまだ存在しない点

- **Web ディレクトリ (JS 拡張) は V3 スキーマ側に統合されておらず**、UI 拡張が必要な場合は引き続き Legacy の `WEB_DIRECTORY` エクスポートが必要です。
- i18n (多言語化) の `nodeDefs.json` 反映が V3 でまだ未対応、などいくつかのエッジケースがあります。

---

## 7. JavaScript 側拡張 (フロントエンド)

### 7.1 有効化手順

1. ノードパッケージ内に `web/js` などのディレクトリを作成
2. `__init__.py` で `WEB_DIRECTORY = "./web/js"` をエクスポート
3. その配下に `.js` を置くとページ読み込み時に自動ロードされる
4. CSS など他のリソースは `extensions/<custom_node_folder>/...` 経由で参照可能

### 7.2 `app.registerExtension` と主要フック

```javascript
import { app } from "../../scripts/app.js";

app.registerExtension({
    name: "MyOrg.MyNode",  // 一意な拡張名

    async init(app) { /* ページロード直後、ノード登録前 */ },
    async setup(app) { /* すべての登録処理が終わってからの最終初期化 */ },

    async addCustomNodeDefs(defs, app) { /* サーバから取得したノード定義に手を入れる */ },
    async getCustomWidgets(app)        { /* カスタムウィジェット型を返す */ },

    async beforeRegisterNodeDef(nodeType, nodeData, app) {
        // 特定ノードクラスの prototype を書き換え（全インスタンスに効く）
        if (nodeData.name !== "MyNode") return;
        const orig = nodeType.prototype.onExecuted;
        nodeType.prototype.onExecuted = function (message) {
            orig?.apply(this, arguments);
            // サーバ側 send_sync からの出力を UI に反映
        };
    },

    async registerCustomNodes(app)     { /* 完全にJSだけで新規ノードを追加 */ },
    async nodeCreated(node)            { /* ノードインスタンス作成直後 */ },
    async loadedGraphNode(node, app)   { /* ワークフローJSON 読込み時 */ },
    async beforeConfigureGraph(...)    { },
    async afterConfigureGraph(...)     { },
});
```

呼び出し順 (ページ読み込み時):
`init → addCustomNodeDefs → getCustomWidgets → beforeRegisterNodeDef (各ノード) → registerCustomNodes → beforeConfigureGraph → nodeCreated → loadedGraphNode → afterConfigureGraph → setup`

### 7.3 ノード個別に書き換えられる主なメソッド（LiteGraph 由来）

`beforeRegisterNodeDef` 内で `nodeType.prototype.XXX` を上書きするのが定型パターンです。

- `onNodeCreated()` — ノード生成時
- `onExecuted(message)` — サーバ側から実行結果 (UI 向けデータ) が届いた時
- `onConnectionsChange(type, index, connected, linkInfo)` — 入出力接続の変更時（動的入力ノードの要）
- `onDrawForeground(ctx)` / `onDrawBackground(ctx)` — Canvas 上に独自描画
- `onMouseDown`, `onMouseMove`, `getExtraMenuOptions(_, options)` — UI インタラクション
- `onSerialize(o)` / `onConfigure(o)` — 保存/復元時のカスタムデータ

**注意**: prototype のハイジャックは他のカスタムノードと衝突しうるため、公式 API (Context Menu API, Widget API 等) が提供されているケースではそちらを使うことが推奨されています。

### 7.4 ComfyUI フロントエンド公式 API (近年追加)

`@comfyorg/comfyui-frontend-types` で型付きで利用可能。`app.extensionManager` 経由で以下が公開されています。

- `settings.get/set(id)` と 設定項目登録 (`settings: [...]`)
- `toast.add({severity, summary, detail, life})` / `toast.addAlert(...)`
- `dialog.prompt/confirm/alert` （Electron デスクトップ版でも動く代替）
- `registerSidebarTab`, `bottomPanelTabs`, `aboutPageBadges`, `menuCommands`
- `commands` + `keybindings` の登録
- `getSelectionToolboxCommands` で選択中ノードに対するツールバー追加

### 7.5 ウィジェット追加

`ComfyWidgets` (`/scripts/widgets.js`) や自前で `node.addWidget("text"|"number"|"combo"|"toggle", name, value, callback, options)` を呼ぶことで UI 要素を追加できます。プレビュー画像などリッチな UI は DOM 要素をキャンバス上に重ねる `addDOMWidget` パターンが使われます（`onDrawForeground` で位置を追従させる）。

---

## 8. サーバ ⇔ クライアント通信

### 8.1 Python → JS（実行中メッセージ送信）

```python
from server import PromptServer
PromptServer.instance.send_sync(
    "my_ext.progress",           # 任意のイベント名
    {"node_id": unique_id, "value": 0.4},
)
```

JS 側:

```javascript
app.api.addEventListener("my_ext.progress", (event) => {
    console.log(event.detail);
});
```

### 8.2 `return {"ui": {...}, "result": (...)}` パターン

ノードの `execute` 関数が辞書を返すと、`ui` キーに入れたデータは WebSocket 経由で `onExecuted` に届きます（プレビュー画像、テキスト出力など）。V3 では `io.NodeOutput(..., ui=ui.PreviewImage(...))` が推奨。

### 8.3 カスタム HTTP エンドポイント

`PromptServer.instance.routes` が `aiohttp` のルーターなので、自由にエンドポイントを生やせます。

```python
from server import PromptServer
from aiohttp import web

routes = PromptServer.instance.routes

@routes.get("/my_ext/models")
async def list_models(request):
    return web.json_response({"models": [...]})

@routes.post("/my_ext/action")
async def do_action(request):
    data = await request.json()
    ...
    return web.json_response({"ok": True})
```

JS からは `api.fetchApi('/my_ext/models')` でアクセスします。なお、このパターンは API-only モードでは一部機能しない点に注意してください。

> ⚠ **セキュリティ注意**
>
> カスタムエンドポイントは ComfyUI サーバが bind しているインタフェースに対して露出します。**LAN / リモートから到達可能な状況では、認証なしで危険な処理 (ファイル書込み、シェル実行、任意 eval、パス指定付きのファイル読み出し等) を載せてはいけません**。Snyk の公開事例のように、ComfyUI のカスタムノード経由で RCE (リモートコード実行) が成立した CVE が過去に複数存在します。
>
> 実装指針:
> - 受け取ったパス/コマンド/SQL を**必ず検証**し、サーバのファイルシステムや外部リソースに渡さない
> - ローカル専用機能でも、リモート公開時のリスクを評価する
> - ワークフロー JSON 経由で任意コードが実行されない設計にする (`eval`/`exec`/`pickle.load` 等を入力に使わない)
> - 参考: https://snyk.io/articles/hacking-comfyui-through-custom-nodes/

### 8.4 ComfyUI 自体の既存 REST/WebSocket API

カスタムノードとは別に、ComfyUI 本体がワークフロー実行を外部制御するための API を公開しています。

- `POST /prompt` — ワークフロー投入
- `GET /object_info` — 全ノード定義 (`INPUT_TYPES` をシリアライズしたもの) を取得
- `GET /history/<prompt_id>` — 実行履歴と結果ファイル
- `WS /ws?clientId=...` — 進捗・ステータス・実行中ノード通知
- `POST /queue` / `POST /interrupt` / `POST /free` — 制御系

カスタムノードが自身で外部サービスと連携するとき、これらをラップする形も取れます。

---

## 9. モデル・パス管理

- `folder_paths` モジュール (ComfyUI 組み込み) を使うと、`checkpoints`, `loras`, `vae`, `embeddings` などの既知フォルダを `folder_paths.get_filename_list("checkpoints")` で一覧取得でき、`folder_paths.get_full_path("checkpoints", name)` で絶対パスに解決できます。
- これにより `"ckpt_name": (folder_paths.get_filename_list("checkpoints"),)` のような **フォルダ連動のドロップダウン入力** を実装できます。
- 新しいモデル種別が必要な場合は `folder_paths.folder_names_and_paths` に登録することで同じ UI 規約を流用できます。

---

## 10. 依存関係とパッケージング

### 10.1 ディレクトリ構成（推奨）

```
ComfyUI/custom_nodes/my_pack/
├── __init__.py            # NODE_CLASS_MAPPINGS など
├── requirements.txt       # pip 依存
├── pyproject.toml         # Registry 公開用メタデータ (任意)
├── nodes/                 # ノード実装
│   └── my_node.py
└── web/
    └── js/
        └── my_node.js     # WEB_DIRECTORY = "./web/js"
```

### 10.2 公式スキャフォールド

`comfy node scaffold` コマンド (ComfyUI CLI) で上記構造のひな型が生成できます。

### 10.3 配布

- **ComfyUI-Manager** (現 Comfy Org 公式) 経由で `custom-node-list.json` に登録するのがデファクト。
- **ComfyUI Registry** (`pyproject.toml` の `[tool.comfy]` セクションで `PublisherId` などを指定) で pip 的に公開できる。
  - 公開手順 / API トークン取得: https://docs.comfy.org/registry/publishing
  - `comfy-cli` のインストール: https://docs.comfy.org/comfy-cli/getting-started
- ユーザは `custom_nodes` 配下に git clone または Manager 経由でインストールする。

---

## 11. 学習の進め方（推奨ルート）

1. **最小の V1 ノードを1本書く** — `__init__.py` と `NODE_CLASS_MAPPINGS` の仕組みを体で覚える
2. **UI ウィジェット付きのノードに拡張** — `INPUT_TYPES` の各種オプションと `IS_CHANGED` を試す
3. **JS 拡張を1つ追加** — `WEB_DIRECTORY` と `beforeRegisterNodeDef` での prototype 書き換え、`onExecuted` での UI 反映
4. **サーバ ⇔ クライアント通信** — `send_sync` と `@routes.post` で簡単な双方向やり取り
5. **制御フロー/動的 I/O** — Lazy Evaluation → Node Expansion (GraphBuilder) → ワイルドカード型 + `onConnectionsChange`
6. **V3 スキーマへの移行** — `io.ComfyNode` + `ComfyExtension` + `comfy_entrypoint` で書き直し、async 実行と `ui.Preview*` ヘルパを利用
7. **配布** — `pyproject.toml` を書き、Manager / Registry 経由で公開

---

## 12. 注意点 / つまずきやすいポイント

- **戻り値は必ずタプル**。`return (result,)` の末尾カンマを忘れると単一要素として解釈されません（V1）。
- **`NODE_CLASS_MAPPINGS` のキーは不変資産**。変更はユーザのワークフロー破壊に直結します。
- **バージョン互換性**: ComfyUI 本体・フロントエンド・他ノードのアップデートで prototype ハイジャックが壊れることがあるため、公式 API が用意されている機能はそちらを優先。
- **セキュリティ**: `@routes.post` や `eval` 系の処理はリモート攻撃面になります。認証なしエンドポイントで危険な処理を実行しない、ワークフロー JSON 経由の任意コード実行を許さない設計が必須（公開された CVE 事例あり）。
- **JS の数値精度**: JavaScript の `Number` は 53bit 精度しかないため、ノード間で 64bit 相当の seed を扱う際などに注意。
- **V3 ではインスタンス状態を持たない**こと（`execute` が classmethod でステートレス）を守ると、将来のプロセス隔離やキャッシュ周りで不具合を避けられます。

### V1/V3 の同一パック共存不可

ComfyUI のカスタムノード読込ロジック [`nodes.py`](https://github.com/comfyanonymous/ComfyUI/blob/master/nodes.py) は、1 つの custom_nodes パックに対して以下の順で判定し、**V1 が見つかった時点で `return True` して V3 は評価されません**:

```python
if hasattr(module, "NODE_CLASS_MAPPINGS"):
    # V1 として登録
    ...
    return True
elif hasattr(module, "comfy_entrypoint"):
    # V3 として登録
    ...
```

つまり同じパックの `__init__.py` で `NODE_CLASS_MAPPINGS` と `comfy_entrypoint` を両方公開しても、**V3 側は無視されます**。V1 と V3 のノードを両方提供したい場合は、**`custom_nodes/` 配下に別の symlink (別パック) として登録**する必要があります。

### 「Add Node」メニューの並び順は非決定的

右クリックで出てくるノード追加メニューの **並び順はコントロールできません**。内部キー名や表示名のアルファベット順等に基づいたソートは存在しません:

- LiteGraph 側の `getNodeTypesInCategory` は `registered_node_types` を**挿入順のまま返却**（ソートなし）
  - 参照: [`LiteGraphGlobal.ts`](https://github.com/Comfy-Org/ComfyUI_frontend/blob/master/src/lib/litegraph/src/LiteGraphGlobal.ts)
- ComfyUI_frontend は登録を [`Promise.all(defs.map(registerNodeDef))` で並列発火](https://github.com/Comfy-Org/ComfyUI_frontend/blob/master/src/scripts/app.ts) するため、`LiteGraph.registerNodeType` の呼ばれる順序はマイクロタスク・スケジューリング次第で **非決定的**
- 各 `registerNodeDef` は `await extensionService.invokeExtensionsAsync('beforeRegisterNodeDef', ...)` を挟むため、JS 拡張の有無でさらに順序が揺れる

よって「番号プレフィックスをキーに付ける」「表示名を `01 foo` / `02 bar` にする」等は**並び順制御には効きません**。ユーザ向けには以下を検討:

- **ノード検索 (ダブルクリックや Shift+Space)** を使う前提にする (こちらは別経路でアルファベット順)
- 複数サンプル/ノードを 1 パックに同梱するときは視認性重視で `CATEGORY` をサブカテゴリ分けする (`my_pack/01_basic/` 等)

### DOM ウィジェット内で `setDirtyCanvas(true, true)` を連続発火させない

`<input type="color">` などのドラッグ中に連続発火する `oninput` イベントの中で、LiteGraph 全体を再描画する `node.setDirtyCanvas(true, true)` を呼び出すと、ノード数が多いワークフローで **FPS が著しく低下**します (第2引数 `true` でキャンバス背景 + 全ノードの再描画が発生するため)。

```javascript
picker.oninput = () => {
    colorWidget.value = picker.value;
    // NG: ここで setDirtyCanvas(true, true) を呼ぶとドラッグ中に毎フレーム全体再描画
    // DOM 要素 (picker, preview 等) はブラウザが自動再ペイントするので、
    // LiteGraph 側の再描画はほぼ常に不要。
};
```

discreted イベント (ボタンクリック等、1回発火) では `setDirtyCanvas` を呼んでも問題になりませんが、連続発火イベントでは避けるのが鉄則です。

### V3 の実際の import パス

本資料調査時点 (2026-04) で動作確認できた V3 の import は以下:

```python
from comfy_api.latest import ComfyExtension, io, ui
```

`comfy_api.latest` は `STABLE = False` と明示されており、将来の変更に追従が必要です。長期的に安定させたい場合はバージョン固定版 (`comfy_api.v0_0_3` 等) を使うのがよいでしょう。

---

## 参考 URL

- ComfyUI 公式ドキュメント (カスタムノード): https://docs.comfy.org/custom-nodes/walkthrough
- JS 拡張概要: https://docs.comfy.org/custom-nodes/js/javascript_overview
- JS フック一覧: https://docs.comfy.org/custom-nodes/js/javascript_hooks
- Lazy Evaluation: https://docs.comfy.org/custom-nodes/backend/lazy_evaluation
- Node Expansion: https://docs.comfy.org/custom-nodes/backend/expansion
- カスタムルート: https://docs.comfy.org/development/comfyui-server/comms_routes
- V3 マイグレーション: https://docs.comfy.org/custom-nodes/v3_migration
- ComfyUI フロントエンド (GitHub): https://github.com/Comfy-Org/ComfyUI_frontend
- React 拡張テンプレート: https://github.com/Comfy-Org/ComfyUI-React-Extension-Template
- セキュリティ観点 (Snyk): https://snyk.io/articles/hacking-comfyui-through-custom-nodes/
