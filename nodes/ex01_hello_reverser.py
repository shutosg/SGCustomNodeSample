"""01 HelloReverser — 最小 V1 ノード

このサンプルで学ぶこと:
- ComfyUI が認識する最小のノード定義（V1 API）
- 必須4要素: INPUT_TYPES / RETURN_TYPES / FUNCTION / CATEGORY
- NODE_CLASS_MAPPINGS / NODE_DISPLAY_NAME_MAPPINGS による登録
- 戻り値は必ずタプルで返す
  RETURN_TYPES がタプル (出力ソケットを複数持てるため) なので、
  実行関数の戻り値もそれに対応するタプルである必要がある。
  出力が1つでも (value,) と末尾カンマを付けないと、
  ComfyUI 側が「iterable な単一値」として分解しようとしてエラーになる。
"""


class HelloReverser:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"default": "Hello, ComfyUI!"}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("reversed_text",)
    FUNCTION = "run"
    CATEGORY = "🔰SGSampleNode🔰"

    def run(self, text: str):
        # RETURN_TYPES = ("STRING",) と対になるタプルで返す。
        # 末尾カンマを忘れて return (text[::-1]) と書くと、これは単なる
        # 括弧付きの文字列 (= str) として評価されるためタプルにならない点に注意。
        return (text[::-1],)


NODE_CLASS_MAPPINGS = {
    # キーはワークフロー JSON に永続化されるため、衝突回避のためプレフィックス(SG_)を付ける
    "SG_HelloReverser": HelloReverser,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "SG_HelloReverser": "01 Hello Reverser",
}
