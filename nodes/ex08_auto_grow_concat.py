"""08 AutoGrowConcat — 動的I/Oと接続変更フック

このサンプルで学ぶこと:
- "*" ワイルドカード型で任意の型を受け取る入力
- 可変長入力: INPUT_TYPES に input_1 しか定義せず、実行時は **kwargs で受け取る
- JS 側で接続状況に応じて入力スロットを増減させるパターン
- onConnectionsChange フックの使い方と無限ループ回避
- 末尾に常に 1 つ空きスロットを保つ UI 規約

対応する JS 側の実装: web/ex08_auto_grow_concat.js
"""


class AnyType(str):
    def __ne__(self, other):
        return False


any_type = AnyType("*")


class AutoGrowConcat:
    @classmethod
    def INPUT_TYPES(cls):
        # input_1 しか宣言しない。input_2, input_3, ... は JS 側が動的に追加する。
        # 実行時は execute が **kwargs で追加スロットを受け取る。
        return {
            "required": {
                "separator": ("STRING", {"default": " | "}),
                "input_1": (any_type,),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("joined",)
    FUNCTION = "concat"
    CATEGORY = "🔰SGSampleNode🔰"

    def concat(self, separator, **kwargs):
        # input_N のキーだけを抽出し、末尾番号の昇順に並べて連結する
        input_keys = [k for k in kwargs if k.startswith("input_")]
        input_keys.sort(key=lambda k: int(k.split("_")[1]))

        items = []
        for k in input_keys:
            v = kwargs[k]
            if v is None:
                continue
            items.append(str(v))
        return (separator.join(items),)


NODE_CLASS_MAPPINGS = {
    "SG_AutoGrowConcat": AutoGrowConcat,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "SG_AutoGrowConcat": "08 Auto Grow Concat",
}
