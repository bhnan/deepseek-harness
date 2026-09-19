# 终端 UI 入口实施计划

[English](2026-08-29-terminal-ui-front-door.md) | 中文

**目标：** 交付具名 `tui` profile：DeepSeek Harness 的全屏、终端适配交互式 UI，提案见 [.agents/notes/proposed/feature/2026-08-29-terminal-ui-front-door.zh.md](../../.agents/notes/proposed/feature/2026-08-29-terminal-ui-front-door.zh.md)。

**架构：** 新组 `packages/tui/` 中的 `@deepseek-ai/dsh-tui` 入口插件（仅终端输入与呈现），由骑在 `dsh-base` 之上的 `@deepseek-ai/dsh-tui-app` bundle 组合，作为第三个 `PROFILE_TEMPLATES` 条目自动初始化。transcript 从 append-origin 会话事件渲染；工具卡片只从 `presentCall`/`presentResult` 呈现词汇渲染；审批、提问与命令流经既有 `interaction/` 服务。渲染器为 `@earendil-works/pi-tui`（先不引入补丁）。归档实现（git `10bb9cbf4a^:packages/ui/tui`）是移植参考。

**参考恢复（Task 1 之前）：** 只读导出归档树供移植：`git archive 10bb9cbf4a^ packages/ui/tui | tar -x -C /tmp/dsh-tui-reference`。

---

### Task 1：包、bundle 与 profile 骨架

**文件：**
- 创建：`packages/tui/tui/package.json`、`tsconfig.json`、`tsdown.config.ts`、`src/index.ts`
- 创建：`packages/tui/README.md`（+ `.zh.md`、`.i18n.yaml`）、`packages/README.md` 中的组行
- 创建：`packages/bundle/tui/package.json`、`cordis.patch.yml`、`tsconfig.json`、`src/invariant.ts`
- 创建：`packages/bundle/tui/README.md`（+ `.zh.md`、`.i18n.yaml`）
- 修改：`packages/boot/app-boot/src` — 在 `PROFILE_TEMPLATES` 中加入 `tui`
- 修改：`apps/cli/src` 中的启动器别名表 — `dsh tui` → `--profile tui`

**步骤：**
1. 仿照 `packages/bundle/headless` 的解剖结构搭建两个包（manifest 的 `dsh.bundle.patch` 声明、ESM、workspace 依赖）。bundle patch 在 `dsh-base` 之上插入入口插件配置行（config `{}`），并经 `dsh-cmdline` 声明应用自有旗标（`--resume`、`--session`）。
2. 在 `PROFILE_TEMPLATES` 加入 `tui` 并加启动器别名；非 TTY 的 stdin/stdout 在插件激活时明确报错并给出用法指引。
3. workspace 通配已覆盖 `packages/*/*`；运行 `pnpm install`；若门禁要求，重新生成服务目录与模块图。

**验证：** `pnpm run build && pnpm dsh --profile tui` 在非 TTY 管道上带用法诊断明确报错；`pnpm run typecheck && pnpm run hygiene` 通过。

### Task 2：transcript 投影（纯模块）

**文件：**
- 创建：`packages/tui/tui/src/projection/*.ts`（append-origin 重建、markdown/代码块、计划、token 总量、压缩标记）
- 创建：`packages/tui/tui/tests/projection/*.spec.ts`

**步骤：**
1. 对照今天的 `SessionEventMap` 移植投影；以 append-only 日志为输入（`seq = log length` 契约）；流式 `assistant/chunk` 事件合并进打开中的消息。
2. 工具卡片只从 `presentCall`/`presentResult` 视图派生；添加合成工具不变量测试（`diff` 卡片无需改渲染器即渲染为 diff）。
3. 断言回放等价：同一事件序列 → 相同视图模型，实时与恢复皆然。

**验证：** `pnpm vitest run packages/tui` 通过，含合成工具不变量与回放等价测试。

### Task 3：渲染器移植 — transcript、卡片、缓存、计时

**文件：**
- 创建：`packages/tui/tui/src/components/*.ts`（transcript、工具卡片、对话框、主题、文本）
- 创建：`packages/tui/tui/src/chat/timing.ts`（共享步计时器）
- 创建：`packages/tui/tui/tests/transcript-card-cache.spec.ts`、`timing-tracker.spec.ts`

