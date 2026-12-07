# writing-skill-eval

科研写作 SKILL / LLM 写作管线的验收框架：**18 条可机判标准 + 抗自证跨族盲评 + 确定性门禁**。

它针对三类常见失真：同模型自评、CLI 别名伪装成不同模型族、选择性重跑后拼接分数。

## 30 秒验证

```bash
bash run_demo.sh
```

期望输出：

```
blocked -> REJECT         | p0_failed=['STD-6.1','STD-6.2'] | p1_conditional=['STD-6.3(P1)'] | rc=1
ready   -> RELEASE_READY  | p0_failed=[] | p1_conditional=[] | rc=0
```

demo 不含任何真实语料、题目或模型输出，只是两组合成的审计产物，用来证明门禁双向可判。

## 判定规则

| 条件 | verdict | 退出码 |
|---|---|---|
| P0 全绿且 P1 全绿 | `RELEASE_READY` | 0 |
| P0 全绿且 P1 恰 1 项 CONDITIONAL | `CONDITIONAL_PASS` | 0 |
| 其余 | `REJECT` | 1 |

18 条标准的阈值见 [`standards/STANDARDS.md`](standards/STANDARDS.md)。

## 目录

```
standards/STANDARDS.md        18 条标准与阈值
harness/build_verdict.py      聚合门禁：读 std_*.json -> verdict + 退出码
harness/check_eval_leakage.py 扫描候选 skill 是否泄漏评测集标识
harness/sanitize_for_blind.py 盲评前去标识（主机路径、机构名、模型名等）
fixtures/artifacts_blocked/   合成审计产物（预期 REJECT）
fixtures/artifacts_ready/     合成审计产物（预期 RELEASE_READY）
```

## 接入自己的评测

`build_verdict.py` 只消费 19 个 JSON，最小契约：

```json
{"status": "PASS", "measured": {"<指标>": 0.0}, "threshold": {"<指标>": 0.0}}
```

特殊项：`std_4_2_p0/p1`、`std_5_2`、`std_6_4` 用 `p0_status/p1_status`；`std_6_1` 另需 `eval_run_id / generator / judge_panel`。

```bash
python3 harness/build_verdict.py --artifacts-dir <你的产物目录> --out verdict.json
```

各 `std_*.json` 由你自己的审计器产出；本仓库不包含题目、参考正文、语料或盲评缓存。

## 局限（明确未覆盖）

- 只公开聚合与去标识层，不公开题目集、参考正文与语料分位资产。
- 跨模型族盲评的采集端（多端点调用、配额重试、位置交换）不在本仓库内。
- 1–6.2 的 `measured` 全部需要你自己的审计器填；框架只保证「不采信自报、不隐藏分支」。

## License

MIT，见 `LICENSE`；来源与边界见 `NOTICE.md`。
