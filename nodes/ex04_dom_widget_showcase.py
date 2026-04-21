"""04 DOMWidgetShowcase — DOMベースのカスタムウィジェット

このサンプルで学ぶこと:
- ComfyUI 標準ウィジェット (INT/FLOAT/STRING/BOOLEAN/COMBO) にない UI を
  JS 側で HTML 要素を貼り付けることで実現する
- Python 側の型は STRING のまま、UI のみ JS で差し替える「UI と値の分離」設計
- VALIDATE_INPUTS は JS 側 UI に関係なく動作することの確認

このノード自体は「指定色・指定サイズの単色画像を出す」だけの単純なもの。
ウィジェット差し替えのデモ台として機能する。

対応する JS 側の実装: web/ex04_dom_widget_showcase.js
"""
import re

import numpy as np
import torch


_HEX_RE = re.compile(r"^#([0-9A-Fa-f]{6})$")


def _hex_to_rgb01(hex_str: str) -> np.ndarray:
    m = _HEX_RE.match(hex_str)
    v = m.group(1) if m else "808080"
    return np.array(
        [int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)],
        dtype=np.float32,
    ) / 255.0


class SolidColorImage:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                # 型は STRING のまま。UI は JS 側で <input type="color"> に差し替える。
                "color": ("STRING", {"default": "#FFAA00", "tooltip": "hex #RRGGBB"}),
                "width": ("INT", {
                    "default": 512, "min": 64, "max": 2048, "step": 8,
                    "display": "slider",
                }),
                "height": ("INT", {
                    "default": 512, "min": 64, "max": 2048, "step": 8,
                    "display": "slider",
                }),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "generate"
    CATEGORY = "🔰SGSampleNode🔰"

    @classmethod
    def VALIDATE_INPUTS(cls, color, **kwargs):
        if not _HEX_RE.match(color):
            return f"color が不正な hex: {color!r} (例: #FFAA00)"
        return True

    def generate(self, color, width, height):
        rgb = _hex_to_rgb01(color)
        img = np.broadcast_to(rgb, (height, width, 3)).astype(np.float32).copy()
        # ComfyUI の IMAGE 形式: [B, H, W, C] float32 0..1
        tensor = torch.from_numpy(img).unsqueeze(0)
        return (tensor,)


NODE_CLASS_MAPPINGS = {
    "SG_SolidColorImage": SolidColorImage,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "SG_SolidColorImage": "04 Solid Color Image",
}
