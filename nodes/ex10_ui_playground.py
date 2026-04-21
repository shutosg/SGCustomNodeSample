"""10 UIPlayground — フロントエンド UI 拡張の網羅 (Bonus)

ComfyUI 本体の設定 / コマンド / キーバインド / サイドバー / トップメニュー /
ボトムパネル / About バッジ / トースト / ダイアログ等の拡張ポイントを、
JS 側 (web/ex10_ui_playground.js) で一括デモする。

このファイルでは「ノードを配置するとこの拡張が追加している UI 機能一覧が
ノード上に表示される」ヘルプノード `PlaygroundHelp` を定義する。
ノード自体は何も処理しない (OUTPUT_NODE=True + 空の処理)。
"""


class PlaygroundHelp:
    """10 UIPlayground が追加する UI 機能のリファレンスカード。
    ノードを配置した瞬間に JS 側が機能一覧をカード形式で描画する。
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {}}

    RETURN_TYPES = ()
    RETURN_NAMES = ()
    FUNCTION = "noop"
    CATEGORY = "🔰SGSampleNode🔰"
    OUTPUT_NODE = True  # 出力が無くても実行できるように

    def noop(self):
        return ()


NODE_CLASS_MAPPINGS = {
    "SG_PlaygroundHelp": PlaygroundHelp,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "SG_PlaygroundHelp": "10 Playground Help",
}
