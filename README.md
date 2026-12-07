# writing-skill-eval

科研写作 SKILL / LLM 写作管线的验收框架：**18 条可机判标准 + 抗自证跨族盲评 + 确定性门禁**。

它针对三类常见失真：同模型自评、CLI 别名伪装成不同模型族、选择性重跑后拼接分数。

## 30 秒验证

```bash
bash run_demo.sh
```

期望输出：

```
READY  -> RELEASE_READY  rc=0
BLOCKED-> REJECT         rc=1  p0_failed=['STD-6.1','STD-6.2']
REPLAY -> REJECT         rc=1  （真实审计重放，单指标看着过线）
family_ok -> rc=0 / family_alias -> rc=1（同后端冒充两族被拦）
DEMO PASSED (5/5)
```

demo 不含真实语料、题目或模型输出，用合成与脱敏重放产物证明门禁双向可判。

## 它实际拦住过什么

| 案例 | 表面看 | 框架判定 |
|---|---|---|
| 只看 Gwet's AC1 `0.6081`（过线 ≥0.60） | 「评审一致，可发布」 | **FAIL**：raw `0.6818`、ρ `0.3407`、位置一致 `0.4545` 三项同时不达 |
| 44 次位置不一致 | 「裁判有 A/B 偏好」 | 对立翻号仅 **1/103**；43 次是 `WIN↔TIE` 卡在 1.5 分档边界 → 改分档，不是改顺序 |
| 确定性指标全胜（`A1 4.562 vs 2.825`） | 「新版更好」 | **FAIL**：盲评 2胜/7负/23平，`NetWin -0.1562`、`Δ -0.356/35`；平局计入分母后劣势现形 |
| 两个 judge 声称不同模型族 | 「跨族盲评成立」 | **FAIL**：同一 `endpoint_host` + `alias_spoof_detected=true` → 同后端 |

细节与复现命令见 [`docs/CASES.md`](docs/CASES.md)。

## 判定规则

| 条件 | verdict | 退出码 |
|---|---|---|
| P0 全绿且 P1 全绿 | `RELEASE_READY` | 0 |
| P0 全绿且 P1 恰 1 项 CONDITIONAL | `CONDITIONAL_PASS` | 0 |
| 其余 | `REJECT` | 1 |

18 条标准的阈值见 [`standards/STANDARDS.md`](standards/STANDARDS.md)。

## 目录

```
standards/STANDARDS.md               18 条标准与阈值
docs/CASES.md                        4 个真实案例：现象 -> 哪条判据拦住 -> 数字
harness/build_verdict.py             聚合门禁：读 std_*.json -> verdict + 退出码
harness/check_family_collision.py    裁判面板跨族验真（族名 + endpoint 双查）
harness/check_eval_leakage.py        扫描候选 skill 是否泄漏评测集标识
harness/sanitize_for_blind.py        盲评前去标识（主机路径、机构名、模型名等）
fixtures/artifacts_blocked/          合成审计产物（预期 REJECT）
fixtures/artifacts_ready/            合成审计产物（预期 RELEASE_READY）
fixtures/case_replay_round9/         真实审计数值的脱敏重放（预期 REJECT）
fixtures/judges_{ok,alias}.json      跨族面板正/反例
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
