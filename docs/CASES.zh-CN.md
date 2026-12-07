# 它拦住过什么（4 个真实案例，标识已脱敏）

[English](CASES.md) | 中文

以下 4 个案例均可在仓库根目录直接复现；运行 `bash run_demo.sh` 会一并验证重放门禁（案例 1–3）与跨族面板检查（案例 4）。

---

## 案例 1 — 「Gwet's AC1 过线了，所以评审一致」是错的

某轮盲评（22 matchups / 30 scores）的 STD-6.1 实测结果：

```text
raw_agreement        0.6818   阈 ≥ 0.80   FAIL
gwet_ac1             0.6081   阈 ≥ 0.60   PASS   ← 唯一过线项
spearman_rho         0.3407   阈 ≥ 0.70   FAIL
min_pos_consistency  0.4545   阈 ≥ 0.80   FAIL
```

**框架动作**：STD-6.1 要求四项**并列**成立，任一不达即 `FAIL`。若只看 Gwet's AC1，会得出「一致性合格」的相反结论。

**复现命令**：

```bash
python3 harness/build_verdict.py --artifacts-dir fixtures/case_replay_round9 --out /tmp/verdict_replay.json; echo "rc=$?"
python3 -c "import json; d=json.load(open('/tmp/verdict_replay.json'))['standards']['STD-6.1']; print(d['status'], {k:d['measured'][k] for k in ('raw_agreement','gwet_ac1','spearman_rho','min_pos_consistency')})"
```

**期望输出**（`build_verdict.py` 返回 `rc=1`）：

```text
FINAL VERDICT: REJECT | p0_failed=['STD-6.1', 'STD-6.2'] | p1_failed=[] | p1_conditional=['STD-6.3(P1)']
rc=1
FAIL {'raw_agreement': 0.6818, 'gwet_ac1': 0.6081, 'spearman_rho': 0.3407, 'min_pos_consistency': 0.4545}
```

---

## 案例 2 — 「裁判有位置偏差」的误诊，被翻号计数纠正

同一轮重放：44 次位置不一致中，**43 次是 `WIN↔TIE`** 发生在 1.5 分档边界；真正的**对立翻号仅 1 / 103**（0.97%），且 4 个完整族里 3 个为 0。

```text
opposite_winner_flips   1 / 103   → 位置偏差基本不存在
win_tie_flips           43        → 问题在 tie 判定与分档分辨率
position_inconsistent   44        → 1 + 43 = 44
```

**框架动作**：将「位置偏差」与「分档边界」拆成两个可分别计量的量，避免把评测协议缺陷误判为模型不公；下一轮直接改分档而非改候选顺序。

**复现命令**：

```bash
python3 -c "import json; m=json.load(open('fixtures/case_replay_round9/std_6_1.json'))['measured']; assert m['opposite_winner_flips']+m['win_tie_flips']==m['position_inconsistent']; print(f\"opposite={m['opposite_winner_flips']}/{m['total_flips']} ({m['opposite_winner_flips']/m['total_flips']:.2%}), win_tie={m['win_tie_flips']}, inconsistent={m['position_inconsistent']}\")"; echo "rc=$?"
```

**期望输出**（返回 `rc=0`）：

```text
opposite=1/103 (0.97%), win_tie=43, inconsistent=44
rc=0
```

---

## 案例 3 — 确定性指标全胜，盲评仍然输

同一候选稿件对照旧版基线：

```text
确定性 A1 均值       新 4.562   vs 旧版 2.825            ← 确定性指标新胜
化学确定性门          1.00（0 错）vs 0.80（2 错）
盲评 vs 旧版         2胜 / 7负 / 23平（共 32 对）
NetWin               -0.1562    阈 ≥ +0.20   FAIL
加权 Δ               -0.356/35  阈 ≥ +1.5/35 FAIL
单任务最差            -3.000 / -1.750 / -1.500
```

维度上 M2、M7 系统性为负。

**框架动作**：STD-6.2 以 `NetWin` 与加权 `Δ/35` 双阈值卡口，并强制平局计入分母。若只看确定性指标或把平局剔除，23 个平局会掩盖真实劣势。

**复现命令**：

```bash
python3 -c "import json; d=json.load(open('fixtures/case_replay_round9/std_6_2.json')); m=d['measured']; print(d['status'], f\"{m['win']}胜/{m['loss']}负/{m['tie']}平\", f\"NetWin={m['netwin']:.4f}\", f\"delta={m['weighted_delta']:.3f}/{m['scale']}\", f\"A1={m['deterministic_companion_a1']['new']:.3f} vs {m['deterministic_companion_a1']['baseline']:.3f}\", [f'{v:.3f}' for v in m['per_task_worst'].values()])"
python3 harness/build_verdict.py --artifacts-dir fixtures/case_replay_round9 --out /tmp/verdict_replay.json; echo "rc=$?"
```

**期望输出**（`build_verdict.py` 返回 `rc=1`）：

```text
FAIL 2胜/7负/23平 NetWin=-0.1562 delta=-0.356/35 A1=4.562 vs 2.825 ['-3.000', '-1.750', '-1.500']
FINAL VERDICT: REJECT | p0_failed=['STD-6.1', 'STD-6.2'] | p1_failed=[] | p1_conditional=['STD-6.3(P1)']
rc=1
```

---

## 案例 4 — 两「不同」模型族实为同一后端

裁判面板声称跨族，但实测两个 judge 落在同一 `endpoint_host` 且检出别名伪装：

**框架动作**：`check_family_collision.py` 同时按 `resolved_canonical_family` 与 `endpoint_host` 去重并核验 `alias_spoof_detected`。族名可以自报，端点不会撒谎。

**复现命令**：

```bash
python3 harness/check_family_collision.py fixtures/judges_alias.json; echo "rc=$?"
python3 harness/check_family_collision.py fixtures/judges_ok.json; echo "rc=$?"
```

**期望输出**（反例返回 `rc=1`，正例返回 `rc=0`）：

```text
Family check: FAIL | judges=2 distinct_families=2
  - J2: alias_spoof_detected=true
  - endpoint shared by ['J1', 'J2'] (gateway.example) - same backend, not a distinct family
rc=1
Family check: PASS | judges=3 distinct_families=3
rc=0
```

---

## 边界

以上案例的 `measured` 为真实审计数值的脱敏重放，候选稿件、题目、语料与模型输出均不在本仓库内；重放只验证**门禁判定逻辑**，不能复现原始打分。
