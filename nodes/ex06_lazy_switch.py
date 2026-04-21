"""06 LazySwitch — 遅延評価とワイルドカード

このサンプルで学ぶこと:
- "*" ワイルドカード型の実装 (AnyType トリック)
- lazy=True 入力と check_lazy_status() による必要入力の動的申告
- comfy_execution.graph.ExecutionBlocker による「下流の実行スキップ」
- Lazy Evaluation (上流スキップ) と ExecutionBlocker (下流スキップ) の違い

3つのノードを提供:
  - SG_LazySwitch:    Lazy 入力で「選ばれなかった側の上流」を評価せずに済ませる
  - SG_BlockerRouter: ExecutionBlocker で「選ばれなかった側の下流」の実行をスキップ
  - SG_HeavyDummy:    1秒スリープするダミー画像生成 (どちらが実行されたかログで観察)
"""
import time

import torch


class AnyType(str):
    """型比較で常に一致する文字列サブクラス。
    ComfyUI のワイルドカード ("*") 相当を実現するためのトリック。
    __ne__ を常に False にすることで、どの型とも型不一致エラーが出なくなる。
    """
    def __ne__(self, other):
        return False


any_type = AnyType("*")


class LazySwitch:
    """select で指定した側の入力だけを評価して返す。
    lazy=True により、未選択側の上流ノードは実行されない。
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "select": ("INT", {"default": 0, "min": 0, "max": 1}),
                "input_0": (any_type, {"lazy": True}),
                "input_1": (any_type, {"lazy": True}),
            }
        }

    RETURN_TYPES = (any_type,)
    RETURN_NAMES = ("out",)
    FUNCTION = "pick"
    CATEGORY = "🔰SGSampleNode🔰"

    # 注: check_lazy_status はインスタンスメソッド (classmethod ではない)
    def check_lazy_status(self, select, input_0=None, input_1=None):
        # 未評価の lazy 入力は None で渡ってくる。
        # 必要な入力名のリストを返す (空なら execute 可能の合図)。
        # このメソッドは複数回呼ばれる可能性がある (段階的評価のため)。
        needed = []
        if select == 0 and input_0 is None:
            needed.append("input_0")
        if select == 1 and input_1 is None:
            needed.append("input_1")
        return needed

    def pick(self, select, input_0=None, input_1=None):
        chosen = input_0 if select == 0 else input_1
        print(f"[LazySwitch] select={select} -> out = input_{select}")
        return (chosen,)


class BlockerRouter:
    """入力を選択された側の出力へ流し、もう片方には ExecutionBlocker を返す。

    LazySwitch が「上流ノードの実行をスキップ」するのに対し、
    こちらは「下流ノードの実行をスキップ」する。

    典型的な使い方: 1つの値を 2系統の重い後処理チェーンのどちらかだけに流したい時。
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "value": (any_type,),
                "select": ("INT", {"default": 0, "min": 0, "max": 1}),
            }
        }

    RETURN_TYPES = (any_type, any_type)
    RETURN_NAMES = ("out_0", "out_1")
    FUNCTION = "route"
    CATEGORY = "🔰SGSampleNode🔰"

    def route(self, value, select):
        # ExecutionBlocker は出力として返すと、その出力を受け取る下流ノードと
        # さらにその先がすべて実行スキップされる。
        from comfy_execution.graph import ExecutionBlocker
        blocker = ExecutionBlocker(None)
        print(f"[BlockerRouter] select={select} -> out_{select}=value, out_{1 - select}=BLOCKED")
        return (value, blocker) if select == 0 else (blocker, value)


class HeavyDummy:
    """検証用の重いダミーノード。1秒スリープして単色画像を返す。
    LazySwitch / BlockerRouter の上流 or 下流に繋いで
    「実行されたかどうか」をコンソールで観察するための道具。
    """
    _COLORS = {
        "red":   (1.0, 0.2, 0.2),
        "green": (0.2, 1.0, 0.2),
        "blue":  (0.2, 0.2, 1.0),
    }

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "label": ("STRING", {"default": "A"}),
                "color": (list(cls._COLORS.keys()), {"default": "red"}),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "generate"
    CATEGORY = "🔰SGSampleNode🔰"

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        # 毎回 NaN で再実行させる (スキップされた/されてないを観察しやすく)
        return float("NaN")

    def generate(self, label, color):
        print(f"[HeavyDummy] {label}/{color} executed (sleeping 1s)")
        time.sleep(1.0)
        rgb = torch.tensor(self._COLORS[color], dtype=torch.float32)
        img = rgb.view(1, 1, 1, 3).expand(1, 64, 64, 3).contiguous()
        return (img,)


NODE_CLASS_MAPPINGS = {
    "SG_LazySwitch": LazySwitch,
    "SG_BlockerRouter": BlockerRouter,
    "SG_HeavyDummy": HeavyDummy,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "SG_LazySwitch": "06 Lazy Switch",
    "SG_BlockerRouter": "06 Blocker Router",
    "SG_HeavyDummy": "06 Heavy Dummy (1s)",
}
