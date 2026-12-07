# writing-skill-eval

[English](README.md) | 中文

**它是什么。** 一条科研写作管线的发布门禁，建立在 18 条可机判标准与端点级跨模型族盲评之上。它不生成文字，只回答一个问题：这一版能不能发，支撑这个判断的数字可不可信？之所以做成门禁，是因为靠改提示词已经拉不开强模型之间的差距；真正拉开差距的，是同一套固定标准每次能不能过。

**你会得到什么。** 一个结论（`RELEASE_READY`、`CONDITIONAL_PASS` 或 `REJECT`）、一个退出码，以及一份 `verdict.json`；其中每条标准都带着它实测的值、它对照的阈值，以及这些数字来自哪个 artifact。

## 18 条标准

`P0` 是硬门禁，一项 FAIL 即 `REJECT`。`P0/P1` 计两次：P0 部分是硬门禁，P1 部分可以是 `CONDITIONAL`。单独的 `P1` 是发布质量门，同样会拦，除非它是唯一一项 `CONDITIONAL`。完整定义见 [`standards/STANDARDS.zh-CN.md`](standards/STANDARDS.zh-CN.md)。

| # | 这条标准在查什么 | 门禁 | 通过条件 |
|---|---|---|---|
| 1.1 | **统一与边界，入口体积。** 入口必须小到每次任务都能加载，且每条路由都能从入口走到。 | P0 | description ≤ 60 字符；SKILL.md ≤ 150 行且 ≤ 18 KB；路由覆盖 100% |
| 1.2 | **统一与边界，相邻技能。** 技能要守住自己的地盘：没有旧路径、没有重复实现，路由题全部落到正确位置。 | P0 | 旧路径/重复实现 = 0；12 题轨迹路由 = 100% |
| 1.3 | **统一与边界，链接与一致。** 每个引用都能解析，文档描述的是实际存在的代码。 | P0 | 断链 = 0；文档-代码偏差 = 0；结构/引文错配 = 0 |
| 2.1 | **本机可执行，CLI 契约。** 所有脚本能在默认解释器下运行并给出稳定的 `--help`，校验脚本能输出 `--json`。 | P0 | 全脚本默认 `python3 --help` = 100%；校验脚本 `--json` = 100% |
| 2.2 | **本机可执行，文档工具。** DOCX、CJK、PDF、CDXML 工具的输出要对：字词数在容差内、引用故障被拦住、不误报。 | P0 | 双语字词误差 ≤ ±1%；引用故障拦截 100%；误报 0% |
| 2.3 | **本机可执行，泛化。** 识别器在调参领域之外仍然有效，化学与 ML 都要覆盖，化学的每个子领域也要覆盖。 | P0 | 总准确率 ≥ 95%；化学/ML 召回各 ≥ 95%；6 子领域单类 ≥ 80% |
| 3.1 | **错误拦截，物理化学。** 注入的硬错误能被抓到，包括致命红线和被换行拆开的错误。 | P0 | 总拦截 ≥ 95%；致命红线 100%；跨行鲁棒 100% |
| 3.2 | **错误拦截，编造与 DOI。** 不编造条目，DOI 不指向错误论文，超出范围的引用能被识破。 | P0 | 编造 = 0；`DOI_MISMATCH` = 0；范围错配识破 100% |
| 3.3 | **错误拦截，误报。** 在干净的已发表文本上保持安静，否则作者会学会无视它。 | P0 | 非作者偏好误报 ≤ 5%；合法语法边界误报 0% |
| 3.4 | **错误拦截，返修。** 每条审稿意见都被覆盖，阿谀不通过，红队能找出埋下的缺陷。 | P0 | 意见覆盖 100%；升格 P1 100%；红队召回 ≥ 80%（致命 100%） |
| 4.1 | **独立语料，资产。** 分位语料足够大、全部来自白名单研究论文，且与评测集没有重叠。 | P0 | 摘要 ≥ 120 / 引言 ≥ 50 / RM ≥ 30；白名单研究论文 100%；评测 DOI 交集 = 0 |
| 4.2 | **独立语料，单一事实源。** 四节解析与 `--json` 可用，阈值只来自一处、没有硬编码魔数，化学与 ML 的校准门都过。 | P0/P1 | 四节解析 + `--json` = 100%；硬编码魔数差异 = 0；化学 8 项达标 ≥ 85%；ML 0 ERROR |
| 5.1 | **真实基准，案例。** 案例库是真实的且做了隔离：dev 与 locked 都够数，真实来源占比达标，两边不泄漏。 | P0 | Dev ≥ 8 + Locked ≥ 8（化 65% / ML 35%）；真实来源 ≥ 60%；泄漏 = 0 |
| 5.2 | **真实基准，结论召回。** 在重建论文上不漏矛盾、禁推和无源幻觉，平均与单篇都要达标。 | P0/P1 | 矛盾/禁推/无源幻觉 = 0；平均召回 ≥ 85%，单篇 ≥ 75% |
| 6.1 | **盲评，独立性。** 裁判真跨模型族，稿件已去标识，一致性从四个角度检查：原始一致、AC1、秩相关、位置一致。 | P0 | 族交集 = ∅；去标识泄漏/截断 = 0；位置一致 ≥ 80%；raw ≥ 80% 且 AC1 ≥ 0.60 且 ρ ≥ 0.70 |
| 6.2 | **盲评，增益。** 新版要同时赢过裸模型和旧版：净胜率与加权差都达标，平局计入分母。 | P0 | vs 裸模型 NetWin ≥ +0.50 且 Δ ≥ +3.5/35；vs 旧版 ≥ +0.20 且 Δ ≥ +1.5/35；ML Δ ≥ −0.5 且胜平 ≥ 66% |
| 6.3 | **顶刊像真度，外部锚定。** 输出在分布与人类差距上贴近已发表文本，且「结论与证据对应」维度高于 4.0。 | P1 | `D_IQR ≤ 1.25`；`human_gap ≤ 3.0/35`；`parity_dim_ratio ≥ 3/7`；M7 ≥ 4.0 且 0 篇 < 3.5 |
| 6.4 | **运行闭环。** 技能声称加载与执行的内容，与实际加载执行的一致，且没有跨轨读取。 | P0/P1 | 自报-实跑不一致 = 0；必读加载 ≥ 95%；跨轨误读 = 0；校验实跑 100% |

