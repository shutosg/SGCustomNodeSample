// 08 AutoGrowConcat — 動的 I/O と接続変更フック
//
// 対応する Python: nodes/ex08_auto_grow_concat.py
//
// ここで扱う JS API:
//   - node.onConnectionsChange(type, index, connected, linkInfo)
//       入出力接続変化の汎用フック。onConfigure と並んで動的スロット管理の中核。
//   - node.addInput(name, type) / node.removeInput(index)
//       ノードの入力スロットを動的に追加/削除
//
// 方針:
//   - 末尾の input_N スロットが繋がれたら新たな空き input_{N+1} を追加
//   - 末尾以外の空きスロットは詰める (= 常に 1 つだけ末尾に空きを残す)
//   - 最後に input_1, input_2, ... と連番を張り直す
//
// 無限ループ回避:
//   addInput/removeInput は内部的に onConnectionsChange を呼ぶ可能性があるため、
//   入力スロット(type === 1, LiteGraph.INPUT)かつ input_ プレフィックス付きの
//   スロットに対する変化のみ反応させる。

import { app } from "../../scripts/app.js";

const INPUT_PREFIX = "input_";
const LITEGRAPH_INPUT = 1;  // LiteGraph.INPUT

function listDynamicInputIndices(node) {
    const indices = [];
    for (let i = 0; i < node.inputs.length; i++) {
        if (node.inputs[i].name?.startsWith(INPUT_PREFIX)) {
            indices.push(i);
        }
    }
    return indices;
}

function updateDynamicInputs(node) {
    // 1) 末尾以外の空きスロットを削除 (末尾から走査して removeInput のインデックスずれを回避)
    let indices = listDynamicInputIndices(node);
    for (let k = indices.length - 1; k >= 0; k--) {
        const idx = indices[k];
        const isLast = (k === indices.length - 1);
        if (!node.inputs[idx].link && !isLast) {
            node.removeInput(idx);
        }
    }

    // 2) 末尾スロットが繋がれていたら新しい空きスロットを追加
    indices = listDynamicInputIndices(node);
    if (indices.length === 0) {
        // 異常系: 何もなくなったら input_1 を復活させる
        node.addInput(`${INPUT_PREFIX}1`, "*");
    } else {
        const lastIdx = indices[indices.length - 1];
        if (node.inputs[lastIdx].link != null) {
            node.addInput(`${INPUT_PREFIX}${indices.length + 1}`, "*");
        }
    }

    // 3) 連番を張り直し (削除で歯抜けになった番号を詰める)
    let count = 0;
    for (let i = 0; i < node.inputs.length; i++) {
        if (node.inputs[i].name?.startsWith(INPUT_PREFIX)) {
            count++;
            node.inputs[i].name = `${INPUT_PREFIX}${count}`;
        }
    }
}

app.registerExtension({
    name: "SGCustomNodeSample.AutoGrowConcat",

    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== "SG_AutoGrowConcat") return;

        const origOnConnectionsChange = nodeType.prototype.onConnectionsChange;
        nodeType.prototype.onConnectionsChange = function (type, index, connected, linkInfo) {
            origOnConnectionsChange?.apply(this, arguments);

            // 入力側 (type === 1) の input_N スロット変化のみに反応
            if (type !== LITEGRAPH_INPUT) return;
            const slot = this.inputs?.[index];
            if (!slot?.name?.startsWith(INPUT_PREFIX)) return;

            updateDynamicInputs(this);
        };

        // ワークフロー読込 (onConfigure) 直後にもスロット状態を整える
        const origOnConfigure = nodeType.prototype.onConfigure;
        nodeType.prototype.onConfigure = function (info) {
            origOnConfigure?.apply(this, arguments);
            updateDynamicInputs(this);
        };
    },
});
