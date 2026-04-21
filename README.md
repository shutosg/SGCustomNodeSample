# SGCustomNodeSample

ComfyUI カスタムノード開発の学習用サンプル集。

![image](docs/images/ss_01.png)

## 開発環境セットアップ

本リポジトリは ComfyUI の `custom_nodes/` 配下に直接クローンするのではなく、**任意の場所に clone したリポジトリへのシンボリックリンクを `custom_nodes/` に貼る**開発スタイルを採用する。これにより、

- 動作確認のたびに `custom_nodes/` 配下で `git pull` する必要がない
- 動作確認のためにコミットする必要がない（保存 → ComfyUI 再起動で即反映）
- リポジトリの実体は git 管理しやすい場所（例: `D:\Develop\git\`）に置いたまま開発できる

### 1. リポジトリのクローン

任意の開発用フォルダに clone する。
開発用フォルダが `D:\Develop\git\` であれば以下のように。

```bash
cd D:\Develop\git\
git clone https://github.com/shutosg/SGCustomNodeSample.git
```

### 2. ComfyUI の `custom_nodes/` にシンボリックリンクを作成

リポジトリ本体は clone した場所に置いたまま、ComfyUI からはリンク経由で参照させる。

```plain
D:\Develop\git\SGCustomNodeSample\      ← リポジトリ実体（git 管理対象）
  ├── .git\
  ├── __init__.py
  ├── nodes\
  └── ...

<ComfyUI>\custom_nodes\SGCustomNodeSample  →  D:\Develop\git\SGCustomNodeSample  (symlink)
```

ComfyUI は `custom_nodes/` 配下のディレクトリをスキャンして `NODE_CLASS_MAPPINGS` を読み込むだけなので、中身がシンボリックリンクでも通常ディレクトリと区別されない。

#### Windows (PowerShell, 管理者権限または開発者モード)

```powershell
New-Item -ItemType SymbolicLink `
  -Path "<ComfyUIのパス>\custom_nodes\SGCustomNodeSample" `
  -Target "D:\Develop\git\SGCustomNodeSample"
```

#### Windows (cmd)

```cmd
mklink /D "<ComfyUIのパス>\custom_nodes\SGCustomNodeSample" "D:\Develop\git\SGCustomNodeSample"
```

#### Linux / macOS

```bash
ln -s ~/projects/SGCustomNodeSample /path/to/ComfyUI/custom_nodes/SGCustomNodeSample
```

### 3. (任意) V3 サンプルのセットアップ

本リポジトリの `v3_sample/` 以下に V3 API のサンプル (09 V3PatternGen 他) が独立パックとして配置されている。

V3 サンプルが必要な場合は、**別の symlink として** ComfyUI の `custom_nodes/` に追加する:

```powershell
# PowerShell (管理者 or 開発者モード)
New-Item -ItemType SymbolicLink `
  -Path "<ComfyUIのパス>\custom_nodes\SGCustomNodeSample_v3" `
  -Target "D:\Develop\git\SGCustomNodeSample\v3_sample"
```

```cmd
mklink /D "<ComfyUIのパス>\custom_nodes\SGCustomNodeSample_v3" "D:\Develop\git\SGCustomNodeSample\v3_sample"
```

> **なぜ別パックなのか**: ComfyUI の [`nodes.py`](https://github.com/comfyanonymous/ComfyUI/blob/master/nodes.py) は 1 つのパックに対して V1 (`NODE_CLASS_MAPPINGS`) か V3 (`comfy_entrypoint`) の**どちらか一方しか読み込まない**（`if V1: return elif V3:` の構造）。したがって V1 サンプルと V3 サンプルを同一パックで共存させるのは不可能で、V3 を使うには独立 symlink が必要。

V3 API 未対応の ComfyUI バージョンでは `v3_sample` は静かに無効化される（import に失敗しても既存の V1 パックには影響しない）。

### 4. 動作確認

ComfyUI を起動し、ノード追加メニューから本パッケージのカテゴリが表示されることを確認する。

---

## 開発ワークフロー

1. リポジトリ実体でコードを編集
2. ComfyUI を再起動（またはホットリロード拡張で反映）
3. ブラウザでワークフローを再実行して動作確認
4. 良ければ commit / push

## 運用上の注意

- **ComfyUI-Manager での更新操作をしないこと**: Manager 経由で「このノードを更新」を押すとシンボリックリンク先（= 開発中のリポジトリ）に対して `git pull` が走り、ローカル変更と競合することがある。開発中のノードは Manager の管理対象外（未公開）のままにしておくのが無難。
- **`.gitignore`**: ComfyUI が生成するキャッシュ類（`__pycache__/` など）が実体ディレクトリに書き込まれる。本リポジトリの `.gitignore` はこれを想定して設定済み。

---

## ノード開発の規約

### CATEGORY

このリポジトリに追加するすべてのカスタムノードは、`CATEGORY` を以下に統一する。

```python
CATEGORY = "🔰SGSampleNode🔰"
```

- ComfyUI のノード追加メニュー上で本サンプル集が1つのグループにまとまる
- 絵文字を前後に挟むことでメニュー内での視認性を高める意図

### NODE_CLASS_MAPPINGS のキー

ワークフロー JSON に永続化される識別子。衝突回避のため `SG_` プレフィックスを付ける（例: `SG_HelloReverser`）。**一度公開した後の改名はユーザの既存ワークフローを壊すため厳禁。**

> 補足: ComfyUI の「Add Node」コンテキストメニューの並び順は LiteGraph 側でソートされておらず、ComfyUI_frontend が `Promise.all` で[ノード登録を並列発火する](https://github.com/Comfy-Org/ComfyUI_frontend/blob/v1.42.12/src/scripts/app.ts#L1056-L1060)都合で**非決定的**になる。内部キーや表示名をどう命名しても右クリックメニューの並びは制御できないので、番号プレフィックス等による順序制御は行わない。

### ファイル配置

- ノード実装: `nodes/exNN_<name>.py`
- JS 拡張（必要なもののみ）: `web/exNN_<name>.js`
- 新しいモジュールは `nodes/__init__.py` の `_MODULES` リストに追記する

---

## ディレクトリ構成

```
SGCustomNodeSample/
├── __init__.py            # V1 パックのエントリ (各 ex*.py の NODE_CLASS_MAPPINGS を集約)
├── docs/                  # 設計書・調査資料
├── nodes/                 # サンプルノード実装 (01-08, 10)
├── web/                   # JS 拡張
└── v3_sample/             # V3 API サンプル (09) — 別 symlink で独立パック化する
    └── __init__.py        # comfy_entrypoint を公開
```

サンプルの詳細は `docs/` を参照。
