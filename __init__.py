"""SGCustomNodeSample — ComfyUI カスタムノード開発学習用サンプル集

V3 API サンプル (09) は ComfyUI の読込仕様 (nodes.py 側で V1 と V3 が排他) のため、
この V1 パックには含めず `v3_sample/` サブフォルダに独立配置してある。
README.md の「V3 サンプルのセットアップ」参照。
"""
from .nodes import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS

WEB_DIRECTORY = "./web"

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]
