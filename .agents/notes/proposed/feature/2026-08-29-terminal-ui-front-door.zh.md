# Agent Note: 终端 UI 入口

Status: proposed

[English](2026-08-29-terminal-ui-front-door.md) | 中文

## 问题

DeepSeek Harness 没有终端适配的交互式 UI。当前可运行 surface 包括 Web（服务于 host 之上的浏览器应用）、headless（一次性、非交互）、ACP（仅自动化）和 SDK JSON-RPC 传输（其 wire 上没有交互式审批通道）。在终端里工作的用户——编码 harness 的主要场景——必须离开终端才能观察运行、响应审批或回答模型提问。

仓库已有先例。`@deepseek-ai/dsh-tui` 是一个基于 pi-tui 的全屏入口，曾作为隐式 `dsh` 默认值交付；[显式配置入口决策](../../archived/simplification/2026-08-03-explicit-config-dsh-entrypoint.md)移除了隐式入口，[移除 TUI 包决策](../../implemented/simplification/2026-08-04-remove-tui-package.zh.md)删除了该包。两个决策都没有否定渲染器本身：该包死于缺少已交付组合和无人认领的维护面。两篇笔记都写明了终端前端回归所需满足的条件：具名产品或部署、显式包边界、具体交互提供方，以及组装后的生命周期与 transcript（文本记录）验收。本提案补上缺失的第一个条件——终端适配 UI 的具体产品需求——并设计其余三项。

## 提案

以**具名 profile** 而非隐式默认值的形式重新引入终端入口，直接满足归档的复活条件：

- **具名入口。** 在 `packages/boot/app-boot` 的 `PROFILE_TEMPLATES` 中新增 `tui`，作为与 `web`、`headless` 并列的第三个自动初始化 profile 模板，并在启动器中提供与 `dsh web` 并列的 `dsh tui` 别名。应用自有旗标（`--resume <session>`、`--session <id>`）由 bundle 通过 `dsh-cmdline` 声明，遵循[应用自有命令行决策](../../implemented/architecture/2026-08-06-app-owned-command-line.zh.md)。
- **包边界。** 新组 `packages/tui/` 持有入口插件 `@deepseek-ai/dsh-tui`：仅负责终端输入与呈现。agent 生命周期、会话持久化、工具执行和面向模型的提问工具保持为独立的组合条目，如[归档的 front-door 笔记](../../archived/feature/2026-07-17-dedicated-full-screen-tui-front-door.md)所要求。`packages/bundle/tui/` 中的 bundle `@deepseek-ai/dsh-tui-app` 骑在 `dsh-base` 之上，挂载入口插件与交互适配器；不挂载 Host、HTTP 服务器、Web runtime 或浏览器插件。
- **具体交互提供方。** bundle 注册[interaction 组](../../../../packages/interaction/README.zh.md)定义的适配器：经 `ctx.approval` 的审批对话框、经 `ctx.userQuestions` 的键盘问题面板、经 `ctx.commands` 的斜杠命令，以及经 `ctx.permissionPresets` 的权限预设。
- **组装验收。** PTY 驱动的无密钥终端状态快照套件钉住 transcript、审批、提问与 resume 流程；录制的长会话 fixture 钉住延迟预算（见下）。

一个已配置会话拥有 transcript 与编辑器，沿用自归档的 front-door 笔记。

## 组合

`tui` profile 组合 `dsh-base` 加 `dsh-tui-app`。bundle 的 patch 供给与 headless bundle 平行的编码 persona 和工具模式配置行，挂载入口插件，并插入交互适配器。插件等待预先创建的根 agent（host 供给生成或恢复的 `SessionId`），仅在该 agent 存在后进入全屏模式，并在屏幕接管之前报告 `agent-loop/config-start-failed`。退出（`/exit`、`/quit`、空闲时的 Ctrl-C）取消进行中的轮次、等待空闲，并经启动器提供的 `ctx.appExit` 钩子恢复终端。

## 渲染与终端所有权

transcript 从 append-origin 会话事件重建，因此恢复的历史与实时历史一致，被压缩的区间保持在单个标记之后可读。assistant markdown、推理与围栏代码以隐藏标记的方式渲染；最新的 `todo/write` 计划与 token 总量呈现在状态 surface 中。工具卡片只通过[呈现词汇](../../../../packages/core/tools/src/presentation.ts)渲染——每个工具定义的 `presentCall`/`presentResult`（`generic`/`terminal`/`diff`/`search`/`read`/`web`，外加 `locations`）——没有任何按工具名的分支；长卡片主体采用可配置的头/尾预览，一个控件展开或折叠所有卡片。流式 `assistant/chunk` 事件在渲染前合并。

终端所有权规则沿用归档笔记：stdin 与 stdout 必须都是 TTY，否则插件明确报错；所有显示文本（模型输出、会话数据、诊断）在到达渲染器前将换行符以外的 C0/C1 控制字符转义为可见形式；只有入口产生 ANSI；palette 使用标准 16 色前景加反显选区，明暗主题由宿主终端决定；`color: false` 移除样式；启动失败与资源释放时恢复终端。

## 框架选择

