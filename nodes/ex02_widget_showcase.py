"""02 WidgetShowcase — ウィジェット型と検証フックの網羅

このサンプルで学ぶこと:
- INPUT_TYPES のカテゴリ: required / optional / hidden
- 基本型: INT / FLOAT / STRING(multiline) / BOOLEAN / COMBO
- ウィジェットオプション: default / min / max / step / display(slider|number) / tooltip
- hidden 入力で UNIQUE_ID / PROMPT を受け取る
- IS_CHANGED によるキャッシュ制御
- VALIDATE_INPUTS による事前検証
- RETURN_NAMES と複数出力
"""
import hashlib
import re

import numpy as np
import torch


_HEX_COLOR_RE = re.compile(r"^#([0-9A-Fa-f]{6})$")
_TILE = 32  # stripes/checker のタイルサイズ(px)


def _hex_to_rgb01(hex_str: str) -> np.ndarray:
    m = _HEX_COLOR_RE.match(hex_str)
    v = m.group(1) if m else "808080"
    return np.array(
        [int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)],
        dtype=np.float32,
    ) / 255.0


def _apply_saturation(rgb: np.ndarray, saturation: float) -> np.ndarray:
    gray = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2])[..., None]
    return gray + (rgb - gray) * saturation


def _make_pattern(width, height, pattern, color_a, color_b, saturation, seed):
    a = _hex_to_rgb01(color_a)
    b = _hex_to_rgb01(color_b)

    if pattern == "stripes":
        xs = np.arange(width)
        mask = ((xs // _TILE) % 2).astype(np.float32)[None, :, None]
        img = np.where(mask > 0.5, a, b)
        img = np.broadcast_to(img, (height, width, 3)).copy()
    elif pattern == "checker":
        xs = (np.arange(width) // _TILE) % 2
        ys = (np.arange(height) // _TILE) % 2
        mask = (xs[None, :] ^ ys[:, None]).astype(np.float32)[..., None]
        img = np.where(mask > 0.5, a, b)
    elif pattern == "gradient":
        t = np.linspace(0.0, 1.0, width, dtype=np.float32)[None, :, None]
        img = a * (1.0 - t) + b * t
        img = np.broadcast_to(img, (height, width, 3)).copy()
    else:  # noise
        rng = np.random.default_rng(seed)
        n = rng.random((height, width, 1), dtype=np.float32)
        img = a * (1.0 - n) + b * n

    return _apply_saturation(img, saturation).clip(0.0, 1.0).astype(np.float32)


class WidgetShowcase:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "width": ("INT", {
                    "default": 512, "min": 64, "max": 2048, "step": 8,
                    "display": "slider", "tooltip": "出力画像の幅 (px)",
                }),
                "height": ("INT", {
                    "default": 512, "min": 64, "max": 2048, "step": 8,
                    "display": "slider", "tooltip": "出力画像の高さ (px)",
                }),
                "pattern": (["stripes", "checker", "gradient", "noise"], {
                    "default": "stripes", "tooltip": "COMBO: リストそのものを第1要素に渡す",
                }),
                "color_a": ("STRING", {"default": "#FF3366", "tooltip": "hex カラー #RRGGBB"}),
                "color_b": ("STRING", {"default": "#3366FF"}),
                "saturation": ("FLOAT", {
                    "default": 1.0, "min": 0.0, "max": 1.0, "step": 0.01,
                    "display": "slider",
                }),
                "randomize": ("BOOLEAN", {
                    "default": False, "tooltip": "True なら IS_CHANGED が NaN を返し毎回再実行される",
                }),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xFFFFFFFFFFFFFFFF}),
                "caption_template": ("STRING", {
                    "default": "pattern={pattern} size={w}x{h}",
                    "multiline": True,
                    "dynamicPrompts": False,
                    "tooltip": "{pattern} {w} {h} が置換される",
                }),
            },
            "optional": {
                "override_title": ("STRING", {"default": ""}),
            },
            "hidden": {
                # hidden 入力は特定の文字列キーを値として持つ辞書形式で指定する
                "unique_id": "UNIQUE_ID",
                "workflow_prompt": "PROMPT",
            },
        }

    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("image", "caption")
    FUNCTION = "generate"
    CATEGORY = "🔰SGSampleNode🔰"

    @classmethod
    def IS_CHANGED(cls, randomize, seed, **kwargs):
        # 同じ値を返す限りノードの出力はキャッシュされる。
        # randomize=True の時は毎回 NaN を返して強制再実行させる。
        if randomize:
            return float("NaN")
        key = (seed,) + tuple(sorted((k, repr(v)) for k, v in kwargs.items()))
        return hashlib.sha1(repr(key).encode()).hexdigest()

    @classmethod
    def VALIDATE_INPUTS(cls, width, height, color_a, color_b, **kwargs):
        # True を返せば OK。文字列を返すと UI にエラーメッセージが表示される。
        if width * height > 16_000_000:
            return f"画像が大きすぎます: {width}x{height} > 16M px"
        if not _HEX_COLOR_RE.match(color_a):
            return f"color_a が不正: {color_a!r} (例: #FF0000)"
        if not _HEX_COLOR_RE.match(color_b):
            return f"color_b が不正: {color_b!r} (例: #0000FF)"
        return True

    def generate(
        self, width, height, pattern, color_a, color_b, saturation,
        randomize, seed, caption_template,
        override_title="", unique_id=None, workflow_prompt=None,
    ):
        img = _make_pattern(width, height, pattern, color_a, color_b, saturation, seed)
        # ComfyUI の IMAGE 形式: [B, H, W, C] float32 0..1
        tensor = torch.from_numpy(img).unsqueeze(0)

        # format() だと未知の {key} で KeyError になるので replace で安全に展開
        caption = (
            caption_template
            .replace("{pattern}", pattern)
            .replace("{w}", str(width))
            .replace("{h}", str(height))
        )
        if override_title:
            caption = f"{override_title}: {caption}"
        if unique_id is not None:
            caption = f"[node#{unique_id}] {caption}"

        return (tensor, caption)


NODE_CLASS_MAPPINGS = {
    "SG_WidgetShowcase": WidgetShowcase,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "SG_WidgetShowcase": "02 Widget Showcase",
}
