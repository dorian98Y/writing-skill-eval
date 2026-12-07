# 它实际拦住过什么（4 个真实案例，标识已脱敏）

每个案例都可在本地重放：`bash run_demo.sh` 会跑其中 3 个。

---

## 案例 1 — 「Gwet's AC1 过线了，所以评审一致」是错的

某轮盲评 4 个完整模型族、22 matchups / 30 scores：

```
raw_agreement        0.6818   阈 ≥0.80   FAIL
gwet_ac1             0.6081   阈 ≥0.60   PASS   ← 唯一过线项
spearman_rho         0.3407   阈 ≥0.70   FAIL
min pos_consistency  0.4545   阈 ≥0.80   FAIL
```

**框架动作**：STD-6.1 要求四项**并列**成立，任一不达即 FAIL。若只看 AC1，会得出「一致性合格」的相反结论。
**对应文件**：`fixtures/case_replay_round9/std_6_1.json` → `REJECT`。

---

## 案例 2 — 「裁判有位置偏差」的误诊，被翻号计数纠正

同一轮：44 次位置不一致中，**43 次是 `WIN ↔ TIE`** 发生在 1.5 分档边界；真正的**对立翻号只有 1 / 103**（0.97%），且 4 个族里 3 个为 0。

```
opposite_winner_flips   1 / 103      → 位置偏差基本不存在
win_tie_flips          43            → 问题在 tie 判定与分档分辨率
```

**框架动作**：把「位置偏差」与「分档边界」拆成两个可分别计量的量，避免把评测协议缺陷误判为模型不公。这条诊断直接改变了下一轮的修法（改分档，而非改候选顺序）。

---

## 案例 3 — 确定性指标全胜，盲评仍然输

同一候选稿件：

```
确定性 A1 均值        新 4.562   vs  旧版 2.825   ← 新胜
化学确定性门           1.00（0 错）vs 0.80（2 错）
盲评 vs 旧版（65/35）  2胜 / 7负 / 23平    NetWin -0.1562   加权 Δ -0.356/35
```

单任务失分集中在三处：`-3.000`、`-1.750`、`-1.500`；维度上 M2、M7 系统性为负。

**框架动作**：STD-6.2 以 `NetWin` 与加权 `Δ/35` 双阈值卡口，并强制 tie 计入分母。若只报「平均分提高了」，23 个平局会把真实劣势稀释成「基本持平」。

---

## 案例 4 — 两「不同」模型族其实同一个后端

裁判面板声称跨族，实测两个 judge 落在同一 endpoint：

```
Family check: FAIL | judges=2 distinct_families=2
  - J2: alias_spoof_detected=true
  - endpoint shared by ['J1','J2'] (gateway.example) - same backend, not a distinct family
```

**框架动作**：`check_family_collision.py` 同时按 `resolved_canonical_family` 与 `endpoint_host` 去重。族名可以自报，endpoint 不会撒谎。
**复现**：`python3 harness/check_family_collision.py fixtures/judges_alias.json`（rc=1）；对照组 `fixtures/judges_ok.json`（rc=0）。

---

## 边界

以上案例的 `measured` 为真实审计数值的脱敏重放，候选稿件、题目、语料与模型输出均不在本仓库内；重放只验证**门禁判定逻辑**，不能复现原始评分。