## 为什么是门禁，不是提示词

写作类 SKILL 通常靠改提示词迭代，而模型越强，改完之后越容易得到「看起来不错」的文字。看起来不错不可度量：新版像是更好，但输出本身不说明它是否真的更好。固定标准改变的是迭代方式：每一版都对照同一批阈值，由审计器留下 `measured` 与 `threshold`，两版可以直接比较，失败会指名是哪条标准没过。模型越强，提示词技巧带来的差异越小；真正拉开差距的，是同一套标准每次能不能过。所以这个仓库交付的是标准与门禁，而不是提示词库。

## 如何做到

```text
候选管线
  └─ 18 个审计器（由接入方提供）执行标准
       └─ 19 个 std_*.json      status + measured + threshold + evidence
            └─ build_verdict.py     只聚合，不重新打分
                 └─ verdict.json + 退出码
```

1. 每条标准由独立审计器测量候选管线，写出实测值与必须达到的阈值。STD-4.2 拆成 P0 与 P1 两个文件，所以 18 条标准对应 19 个 artifact。
2. `build_verdict.py` 读入 19 个 artifact，套用判定规则，退出 `0` 或 `1`。缺失或格式坏掉的 artifact 会让门禁失败，而不是静默通过。
3. 三道检查守住评审本身：每个盲评裁判必须落在不同的模型端点；平局留在分母里；候选在送盲评前先扫一遍留出集标识。
4. 退出 `0` 放行，`1` 拦截。

**通过判据：** P0 全部通过，且 P1 至多一项 `CONDITIONAL`；其余一律 `REJECT`。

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

