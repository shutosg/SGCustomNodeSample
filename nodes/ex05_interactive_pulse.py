"""05 InteractivePulse — サーバ⇔クライアント双方向通信

このサンプルで学ぶこと:
- PromptServer.instance.send_sync(event, data) による実行中メッセージ送信
- @routes.get / @routes.post によるカスタム HTTP エンドポイント追加
- サーバ側モジュールレベルのグローバル状態 (辞書) の持ち方
- hidden 入力の UNIQUE_ID でノード ID をサーバ側に取得する

エンドポイント関数はクラスメソッドにしない (デコレータが機能しないため)。
モジュールトップレベルで定義する必要がある。

対応する JS 側の実装: web/ex05_interactive_pulse.js

セキュリティ注記:
このエンドポイントは ComfyUI サーバがアクセス可能な場所に露出する。
ファイル書き込み / シェル実行など危険な処理をここに載せないこと。
認証を考慮する必要もある。教材用にあえて認証なしで実装している。
"""
import time

from aiohttp import web
from server import PromptServer


# --- 辞書キー定数化 (タイポ防止 & 参照一元化) ---
_KEY_TOTAL_PULSES = "total_pulses"
_KEY_PER_NODE = "per_node"  # node_id (str) -> 実行回数


# サーバ側グローバル状態 (全ノードで共有)
_server_state = {
    _KEY_TOTAL_PULSES: 0,
    _KEY_PER_NODE: {},
}


# --- カスタム HTTP エンドポイント (モジュールトップレベル) ---
_routes = PromptServer.instance.routes


@_routes.get("/sg_pulse/ping")
async def _ping(request):
    return web.json_response({
        "ok": True,
        "server_time": time.time(),
        _KEY_TOTAL_PULSES: _server_state[_KEY_TOTAL_PULSES],
    })


@_routes.post("/sg_pulse/reset")
async def _reset(request):
    _server_state[_KEY_TOTAL_PULSES] = 0
    _server_state[_KEY_PER_NODE] = {}
    return web.json_response({"ok": True})


class InteractivePulse:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "iterations": ("INT", {"default": 10, "min": 1, "max": 50}),
                "delay_ms": ("INT", {"default": 100, "min": 0, "max": 1000, "step": 10}),
            },
            "hidden": {
                "unique_id": "UNIQUE_ID",
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("summary",)
    FUNCTION = "pulse"
    CATEGORY = "🔰SGSampleNode🔰"

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        # 進捗デモのため毎回再実行させる
        return float("NaN")

    def pulse(self, iterations, delay_ms, unique_id=None):
        server = PromptServer.instance
        nid = str(unique_id) if unique_id is not None else "unknown"

        _server_state[_KEY_PER_NODE][nid] = _server_state[_KEY_PER_NODE].get(nid, 0) + 1
        _server_state[_KEY_TOTAL_PULSES] += 1
        node_runs = _server_state[_KEY_PER_NODE][nid]

        for i in range(1, iterations + 1):
            time.sleep(delay_ms / 1000.0)
            # 進捗を WebSocket 経由で JS へ push
            server.send_sync("sg_pulse.progress", {
                "node_id": nid,
                "i": i,
                "total": iterations,
            })

        # 完了通知 (JS 側でプログレスバーを完了状態に切り替えるため)
        server.send_sync("sg_pulse.done", {
            "node_id": nid,
            "run_count": node_runs,
        })

        return (f"node#{nid}: {iterations} pulses (run #{node_runs})",)


NODE_CLASS_MAPPINGS = {
    "SG_InteractivePulse": InteractivePulse,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "SG_InteractivePulse": "05 Interactive Pulse",
}
