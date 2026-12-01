# Windows PowerShell 执行与清理契约

仅在下一步需要编写复杂 Windows PowerShell 命令、跨语言脚本或删除/清理文件时读取。短小且只有一层普通参数的命令直接运行，不额外套壳或预读本文件。

## 命令表达与退出码校验

1. **防转义优先**：含多层引号、嵌套 JSON、正则、反引号或多行脚本时，先用文件工具写成任务专属临时 `.ps1` 脚本（存放于会话 `scratch/` 目录，不混入源码仓库），再用 `Parser.ParseFile` 做语法预检，预检通过后直接以 `& $scriptPath` 执行。
2. **严禁拼接执行**：可执行文件、参数与路径分开传递，禁止拼字符串后调用 `Invoke-Expression`；路径优先使用变量与 `-LiteralPath`（注：PowerShell 5.1 的 `Join-Path` 不支持 `-LiteralPath`，可用 `[System.IO.Path]::Combine(...)`）。
3. **退出码必须显式核对**：调用原生程序后立即保存并同时校验 `$?` 与 `$LASTEXITCODE`；在有依赖的命令链中使用 `if (-not $? -or $LASTEXITCODE -ne 0) { throw ... }` 阻断后续依赖动作，不能用分号顺序执行或仅依赖 `$ErrorActionPreference` 掩盖非零退出码。
4. **Python UTF-8 强制**：在中文 Windows 环境下调用本插件脚本或 `unittest` 时，统一使用 `py -3 -X utf8 -B ...`，防止系统默认 GBK 代码页读取 UTF-8 Markdown 时解码失败。
5. **等待与超时唤醒**：预计 10 秒内完成的常规 `run_command` 给足 `WaitMsBeforeAsync`（5000–10000）避免无谓后台化；可能超过 10 秒的非常驻命令设置 `NotificationTimeoutSeconds`，以便长时间未结束时自动唤醒诊断。

## 清理脚本遇错即停与路径核验

1. 脚本顶部必须设置 `$ErrorActionPreference = 'Stop'` 与 `Set-StrictMode -Version Latest`；任何赋值、路径解析或边界校验失败立即停止，严禁吞错继续删下一个目标。
2. 禁止使用 `$HOME`、`$home`、`$Host`、`$PID` 作为临时变量名（PowerShell 变量名大小写不敏感），使用 `$cleanupTargetPath` 等专用名称。
3. **先列精确清单再核验边界**：只删除已明确核对的具体文件或目录，不凭名称猜想或通配符大范围递归删除；用 `[System.IO.Path]::GetFullPath(...)` 规范化并确认尾部分隔符边界，同时检查 `ReparsePoint` 属性拒绝符号链接与联接点越界。
4. **删除必进回收站**：所有文件与目录删除均通过 `Microsoft.VisualBasic.FileIO.FileSystem` 送入 Windows 回收站，不得不可逆永久销毁；日志留本地，仅汇报关键结果与核验状态。