无网络、无 API key。fixtures 为合成产物，另加一份真实审计的脱敏重放。

## 每个指标解决什么问题

下面每个数字的存在，都是因为更简单的数字会给出错误答案；右列是它专门拦截的失败模式。

| 指标 | 它回答的问题 | 它防止什么 |
|---|---|---|
| `raw_agreement` | 两位评审是否至少选出同一个赢家？ | 把单一「校正后一致率」当成共识 |
| Gwet's AC1 | 分数挤在窄区间时，是否仍高于随机？ | 窄量表、多平局下的 kappa 悖论 |
| `spearman_rho` | 两位评审是否把同一批稿件排出同样的顺序？ | 「礼貌的中间分」掩盖相反排序 |
| `min_pos_consistency` | 交换 A/B 顺序后结论是否还成立？ | 位置偏置没有被测量 |
| `netwin`（平局计入分母） | 新版赢的次数是否多于输的次数？ | 把平局算成赢，或把平局剔出分母 |
| `weighted_delta` / 35 | 差距是否大到值得发版？ | 方向为正但效应可忽略 |
| 确定性 A1 | 事实与格式是否正确？ | 把「更正确」误当成「更好读」 |
| `endpoint_host`、`alias_spoof_detected` | 裁判是否真的独立？ | 一个后端挂两个名字 |

## 缺陷在纸面上长什么样

四段合成示例，对应四个案例。它们只用于展示缺陷在文字里的表现，不是任何稿件的原文。

**合成示例（礼貌的一致）：** 盲评用 7 维 35 分量表，两版稿件在结构和语言上常落在中间档。假设三对稿件中，裁判甲打 25、26、25 分，裁判乙打 26、25、26 分：双方分数挤在窄区间，衡量超出随机的 Gwet's AC1 仍过 0.60；但对「哪版更好」，两人三对全判反。本轮真实 `gwet_ac1` 为 0.6081、`spearman_rho` 仅 0.3407，正是这种局面。

**合成示例：** 35 分量表上，两稿总差约 1.5 分，其中「方法段漏写溶剂比例」约占 0.5 分。仅交换顺序就会让实测差移动零点几：A 在前读作 1.6，判 A 胜；B 在前读作 1.4，判平。裁判不是偏心，而是 1.5 分的胜平线没有写清「多大差异才算差异」。

**合成示例（脚本全绿却失分）：** 旧版方法段写「80 °C 搅拌 2 小时后冷却，产率 82%，表征见图 2」，偶发格式错；新版为拉高自动分（A1 从 2.825 升至 4.562），改成安全句「产物在标准条件下合成并经表征，反应高效进行」。脚本不再报错，但审稿人在 M2（缺可复核参数）和 M7（用「高效」代实测数据）扣分。真实盲评 32 对 2 胜 7 负 23 平、最差 -3.000，正是这类退化。

**合成示例（一个后端两个名字）：** 团队用同一个 API 网关跑评审，配置里 `J1` 是 `family-alpha`、`J2` 是 `family-beta`，纸面上是跨族。但两者解析到同一个 `endpoint_host`（`fixtures/judges_alias.json` 里的 `gateway.example`），且 `J2` 触发 `alias_spoof_detected=true`。这等于同一位审稿人换两个名字打两遍分：他们之间的一致是必然的，不是证据。

## 一个完整案例：新版更好吗

**表面证据。** 确定性 A1 从 `2.825` 升到 `4.562`，所有脚本可查项都通过了。团队据此准备把新版设为默认。

**门禁要问的问题。** 盲评裁判是否真的更偏好它？下面这份 artifact 就是这条标准判定的全部输入。

`fixtures/case_replay_round9/std_6_2.json`：

