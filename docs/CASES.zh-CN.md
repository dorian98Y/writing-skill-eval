# 它拦住过什么：四个真实案例

[English](CASES.md) | 中文

这四个案例来自同一条科研写作管线的验收过程。数字是真实审计结果，标识已脱敏；案例 1 到 3 可在本仓库直接复现，案例 4 的规则由 `bash run_demo.sh` 用最小反例验证。

每个案例按同一顺序展开：当时发生了什么、为什么错误结论看起来成立、框架怎样把它拆开、后来改了什么、留下哪条规则。

---

## 案例 1：一个指标过线，四个指标里三个不达

### 当时的情形

一轮跨模型族盲评跑完，22 组稿件对照、30 条打分记录全部齐备。评审面板报告的一致性指标里，Gwet's AC1 是 0.6081，阈值 0.60，刚好过线。于是出现了「评审内部一致，可以据此下结论」的判断，并准备把这一轮的胜负写进发布说明。

### 为什么它看起来成立

AC1 是为「评分分布高度集中、kappa 悖论」设计的统计量，在量表窄、平局多的场景下比 Cohen's kappa 稳健。它过线，确实说明评分不是随机噪声。但它只回答「超出随机的程度」，不回答「两个评审是否给出同一个胜负」。

同一轮的另外三个数是：原始一致率 0.6818（阈值 0.80）、Spearman 秩相关 0.3407（阈值 0.70）、最小位置一致率 0.4545（阈值 0.80）。两位评审对「谁更好」的排序相关性只有 0.34，几乎构不成有效共识。

### 框架怎么拆

STD-6.1 把一致性定义成四个条件的合取：原始一致率、AC1、秩相关、位置一致率必须同时达标，任一项不达即 FAIL。理由是四个指标各自捕捉不同的失败模式。AC1 过线而秩相关很低，通常意味着双方都倾向打中间分，但在真正有差异的稿子上给出相反排序。这种「礼貌的一致」在主观评审里很常见，也最容易骗过单一指标。

### 处理动作

判定从「一致，可发布」改为 FAIL，并把「只看 AC1」写进反面案例。发布说明里没有出现这一轮的胜负结论，因为在一个秩相关 0.34 的面板上报告胜负没有意义。

### 留下来的规则

**一致性是合取条件，不是加权平均。** 任何单一统计量过线都不构成通过；报告时四个数一起给，缺一个就当没测。

### 复现

```bash
python3 harness/build_verdict.py --artifacts-dir fixtures/case_replay_round9 --out /tmp/verdict_replay.json; echo "rc=$?"
python3 -c "import json; d=json.load(open('/tmp/verdict_replay.json'))['standards']['STD-6.1']; print(d['status'], {k:d['measured'][k] for k in ('raw_agreement','gwet_ac1','spearman_rho','min_pos_consistency')})"
```

期望 `rc=1`：

```text
FINAL VERDICT: REJECT | p0_failed=['STD-6.1', 'STD-6.2'] | p1_failed=[] | p1_conditional=['STD-6.3(P1)']
rc=1
FAIL {'raw_agreement': 0.6818, 'gwet_ac1': 0.6081, 'spearman_rho': 0.3407, 'min_pos_consistency': 0.4545}
```

---

## 案例 2：把「裁判偏心」当病因，差点改错地方

### 当时的情形

紧接着案例 1，同一批数据里有 44 次位置不一致：同一对稿件交换 A/B 顺序后，评审给出不同胜负。讨论时的第一反应是「裁判有位置偏差，倾向选先出现的那个」，对应修法是随机化呈现顺序，或者只做单向评审再取平均。

### 为什么它看起来成立

位置不一致本来就是位置偏差的教科书定义。44 这个数字也不小，占 103 条有效翻号记录的 43%。按这个思路改，工作量不大，改完之后这类不一致确实会减少，看起来问题就解决了。

### 框架怎么拆

框架把它拆成两个可分别计量的量：真正的对立翻号（A 先出现判 A 赢，B 先出现仍判 A 赢，结论直接相反）与 WIN↔TIE 边界翻转（一次判赢，另一次判平）。拆开后，对立翻号只有 1 条，占 103 条的 0.97%，四个完整模型族里有三个是 0。

剩下 43 条全部是 WIN↔TIE，且集中在 1.5 分这条分档线上。评审不是偏心，而是对「这 0.5 分算不算差异」不稳定，同一对稿子在边界上来回跳。

### 处理动作

修法从「改呈现顺序」改成「改分档与 tie 判定」：明确 1.5 分的语义边界，要求评审在边界处给出可复核理由，汇总时把边界翻转单独统计，不与真实偏好混在一起。候选顺序不动，因为数据说明它不是病因。

### 留下来的规则

**位置偏差与分档分辨率是两个量，必须分开报告。** 只报位置不一致次数，会把评分粒度问题看成模型不公；只报对立翻号，又会掩盖评审在边界上的不稳定。

### 复现

```bash
python3 -c 'import json; m=json.load(open("fixtures/case_replay_round9/std_6_1.json"))["measured"]; assert m["opposite_winner_flips"]+m["win_tie_flips"]==m["position_inconsistent"]; print("opposite=%d/%d (%.2f%%), win_tie=%d, inconsistent=%d" % (m["opposite_winner_flips"], m["total_flips"], 100*m["opposite_winner_flips"]/m["total_flips"], m["win_tie_flips"], m["position_inconsistent"]))'; echo "rc=$?"
```

