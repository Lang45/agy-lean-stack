# Swarm 执行细则

仅在进入多写作者合并、编写 `plan.json`、长来源分工或处置失配 worker 时按需读取。

## `plan.json` 与 Swarm Overview

首批 worker 添加完毕后（以及后续新增、改派 worker 或目标变化时），写入 `<appData>/brain/<conversation-id>/.system_generated/swarm/plan.json`，让 Swarm UI 右侧 Overview 准确呈现全局结构：

```json
{
  "goal": { "title": "重构并验证插件并发链路", "line": "拆分改造技能、规则与契约测试并全量核验。" },
  "tasks": {
    "skill-core": "编写 lean-swarm 核心技能与细则",
    "simplify-ref": "精简主任务规则与正向验证文档",
    "contract-test": "补齐清单白名单与零残留测试"
  },
  "threads": [
    {
      "id": "t-skills",
      "title": "重构插件规则与双技能",
      "goal": "落地原生 /swarm 与精简流程规范。",
      "tasks": ["skill-core", "simplify-ref"]
    },
    {
      "id": "t-verify",
      "title": "契约测试与插件核验",
      "goal": "确保测试全绿且语言服务器正常发现。",
      "tasks": ["contract-test"]
    }
  ]
}
```

规则：`goal.title` 简短概括（约 4–8 词），`goal.line` 一句话收口；`threads` 按**交付成果**划分为 1–6 组（绝不按人头分组），每个活跃 worker 必须归入其中一组；不在 `plan.json` 中写状态、阻塞或提问（UI 会自动从留言板读取）。Overview 已取代 narrator，不要再添加 `narrator` worker（除非用户点名要求）。若涉及前端/UI/视觉改动，须在相应 worker 的 `brief` 中指示按 `Screenshot: <absolute path> | <≤10 words>` 标注关键截图并保存在该 worker 自己的 `<appData>/brain/<conversation-id>/` 目录下。

## Worker 命名、分片与防孤儿边界

- `name` 仅允许小写字母、数字、`-`、`_`，以字母或数字开头，总长（含 `-<k>` 后缀）不超过 24 字符；不可使用 `all`、`coordinator` 或 `coordinator-*`。
- 同质多切片（如审查 4 个独立模块、修复 5 个独立文件）优先使用一次 `swarm(action:"add", name:"mod", workspace:"share", tasks:["src/a", "src/b", ...], brief:"...")` 批量启动，减少协调回合；独立切片默认不传 `fork`，仅当强依赖已有重度调研上下文时按需传入 `fork:"coordinator"` 或成员名。
- 普通 worker 默认禁止自行调用 `swarm(action:"add")` 派生下游 helper；因 `kill` 父 worker 不会级联清理其 helper，若确需派生须经协调器同意并由派出者自行负责合入和 `kill` 全部 helper，防止孤儿残留。

## `workspace: "share"` 合入、回退与先合后删铁律

1. 写作者 worker 在 `share` 独立工作副本中完成编码与自测后，在留言板回报**修改文件清单、核心差异定位、已运行检查及退出码**。非 Git/Hg 仓库目录或单写作者场景回退 `workspace:"inherit"`，严格按不重叠文件路径分工（同一物理文件禁止双写）。
2. 协调器核对修改范围未越界后，从该 worker 的 `share` 工作副本把改动合入/应用到协调器主工作区（共享热点文件如入口注册、配置文件、公共接口由协调器集中合并一次）。
3. 合入完成后，在协调器工作区运行受影响检查与综合验收；**确认无误后**才调用 `swarm(action:"kill", name:"...")` 释放该副本。未合入前绝对禁止 `kill`；**除非用户明确要求，严禁执行 `git push` 推送到远端**。

## 唯一长来源所有者与 `SOURCE_COVERAGE`

长文档、大型日志或跨文件规范只指派一位完整读取者；其结束汇报需附精炼覆盖收据，供协调器与下游切片直接复用：

```text
SOURCE_COVERAGE
source_identity: <仓库/文档/日志快照定位>
coverage: complete | partial
key_facts: <决定性结论与精确行号/锚点>
remaining_gap: <具名未覆盖缺口；无则写 none>
```

其他需要该材料信息的并行切片直接消费协调器转发的证据包，不重复全量通读；仅在快照变化、覆盖为 `partial` 或存在冲突时定向补读具名缺口。

## 配额切换与放弃失配结果

- **模型配额/容量受限**：先调用 `swarm(action:"models")` 查看可用模型，再确认目标 worker 处于 `waiting` 状态（必要时调一次 `swarm(action:"status")`；切换自身可省略 `name`），最后调用 `swarm(action:"model", name:"<worker>", model:"<target>")` 原地切换保留现有上下文并**说明切换原因**，绝不销毁重建。
- **否定并重做某个 worker**：若某 worker 方向错误或输出被用户明确否定，立即在留言板叫停该 worker；`share`/`branch` 副本尚未合入则直接 `kill` 丢弃（避免污染主工作区）；已合入主工作区的则依据调用前基线精确回退其所属范围，不整树回退覆盖其他 worker 的有效成果。
