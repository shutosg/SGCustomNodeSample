"""各サンプルノードモジュールの NODE_CLASS_MAPPINGS を集約する。

新しいサンプルを追加するときは _MODULES にモジュールを append するだけでよい。
"""
from . import (
    ex01_hello_reverser,
    ex02_widget_showcase,
    ex03_image_inspector,
    ex04_dom_widget_showcase,
    ex05_interactive_pulse,
    ex06_lazy_switch,
    ex07_expanding_filter_chain,
    ex08_auto_grow_concat,
    ex10_ui_playground,
)

# 注: ex09 (V3 サンプル) は同一パックで共存できないため v3_sample/ に独立配置。
# 詳細は README.md の「V3 サンプルのセットアップ」参照。

_MODULES = [
    ex01_hello_reverser,
    ex02_widget_showcase,
    ex03_image_inspector,
    ex04_dom_widget_showcase,
    ex05_interactive_pulse,
    ex06_lazy_switch,
    ex07_expanding_filter_chain,
    ex08_auto_grow_concat,
    ex10_ui_playground,
]

NODE_CLASS_MAPPINGS: dict = {}
NODE_DISPLAY_NAME_MAPPINGS: dict = {}

for _m in _MODULES:
    NODE_CLASS_MAPPINGS.update(_m.NODE_CLASS_MAPPINGS)
    NODE_DISPLAY_NAME_MAPPINGS.update(_m.NODE_DISPLAY_NAME_MAPPINGS)

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
