"""07 ExpandingFilterChain — Node Expansion とサブグラフ動的生成

このサンプルで学ぶこと:
- execute() から {"result": ..., "expand": ...} を返して実行時にサブグラフを差し込む
- comfy_execution.graph_utils.GraphBuilder でサブグラフを組み立てる
- graph.node(class_name, **inputs) と .out(n) によるサブグラフ内の配線
- "result" に入れるのは即値ではなく「サブグラフ内ノードの出力リンク」である点

2つのノードを提供:
  - SG_SimpleFilter:         単発フィルタ (サブグラフの構成要素)
  - SG_ExpandingFilterChain: SimpleFilter を repeat 回直列に並べたサブグラフを動的生成

注意: Node Expansion では、サブグラフに torch テンソル等の「非リテラル」値を
渡すとキャッシュが効きにくい (ハッシュ可能でないため)。教材用では割り切っている。
"""
import torch
import torch.nn.functional as F

from comfy_execution.graph_utils import GraphBuilder


_FILTER_KINDS = ["blur", "sharpen", "invert"]


_BLUR_KSIZE = 9  # 9x9 ボックスブラー (1段でも視認しやすく、連鎖の差分も見やすい)


def _apply_filter(image: torch.Tensor, kind: str) -> torch.Tensor:
    # image: [B, H, W, C]
    if kind == "invert":
        return 1.0 - image

    # conv 用に [B, C, H, W] に並べ替えて、チャンネルごとにカーネルを適用
    x = image.movedim(-1, 1)
    c = x.shape[1]

    if kind == "blur":
        ksize = _BLUR_KSIZE
        kernel = torch.full(
            (c, 1, ksize, ksize), 1.0 / (ksize * ksize),
            dtype=x.dtype, device=x.device,
        )
        padding = ksize // 2
    elif kind == "sharpen":
        k = torch.tensor(
            [[0, -1, 0], [-1, 5, -1], [0, -1, 0]],
            dtype=x.dtype, device=x.device,
        )
        kernel = k.view(1, 1, 3, 3).expand(c, 1, 3, 3).contiguous()
        padding = 1
    else:
        return image

    y = F.conv2d(x, kernel, padding=padding, groups=c)
    return y.movedim(1, -1).clamp(0.0, 1.0)


class SimpleFilter:
    """1 回だけフィルタを適用する、サブグラフ構成要素用の単純ノード。
    単独でも使える。
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "kind": (_FILTER_KINDS, {"default": "blur"}),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "apply"
    CATEGORY = "🔰SGSampleNode🔰"

    def apply(self, image, kind):
        return (_apply_filter(image, kind),)


class ExpandingFilterChain:
    """SimpleFilter を repeat 回直列に繋いだサブグラフを実行時に生成して挿入する。
    ループ / マクロ展開の最小例。
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "filter_kind": (_FILTER_KINDS, {"default": "blur"}),
                "repeat": ("INT", {"default": 3, "min": 1, "max": 10}),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "build"
    CATEGORY = "🔰SGSampleNode🔰"

    def build(self, image, filter_kind, repeat):
        # repeat=1 は展開せず直接計算するショートカット。
        # 条件によって「展開する/しない」を切り替える書き分けの例。
        if repeat == 1:
            return (_apply_filter(image, filter_kind),)

        # GraphBuilder で repeat 個の SimpleFilter を直列に並べる。
        # ノードIDの一意性は GraphBuilder が自動で担保してくれる。
        graph = GraphBuilder()
        prev_out = image  # 初段の入力は外側ノードの image テンソルをそのまま渡す
        last_node = None
        for _ in range(repeat):
            n = graph.node("SG_SimpleFilter", image=prev_out, kind=filter_kind)
            prev_out = n.out(0)
            last_node = n

        # "result" に入れる値は「サブグラフ内ノード出力へのリンク (未来値)」で、
        # 即値 (tensor 等) ではない。ComfyUI 実行エンジンが後で実体に解決する。
        return {
            "result": (last_node.out(0),),
            "expand": graph.finalize(),
        }


NODE_CLASS_MAPPINGS = {
    "SG_SimpleFilter": SimpleFilter,
    "SG_ExpandingFilterChain": ExpandingFilterChain,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "SG_SimpleFilter": "07 Simple Filter",
    "SG_ExpandingFilterChain": "07 Expanding Filter Chain",
}
