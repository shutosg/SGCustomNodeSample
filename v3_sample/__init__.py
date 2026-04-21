"""SGCustomNodeSample V3 サンプル - 独立パック

ComfyUI の nodes.py は「NODE_CLASS_MAPPINGS を持つパックでは comfy_entrypoint
を無視する」構造のため、V1 と V3 を同一パックで共存させられない。
そこでこの `v3_sample/` サブフォルダを **別の symlink として `custom_nodes/` に
追加**することで V3 パックとして独立登録させる。

ComfyUI_frontend 側の対応バージョンでのみ動作する。
環境に `comfy_api.latest` が無ければ何もせずに静かに終わる。
"""
import asyncio
import re
from typing import Any

import numpy as np
import torch

try:
    from comfy_api.latest import ComfyExtension, io, ui
    _V3_AVAILABLE = True
except ImportError:
    _V3_AVAILABLE = False


_HEX_RE = re.compile(r"^#([0-9A-Fa-f]{6})$")
_CATEGORY = "🔰SGSampleNode🔰 V3 API"


def _hex_to_rgb01(hex_str: str) -> np.ndarray:
    m = _HEX_RE.match(hex_str)
    v = m.group(1) if m else "808080"
    return np.array(
        [int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)],
        dtype=np.float32,
    ) / 255.0


if _V3_AVAILABLE:

    # --- メイン V3 ノード: パターン画像生成 (02 WidgetShowcase の V3 版) ---
    class V3PatternGen(io.ComfyNode):
        @classmethod
        def define_schema(cls) -> io.Schema:
            return io.Schema(
                node_id="SG_V3PatternGen",
                display_name="09 V3 Pattern Gen",
                category=_CATEGORY,
                description="V3 API でパターン画像を生成するサンプル",
                inputs=[
                    io.Int.Input(
                        "width", default=512, min=64, max=2048, step=8,
                        display_mode=io.NumberDisplay.slider,
                    ),
                    io.Int.Input(
                        "height", default=512, min=64, max=2048, step=8,
                        display_mode=io.NumberDisplay.slider,
                    ),
                    io.Combo.Input(
                        "pattern",
                        options=["stripes", "checker", "gradient"],
                        default="stripes",
                    ),
                    io.String.Input("color_a", default="#FF3366", tooltip="hex #RRGGBB"),
                    io.String.Input("color_b", default="#3366FF"),
                    io.Float.Input(
                        "dummy_delay_s", default=0.0, min=0.0, max=2.0, step=0.1,
                        tooltip="await asyncio.sleep で待つ秒数 (async execute のデモ)",
                    ),
                ],
                outputs=[io.Image.Output(display_name="image")],
                is_output_node=True,
            )

        @classmethod
        async def execute(
            cls, width, height, pattern, color_a, color_b, dummy_delay_s,
        ) -> io.NodeOutput:
            if dummy_delay_s > 0.0:
                await asyncio.sleep(dummy_delay_s)

            a = _hex_to_rgb01(color_a)
            b = _hex_to_rgb01(color_b)
            if pattern == "stripes":
                xs = np.arange(width)
                mask = ((xs // 32) % 2).astype(np.float32)[None, :, None]
                img = np.where(mask > 0.5, a, b)
                img = np.broadcast_to(img, (height, width, 3)).copy()
            elif pattern == "checker":
                xs = (np.arange(width) // 32) % 2
                ys = (np.arange(height) // 32) % 2
                mask = (xs[None, :] ^ ys[:, None]).astype(np.float32)[..., None]
                img = np.where(mask > 0.5, a, b)
            else:  # gradient
                t = np.linspace(0.0, 1.0, width, dtype=np.float32)[None, :, None]
                img = a * (1.0 - t) + b * t
                img = np.broadcast_to(img, (height, width, 3)).copy()

            tensor = torch.from_numpy(img.astype(np.float32)).unsqueeze(0)
            return io.NodeOutput(tensor, ui=ui.PreviewImage(tensor, cls=cls))


    # --- カスタム型 (パイプ) のデモ ---
    _PIPE = io.Custom("SG_MY_PIPE")

    class PipePacker(io.ComfyNode):
        @classmethod
        def define_schema(cls) -> io.Schema:
            return io.Schema(
                node_id="SG_V3_PipePacker",
                display_name="09 Pipe Packer",
                category=_CATEGORY,
                inputs=[
                    io.String.Input("name", default="scene"),
                    io.Int.Input("count", default=1, min=0, max=1000),
                    io.Float.Input("scale", default=1.0, min=0.0, max=10.0, step=0.1),
                ],
                outputs=[_PIPE.Output(display_name="pipe")],
            )

        @classmethod
        async def execute(cls, name, count, scale) -> io.NodeOutput:
            return io.NodeOutput({"name": name, "count": count, "scale": scale})


    class PipeUnpacker(io.ComfyNode):
        @classmethod
        def define_schema(cls) -> io.Schema:
            return io.Schema(
                node_id="SG_V3_PipeUnpacker",
                display_name="09 Pipe Unpacker",
                category=_CATEGORY,
                inputs=[_PIPE.Input("pipe")],
                outputs=[
                    io.String.Output(display_name="name"),
                    io.Int.Output(display_name="count"),
                    io.Float.Output(display_name="scale"),
                ],
            )

        @classmethod
        async def execute(cls, pipe) -> io.NodeOutput:
            return io.NodeOutput(
                str(pipe.get("name", "")),
                int(pipe.get("count", 0)),
                float(pipe.get("scale", 0.0)),
            )


    class _SGV3Extension(ComfyExtension):
        async def get_node_list(self) -> list[type[io.ComfyNode]]:
            return [V3PatternGen, PipePacker, PipeUnpacker]


    async def comfy_entrypoint() -> ComfyExtension:
        """ComfyUI が V3 パックを読み込む際のエントリポイント。"""
        return _SGV3Extension()
