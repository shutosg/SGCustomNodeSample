"""03 ImageInspector — JavaScript フロントエンド拡張の入門

このサンプルで学ぶこと:
- WEB_DIRECTORY のエクスポートによる JS 読み込み（ルート __init__.py で指定済み）
- Python → JS のデータ伝搬: return {"ui": {...}, "result": (...)}
- JS 側 app.registerExtension + beforeRegisterNodeDef
- prototype ハイジャック (onExecuted, onDrawForeground)
- LiteGraph キャンバスへの独自描画

対応する JS 側の実装: web/ex03_image_inspector.js
"""
import torch


class ImageInspector:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "inspect"
    CATEGORY = "🔰SGSampleNode🔰"

    def inspect(self, image: torch.Tensor):
        # image: [B, H, W, C] float32 0..1
        b, h, w, c = image.shape

        # 平均明度 (Rec.601 相当)
        if c >= 3:
            luma = 0.299 * image[..., 0] + 0.587 * image[..., 1] + 0.114 * image[..., 2]
        else:
            luma = image[..., 0]
        mean_brightness = float(luma.mean().item())

        dominant_hex = _dominant_color_hex(image[0])

        stats = {
            "width": int(w),
            "height": int(h),
            "batch": int(b),
            "channels": int(c),
            "mean_brightness": round(mean_brightness, 4),
            "dominant_color": dominant_hex,
            "pixel_count": int(b * h * w),
        }
        # "ui" に入れたデータは WebSocket 経由で JS の onExecuted に届く
        # "result" は通常のノード出力（= RETURN_TYPES に対応するタプル）
        return {"ui": {"stats": [stats]}, "result": (image,)}


def _dominant_color_hex(img_hwc: torch.Tensor) -> str:
    """各チャンネルを 16 階調に量子化してヒストグラム最頻値を返す。"""
    if img_hwc.shape[-1] < 3:
        v = int(float(img_hwc[..., 0].mean().item()) * 255)
        return f"#{v:02X}{v:02X}{v:02X}"

    rgb = img_hwc[..., :3].clamp(0.0, 1.0)
    q = (rgb * 15.999).to(torch.uint8).long()
    idx = (q[..., 0] * 256 + q[..., 1] * 16 + q[..., 2]).flatten()
    counts = torch.bincount(idx, minlength=16 * 16 * 16)
    top = int(counts.argmax().item())
    dr, dg, db = (top >> 8) & 0xF, (top >> 4) & 0xF, top & 0xF
    # 4bit → 8bit は *17 (= 0xFF / 0xF) で 0..255 全域にマップ
    return f"#{dr * 17:02X}{dg * 17:02X}{db * 17:02X}"


NODE_CLASS_MAPPINGS = {
    "SG_ImageInspector": ImageInspector,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "SG_ImageInspector": "03 Image Inspector",
}
