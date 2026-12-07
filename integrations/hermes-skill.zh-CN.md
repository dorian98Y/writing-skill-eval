---
name: writing-skill-eval
description: "验收写作管线或其评审打分是否可信时使用。"
---

# writing-skill-eval（瘦入口）

[English](hermes-skill.md) | 中文

本文件只是入口说明，实现不在此处。仓库：`writing-skill-eval`；本地默认路径 `~/projects/writing-skill-eval`。

## 何时用

- 有人声称「新版写作 SKILL/LLM 比旧版好」，要判断这个结论是否成立
- 要用 LLM 做同行评审、需要证明评审本身没有位置偏差或同族自评
- 写作管线要发版，需要一条明确的放行/拦截判据

## 三步

```bash
cd ~/projects/writing-skill-eval
bash run_demo.sh                      # 先确认框架本身可用：必须 DEMO PASSED (6/6)
python3 harness/build_verdict.py --artifacts-dir <你的 std_*.json 目录> --out verdict.json
```

`std_*.json` 由你自己的审计器产出，最小契约 `{"status","measured","threshold"}`。

## 判据（读 verdict 与退出码）

```
rc=0 + RELEASE_READY      P0 全绿、P1 全绿      -> 可发布
rc=0 + CONDITIONAL_PASS   P0 全绿、P1 恰 1 项 CONDITIONAL -> 可发布并标注
rc=1 + REJECT             其余                   -> 不许发布
```

## 硬规则

1. 不采信任何自报数字，只认 `measured` 与可复算证据。
2. 阈值只升不降；解释不了就写 `BLOCKED`，不许伪 PASS。
3. 盲评的裁判必须真跨模型族（`check_family_collision.py`），同 endpoint 即同族。
4. 平局计入分母；只报平均分会把劣势稀释成「基本持平」。

## 边界

不含评测题目、参考正文、语料与模型输出，也不含多端点采集端。要完整跑盲评，需自备题目与 API。