**步骤：**
1. 移植带按宽度键控行缓存的卡片组件；每个状态 mutator 都使缓存失效（移植的缓存测试钉住该契约）。
2. 移植 `StepTimingTracker`（O(events) 共享扫描）；footer 永不重放日志。
3. 移植 C0/C1 显示转义与 16 色 palette（含 `color: false`）。

**验证：** 聚焦 spec 通过；在合成 1.8k 卡片 fixture 上的按键回显微基准保持在低数十毫秒。

### Task 4：交互适配器 — 审批、提问、命令

**文件：**
- 创建：`packages/tui/tui/src/chat/questions.ts`、审批对话框适配器、命令 surface
- 创建：`packages/bundle/tui/src/index.ts` — 在 `ctx.approval`、`ctx.userQuestions`、`ctx.commands`、`ctx.permissionPresets` 上注册适配器
- 创建：PTY harness（`tests/pty-harness.ts`）+ 脚本化 LLM fixture（`tests/fixtures/`）

**步骤：**
1. 审批请求以键盘对话框呈现；决定经 `ctx.approval` 路由并落入会话日志。
2. 排队的问题渲染左下问题面板（编号选项、批量进度）；答案经既有服务送达。
3. 斜杠命令经 `ctx.commands` 派发而不经模型轮次；`/exit` 取消进行中的轮次、等待空闲、经 `ctx.appExit` 恢复终端。

**验证：** PTY 驱动的 spec 无密钥地断言 对话框 → 决定 → 日志记录结果 路径与命令路径。

### Task 5：会话身份 — resume、模型选择器、状态

**文件：**
- 创建：`packages/tui/tui/src/chat/resume.ts`、`model-command.ts`、`tokens.ts`
- 修改：`packages/bundle/tui/cordis.patch.yml` — 接线 resume 启动提供方

**步骤：**
1. `--resume <session>` / `--session <id>` 播种预创建的 agent；transcript 在编辑器解锁前从日志重建。
2. `/model` 将参考性的 `ctx.llm` 目录渲染为可过滤选择器；agent 作用域 waterfall 为每步快照 provider/model/reasoning-effort 目标。
3. `/status` 从日志折叠生命周期计数、用量桶、KV 缓存命中率与 `tokenMeter` 上下文占用。

**验证：** 无密钥 resume 快照断言 渲染 transcript == 实时视图；`/status` 输出由快照钉住。

### Task 6：快照套件与性能预算

**文件：**
- 创建：`packages/tui/tui/tests/tui.snapshot.ts` + `tests/snapshots/**` 预期输出
- 创建：录制的长会话 fixture manifest

**步骤：**
1. 录制终端状态快照（脚本化 LLM，macOS/Linux 安全的 fixture）；refresh 是唯一的 golden 写入者；缺失回放 golden 时连同重新生成命令一起失败。
2. 录制长会话 fixture（目标规模：≥100k 事件）；延迟预算作为断言钉住，而非基准脚注。

**验证：** `pnpm run test:snapshot -t tui` 在 CI 中无密钥回放；延迟断言本地通过。

### Task 7：文档、门禁与平台矩阵

**文件：**
- 修改：`packages/tui/tui/README.md`（+zh）— 配置、命令、模型可见效果、限制
- 修改：`docs/architecture.md` 扩展表中的终端入口行（若组合新增一行）
- 修改：`packages/bundle/tui/README.md`（+zh）— 组合描述

**步骤：**
1. 填写双语 README；将两个包加入 Model Experience / 限制门禁的预期。
2. 运行完整的 pre-push 检查集：`pnpm run typecheck && pnpm run lint && pnpm run test && pnpm run test:snapshot && pnpm run build && pnpm run hygiene && pnpm run doc-sync`。
3. Windows：运行 `pnpm run check:windows-wine` 或在包 README 中记录该限制。

**验证：** 全部门禁绿；提案笔记在同一 PR 中按格式要求的重写从 `proposed/` 移入 `implemented/`。