`@earendil-works/pi-tui` 的当前版本，先不引入补丁；任何必要的修复都向上游提交，或按补丁政策做窄化重打。这个仓库自己的测量决定了该选择：在 196k 事件会话（2.2k 步、1.8k 工具卡片）上，归档 TUI 经[长会话渲染成本修复](../../archived/bug-fix/2026-08-03-tui-long-session-render-costs.md)后达到 17 ms 中位按键回显，resume 成本由一次性布局主导——即按组件按宽度键控的行缓存加共享步计时器。pi-tui 的按组件缓存约定正是为这类负载而生。Ink 的 React reconciler 在大 transcript 树上每次按键都重渲染，会在 memoization 层以更大的面重建同样的缓存问题。手写渲染器不删除任何自有代码，反而重造差分绘制与浮层。

## 从归档实现恢复

先前的实现可从 git 历史恢复（`10bb9cbf4a^:packages/ui/tui`，23 个源文件与 54 个测试文件，含 PTY harness），作为移植参考——而非整体继承。移除笔记要求终端前端从其真实的宿主与交互需求出发：SDK 脚手架、打过补丁的 pi-tui 产物和 onboarding 欢迎资产不回归，每个移植模块都对照今天的 seam 重新落地（会话投影、交互服务与 agent 服务自移除后都已变动）。卡片缓存与步计时器作为具名契约连同其测试一起移植。

## 考虑过的替代方案

- **经 SDK JSON-RPC 传输的进程外 TUI。** 现阶段否决：wire 的 server→client 请求通道是死能力，审批流被明确预留到未来，提问与审批今天无法到达远程客户端，而且客户端要重建进程内可直接取自日志的 transcript 投影。一旦协议增加审批请求，这仍是自然的远程接入 surface。
- **骑 ACP。** 否决：ACP 在本仓库中的定位是仅自动化；交互式人类 surface 在其契约之外。
- **维持 Web -only。** 否决：它不回答终端需求，且无浏览器的会话（SSH、远程开发容器）完全没有交互 surface。
- **复活 out-of-tree 的 turtle-ui 应用。** 否决：该仓库已不可解析，而且 out-of-tree 应用无法承载移除条件所要求的组装快照与生命周期验收；组合验收将游离于评审之外。
- **整体继承归档实现。** 被移除笔记本身否决：它依赖的入口与 SDK 工具链已删除，不加审视的继承会把未使用的 surface（SDK 选项、onboarding 资产、打过补丁的依赖）重新交付。
- **手写 ANSI 渲染器。** 依维护依赖优先原则否决：它重造框架自有、且归档性能工作已经调优过的差分绘制、浮层与光标状态。

## 验收标准

- `dsh --profile tui`（及 `dsh tui`）自动初始化 `tui` profile，并在 macOS 与 Linux 上经 `dsh-base` 启动交互式会话；任一数据流不是 TTY 时，在任何模型调用之前明确报错并给出用法指引。
- `--resume <session>` 从会话日志重建 transcript；无密钥终端状态快照断言同一事件序列下渲染结果与实时视图一致，包括压缩标记。
- 工具卡片只从呈现词汇渲染；一条不变量测试证明合成工具呈现的 `diff` 卡片无需改动渲染器、没有任何按工具分支即渲染为 diff。
- 工具执行期间产生的审批以键盘对话框呈现并经 `ctx.approval` 路由；排队的问题渲染问题面板，答案经既有服务落入会话日志；斜杠命令经 `ctx.commands` 派发而不经过模型轮次。
- PTY 驱动的无密钥快照套件在 CI 中回放 transcript、审批、提问与 resume 流程；fixture 在 macOS 与 Linux 上运行。
- 长会话预算在录制 fixture 上成立：按键回显保持在低数十毫秒，resume 由一次性布局主导（归档基线：196k 事件 → 17 ms 回显，prompt-ready 在一次性布局加加载之内）。
- Windows 或者通过 `pnpm run check:windows-wine`，或者包 README 记录该限制；参考而非继承[历史 Windows 笔记](../../archived/feature/2026-07-20-windows-tui-support.md)。
- 全部标准门禁随新组与新 bundle 通过：typecheck、lint、hygiene、`src` 逐文件 100% 覆盖率、doc-sync 以及重新生成的模块图。

## 风险

- **维护面回归。** 移除的触发条件是没有部署的产品级前端；具名 profile 本身就是为其提供依据的部署，而同样的显式边界保证：若使用量不成气候，未来的移除依然廉价。
- **pi-tui 上游变动。** 固定版本，升级时重新验证，任何补丁都保持狭窄并按补丁政策记录；归档笔记表明无补丁升级是目标状态。
- **按键延迟回归。** 按宽度键控的卡片缓存与共享步计时器是带测试的契约；新的 mutator 必须使缓存失效，由移植的缓存测试钉住。
- **UI 代码的覆盖率门禁。** 决策逻辑放在纯模块（投影、缓存、计时器）；渲染组件保持薄；PTY 快照 harness 承载逐文件门禁无法表达的组装 surface。
- **滑向 onboarding 打磨的范围蔓延。** 横幅、欢迎画与首次运行流程不进入第一个里程碑；归档笔记保留了这些想法，供后续迭代取用。