```json
{
  "status": "FAIL",
  "measured": {
    "comparison": "overall vs previous-version baseline",
    "pairs": 32,
    "win": 2,
    "loss": 7,
    "tie": 23,
    "tie_rate": 0.7188,
    "netwin": -0.1562,
    "weighted_delta": -0.356,
    "scale": 35,
    "deterministic_companion_a1": {
      "new": 4.562,
      "baseline": 2.825
    },
    "per_task_worst": {
      "task_A": -3.0,
      "task_B": -1.75,
      "task_C": -1.5
    }
  },
  "threshold": {
    "netwin": 0.2,
    "weighted_delta": 1.5
  }
}
```

**运行：**

```bash
python3 harness/build_verdict.py --artifacts-dir fixtures/case_replay_round9 --out /tmp/verdict.json; echo "rc=$?"
```

```text
FINAL VERDICT: REJECT | p0_failed=['STD-6.1', 'STD-6.2'] | p1_failed=[] | p1_conditional=['STD-6.3(P1)']
rc=1
```

`/tmp/verdict.json` 里的 `STD-6.2` 条目（节选；完整对象镜像上面的 artifact，只多 `tier` 与 `evidence_path`）：

```json
{
  "tier": "P0",
  "status": "FAIL",
  "evidence_path": "std_6_2.json"
}
```

**怎么读。** 32 对里 2 胜 7 负 23 平：`netwin = (2 - 7) / 32 = -0.1562`，低于 `+0.20`；加权差 `-0.356/35`，低于 `+1.5`。23 个平局留在分母，因为平局不是「改进的证据」：剔掉之后 2W/7L 会被读成 22% 胜率，掩盖掉 72% 的配对根本分不出高下。A1 只回答事实与格式对不对，不回答稿子是否更好；后者是盲评的职责，而盲评输了。

## 第二个案例：AC1 过了，所以评审一致

来自 `fixtures/case_replay_round9/std_6_1.json`（`measured`/`threshold` 节选；该文件还含 `n_matchups`、`n_scores`、翻号计数与裁判面板）：

```json
{
  "status": "FAIL",
  "measured": {
    "raw_agreement": 0.6818,
    "gwet_ac1": 0.6081,
    "spearman_rho": 0.3407,
    "min_pos_consistency": 0.4545
  },
  "threshold": {
    "raw_agreement": 0.8,
    "gwet_ac1": 0.6,
    "spearman_rho": 0.7,
    "min_pos_consistency": 0.8
  }
}
```

AC1 `0.6081` 过了 `0.60`，但 AC1 只回答「高于随机」。`raw_agreement` `0.6818` 没过 `0.80`、`spearman_rho` `0.3407` 没过 `0.70`、`min_pos_consistency` `0.4545` 没过 `0.80`：两位评审高于随机地一致，却仍然把稿件排出不同顺序。四个数字回答四个问题，一个过不等于通过。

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

`build_verdict.py` 消费目录下 19 个 `std_*.json`，通用最小契约为 `{"status": "PASS", "measured": {...}, "threshold": {...}}`；特殊项：`std_4_2_p1.json` 需 `p0_runtime_check` 与 `p1_status`，`std_5_2.json` / `std_6_4.json` 需 `p0_status`、`p1_status`、`status`，`std_6_1.json` 的 `eval_run_id`、`generator`、`judge_panel` 在存在时会带进 verdict，`std_5_1.json` 需 `measured.heldout_sha256_intact`。

```bash
python3 harness/build_verdict.py --artifacts-dir <产物目录> --out verdict.json
```

## 边界

- 仅公开标准、聚合门禁、跨族验真、泄漏扫描与去标识层；不含评测题目、参考正文、语料资产或模型输出。
- 标注**合成示例**的案例段落只作说明，不是稿件原文。
- 多端点盲评采集与各 `std_*.json` 审计器需由接入方自行提供；门禁保证确定性聚合，并拒绝缺失或格式错误的 artifact，但 `measured` 的值是否真实由审计器负责。
- 仅依赖 Python 标准库；MIT 协议见 [`LICENSE`](LICENSE)，声明见 [`NOTICE.zh-CN.md`](NOTICE.zh-CN.md)（[English](NOTICE.md)）。
