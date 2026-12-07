# writing-skill-eval

[English](README.md) | 中文

**这是验收框架，不是写作 skill。** 它不生成任何文字，只判断一条科研写作管线是否达标、以及它的评分本身是否可信：18 条可机判标准 + 端点级跨模型族盲评 + 确定性门禁，拦截同模型自评、CLI 别名伪装跨族、选择性重跑拼分。

## 工作原理

每条标准由一个独立审计器检查，产出一个 `std_*.json`，里面写 `measured`、`threshold` 和可复算的证据。`build_verdict.py` 只做聚合，把 19 个文件汇成结论与退出码，自身不重新打分；因此缺失或格式不对的证据会让门禁失败，而不是静默通过。

评分本身另有三道检查：每个盲评裁判必须落在不同的模型端点上，平局必须留在分母里，候选 skill 在送盲评前先扫一遍是否含留出集标识。

**判别标准：** P0 全部通过，且 P1 至多一项 `CONDITIONAL`，才算可发布；其余一律 `REJECT`，退出码 1。

## 30 秒验证

```bash
bash run_demo.sh
```

```text
[1/6 ready] FINAL VERDICT: RELEASE_READY | p0_failed=[] | p1_failed=[] | p1_conditional=[] (rc=0)
[2/6 blocked] FINAL VERDICT: REJECT | p0_failed=['STD-6.1', 'STD-6.2'] | p1_failed=[] | p1_conditional=['STD-6.3(P1)'] (rc=1)
[3/6 replay] FINAL VERDICT: REJECT | p0_failed=['STD-6.1', 'STD-6.2'] | p1_failed=[] | p1_conditional=['STD-6.3(P1)'] (rc=1)
[4/6 family_ok] Family check: PASS | judges=3 distinct_families=3 (rc=0)
[5/6 family_alias] Family check: FAIL | judges=2 distinct_families=2 (rc=1)
  - J2: alias_spoof_detected=true
  - endpoint shared by ['J1', 'J2'] (gateway.example) - same backend, not a distinct family
[6/6 leak:planted] Leakage check: FAIL (hits=1, signatures=3) (rc=1)
[6/6 leak:clean] Leakage check: PASS (hits=0, signatures=3) (rc=0)
DEMO PASSED (6/6)
```

## 它拦住过什么

| 案例 | 表面结论 | 框架判定 |
|---|---|---|
| 只看 Gwet's AC1 `0.6081`（阈 `0.60`） | 「评审一致，可发布」 | **FAIL**：`raw_agreement` `0.6818`（阈 `0.80`）、`spearman_rho` `0.3407`（阈 `0.70`）、`min_pos_consistency` `0.4545`（阈 `0.80`）三项不达 |
| 位置不一致 `44` 次 | 「裁判有 A/B 偏好」 | 对立翻号仅 `1/103`，`WIN↔TIE` 占 `43` 次 → 问题在分档边界而非顺序偏好 |
| 确定性 `A1 4.562 vs 2.825` | 「新版全面更优」 | **FAIL**：盲评 `2胜/7负/23平`，`NetWin -0.1562`（阈 `+0.20`）、加权 `Δ -0.356/35`（阈 `+1.5`），最差单任务 `-3.000 / -1.750 / -1.500` |
| 两 judge 声称不同模型族 | 「跨族盲评成立」 | **FAIL**：共享 `endpoint_host` 且 `alias_spoof_detected=true` → 同后端 |

完整叙事（情形、误判理由、处理动作、实际意义）与可复现命令见 [`docs/CASES.zh-CN.md`](docs/CASES.zh-CN.md)（[English](docs/CASES.md)）。

## 判定规则

| 条件 | verdict | 退出码 |
|---|---|---|
| P0 全绿且 P1 全绿 | `RELEASE_READY` | `0` |
| P0 全绿且 P1 恰 1 项 `CONDITIONAL` | `CONDITIONAL_PASS` | `0` |
| 其余 | `REJECT` | `1` |

18 条标准与阈值见 [`standards/STANDARDS.zh-CN.md`](standards/STANDARDS.zh-CN.md)（[English](standards/STANDARDS.md)）。

## 目录

```text
standards/STANDARDS.md + .zh-CN.md          18 条可机判标准与阈值（英/中）
docs/CASES.md + .zh-CN.md                   4 个真实案例与复现命令（英/中）
harness/build_verdict.py                    聚合门禁：读 19 个 std_*.json 输出 verdict 与退出码
harness/check_family_collision.py           裁判面板跨族验真（模型族 + endpoint 双查）
harness/check_eval_leakage.py               泄漏检测（`--signatures` 指向自己的 JSON）
harness/sanitize_for_blind.py               盲评前去标识（主机路径、技能名、脚本名、内部标签）
fixtures/                                   合成产物、脱敏重放、面板样例
integrations/hermes-skill.md + .zh-CN.md    瘦入口：何时用、跑什么、怎么判
run_demo.sh                                 6 项门禁自检脚本
```

## 接入方式

`build_verdict.py` 消费目录下 19 个 `std_*.json`，通用最小契约为 `{"status": "PASS", "measured": {...}, "threshold": {...}}`；特殊项：`std_4_2_p1.json` 需 `p0_runtime_check` 与 `p1_status`，`std_5_2.json` / `std_6_4.json` 需 `p0_status`、`p1_status`、`status`，`std_6_1.json` 另需 `eval_run_id`、`generator`、`judge_panel`，`std_5_1.json` 需 `measured.heldout_sha256_intact`。

```bash
python3 harness/build_verdict.py --artifacts-dir <产物目录> --out verdict.json
```

## 边界

- 仅公开标准、聚合门禁、跨族验真、泄漏扫描与去标识层；不含评测题目、参考正文、语料资产或模型输出。
- 多端点盲评采集与各 `std_*.json` 审计器需由接入方自行提供；本框架只保证确定性聚合且不采信无证据自报。
- 仅依赖 Python 标准库；MIT 协议见 [`LICENSE`](LICENSE)，声明见 [`NOTICE.zh-CN.md`](NOTICE.zh-CN.md)（[English](NOTICE.md)）。