期望 `rc=0`：`opposite=1/103 (0.97%), win_tie=43, inconsistent=44`。

---

## 案例 3：确定性指标全胜，盲评却输得很干净

### 当时的情形

新版写作管线交出的稿子，在两项可自动核验的指标上明显更好：确定性 A1 均值 4.562 对旧版 2.825，化学确定性门 1.00（0 处错误）对 0.80（2 处错误）。团队据此判断「新版全面更优」，准备设为默认版本。

### 为什么它看起来成立

这两项不是主观打分，是脚本逐条算出来的，差距也不小：A1 高 1.7 分，确定性门从 2 处错降到 0 处。可核查的东西更好，直觉上就该发布。问题是它们测的是「事实与格式是否正确」，不测「读起来是否像一篇能过审的论文」。

### 框架怎么拆

STD-6.2 单独计量主观盲评，并同时看两个量：净胜率与加权差值，平局必须计入分母。结果是 2 胜 7 负 23 平，净胜 -0.1562（阈值 +0.20），加权差 -0.356/35（阈值 +1.5）。

23 个平局是关键。把它们从分母剔除，胜负变成 2 胜 7 负，但「平」被算成「不输」，观感会从「明显更差」变成「略差」。平局占 32 对的 71.9%，说明新版不是输在个别灾难性稿子上，而是系统性地更难被判为更好。

逐维看，M2 与 M7 系统性为负；逐任务看，最差三个是 -3.000、-1.750、-1.500。这三个数字把问题定位到具体章节，而不是笼统的「文风不好」。

### 处理动作

默认版本没有切换。下一轮只针对三个失分任务重写，重点是 M2（方法/实验的可复核表述）与 M7（结论与证据的对应），而不是继续优化确定性指标，那两项已在满分区间，再优化也不会改善盲评。

### 留下来的规则

**确定性指标与主观盲评不能互相替代。** 事实更对，不等于文章更好；盲评更高，也不等于没有硬错误。两边同时给，平局不许从分母消失。

### 复现

```bash
python3 -c "import json; d=json.load(open('fixtures/case_replay_round9/std_6_2.json')); m=d['measured']; print(d['status'], f\"{m['win']}W/{m['loss']}L/{m['tie']}T\", f\"NetWin={m['netwin']:.4f}\", f\"delta={m['weighted_delta']:.3f}/{m['scale']}\", f\"A1={m['deterministic_companion_a1']['new']:.3f} vs {m['deterministic_companion_a1']['baseline']:.3f}\", [f'{v:.3f}' for v in m['per_task_worst'].values()])"
python3 harness/build_verdict.py --artifacts-dir fixtures/case_replay_round9 --out /tmp/verdict_replay.json; echo "rc=$?"
```

期望 `rc=1`：

```text
FAIL 2W/7L/23T NetWin=-0.1562 delta=-0.356/35 A1=4.562 vs 2.825 ['-3.000', '-1.750', '-1.500']
FINAL VERDICT: REJECT | p0_failed=['STD-6.1', 'STD-6.2'] | p1_failed=[] | p1_conditional=['STD-6.3(P1)']
rc=1
```

---

## 案例 4：五个「不同模型族」，两个落在同一后端

### 当时的情形

为了不让盲评退化成同模型自评，面板设计成跨族：五个评审来自五个不同模型族，每个都记录了模型名、传输方式和端点。看起来这是能拿到的最强配置。

### 为什么它看起来成立

每个评审的 `resolved_canonical_family` 都不同，模型名也各不相同，调用日志里能看到五个不同的 CLI 或 API 名称。按「名字不同就是不同族」的直觉，跨族条件已经满足。

### 框架怎么拆

框架不采信自报族名，同时查两样东西：`resolved_canonical_family` 与 `endpoint_host`。族名可以填，端点不会撒谎。检查发现两个评审共享同一个 `endpoint_host`，其中一个还带 `alias_spoof_detected=true`，即同一个后端挂了两个名字。

同一次检查还暴露另一类问题：某个评审只完成 15/22 组对照。如果按「五族齐全」统计，这一族的缺失会被平均数掩盖；而 103 条有效翻号的分母恰好能反推出来（15 + 4×22 = 103）。

### 处理动作

面板从「五族」降级为「四族完整 + 一族部分」，完整性缺口单独记录，不许凑数。补入一个真正独立的族之后，才重新满足 22 组对照的原子批次要求。发布时明确写出哪一族只有 15 组，以及为什么仍可用（化学对照 10/10 全做完）。

### 留下来的规则

**跨族是端点事实，不是命名事实。** 面板至少按 `endpoint_host` 去重并检查 `alias_spoof_detected`；同时记录每族完成组数，缺组不许用平均值抹平。

### 复现

仓库用两个 judge 的最小反例演示同一条规则：

```bash
python3 harness/check_family_collision.py fixtures/judges_alias.json; echo "rc=$?"
python3 harness/check_family_collision.py fixtures/judges_ok.json; echo "rc=$?"
```

反例 `rc=1`、正例 `rc=0`：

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

以上案例的 `measured` 是真实审计数值的脱敏重放，候选稿件、题目、语料与模型输出都不在本仓库内。重放验证的是**门禁判定逻辑**：给定这些数字，框架是否给出正确的通过或拦截。它不能复现原始打分，也不声称这些数字可以脱离原始语料独立成立。
