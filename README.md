# agy-lean-stack

面向 Google Antigravity（AGY）原生多代理架构的高效并发编排与主任务精简插件。

## 为什么为 Antigravity 单独重构

本插件在吸收精简工程方法论的基础上，彻底切除了与 Antigravity 运行时不兼容的设计（如外部 SQLite 台账脚本、静态 TOML 角色表、人工型号费率基线、手写历史继承参数与逐轮自证门槛），全面适配 Antigravity 原生能力：

- **原生 `/swarm` 编排引擎**：以原生 `swarm` 工具（`title`、`add`、`tasks` 批量分片、`model`、`kill`）替代手工单线程拉起，并联动 `swarm_pane` 写入 `plan.json` 驱动右侧 Swarm Overview 面板。
- **原生工作区并发隔离与回退**：仓库内写作者与构建任务直接使用 `workspace: "share"` 获得独立工作副本，避免物理文件冲突；纯只读调研、审查与核验保持 `workspace: "inherit"`，零拷贝开销；非版本库目录或单写作者场景回退 `inherit` 并按不重叠文件路径隔离。
- **无收益论证门槛与默认同轮并发**：只看质量与总任务完成时间两项原则，取消收益论证门槛，按独立边界拆成轻中型切片在同一回合批量派出，同时保持“协调器留一条实质主线 + 工具优先”。
- **流式唤醒、热切模型与停滞兜底**：基于原生 Reactive Wakeup 事件驱动汇合，先完成的结果立即解锁并派发下游切片，不再轮询等待；`waiting` 状态下可原地 `swarm(action:"model")` 热切模型；长命令通过 `NotificationTimeoutSeconds` / `schedule` 兜底停滞诊断；`kill` 前严格先合并采纳 `share`/`branch` 产物且不擅自 `git push`。
- **Antigravity 生态无缝衔接**：尊重 `browser`（`Model: "flash"` + `BROWSER_HOST_FACTS`）、`image-generator`、`run_workflow` 及 `agy-fast` 批处理工具，避免把大量截图直接读入主协调器长会话造成缓存失效。

## 目录结构

```text
agy-lean-stack/
├── plugin.json                              # 官方白名单清单
├── README.md                                # 插件说明
├── rules/
│   └── AGENTS.md                            # 轻量常驻路由锚点（< 3 KB）
├── skills/
│   ├── lean-swarm/                          # /swarm 并发编排技能
│   │   ├── SKILL.md
│   │   └── references/
│   │       ├── swarm-execution.md           # share 合并、plan.json、证据包与撤销细则
│   │       └── windows-exec.md              # Windows PowerShell 稳健与回收站清理契约
│   └── lean-simplify/                       # 主任务精简与验收技能
│       ├── SKILL.md
│       └── references/
│           ├── verification.md              # 并发窄验证与正向业务链
│           └── anti-overengineering.md      # 日常代码精简与过度工程边界
└── tests/
    └── test_plugin_contract.py              # 清单、链接锚点与零残留自检测试
```

## 两个平行技能

| 技能 | 适用场景 | 入口 |
| --- | --- | --- |
| `lean-swarm` | 多切片并行研发、大规模调查、多轴代码审查、`/swarm` 协调与并发测试 | [lean-swarm](skills/lean-swarm/SKILL.md) |
| `lean-simplify` | 最小完整实现路径、多目标推进交付、正向业务链验收与反过度工程 | [lean-simplify](skills/lean-simplify/SKILL.md) |

## 自检测试

```powershell
py -3 -X utf8 -B -m unittest discover -s tests -v
```
