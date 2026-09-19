# 002 变更记录

[English](change.md) | 中文

本文件按用户明确要求建立，记录网关部署；002 整体计划尚未完成，不代表小程序已完成真实接入。

## CHG-001 — 服务器网关与 mux 中继

- 日期及授权：2026-09-18，边浩男要求在服务器创建网关并记录到最新 SDLC 的 change.md。
- 状态：网关联调部署完成；小程序接线、看板适配和正式微信登录另行验收。
- 代码位置：工作区 `/Users/bhn/Desktop/funny_project/dsh-miniprogram`，分支 `feat/miniprogram-adaptation`，模块 [apps/mobile-gateway](../../apps/mobile-gateway/README.zh.md)。
- 修改：复用已有 HTTP 网关，修复 RPC named-argument 封装；新增认证 mux 中继、401 握手单次重新登录、令牌失效断连、心跳和有界消息队列；增加仅回环监听且限时的开发认证。原 DSH 与 Caddy 配置未修改。
- 安全约束：开发模式要求显式 NODE_ENV、服务端固定 owner、随机 bootstrap 密钥和不超过 24 小时的到期时间；生产配置拒绝开发认证。密钥和 DSH cookie 不写入日志或文档。

### 实际部署

| 项目 | 地址或位置 |
| --- | --- |
| SSH | `root@123.56.81.22` |
| systemd | `dsh-mobile-gateway.service`，已启用，核验 active/running |
| 内部基址 | `http://127.0.0.1:8790`；8790 为实际端口，替代规格中暂定的 3090 |
| 健康检查 | `GET /mobile/v1/health` |
| 开发登录 | `POST /mobile/v1/auth/dev`，Authorization 使用 bootstrap Bearer；返回应用 token |
| 会话代理 | `POST /mobile/v1/rpc/session/list`，以及 create、prompt、cancel、page；使用应用 Bearer |
| 实时中继 | `ws://127.0.0.1:8790/mobile/v1/remote.mux`；Authorization 使用应用 Bearer |
| DSH 上游 | `http://127.0.0.1:3080` |
| 当前发布 | `/opt/dsh-mobile-gateway/releases/20260918-02`，current 符号链接指向此目录 |
| 配置 | `/etc/dsh-mobile-gateway.env`，root 可读写、0600；不在 Git 中 |

### 本地联调

在本机终端保持以下隧道运行；若本地 8790 已占用，更换命令左侧端口及客户端基址。

```sh
ssh -N -L 127.0.0.1:8790:127.0.0.1:8790 root@123.56.81.22
```

开发者工具使用 `http://127.0.0.1:8790`，WebSocket 使用 `ws://127.0.0.1:8790/mobile/v1/remote.mux`。本机地址不适用于真机。由授权操作者通过 SSH 在服务器配置文件中读取 bootstrap 凭据并放入本地私有联调配置，不发群、不提交、不打入生产包。调用开发登录取得的应用 token 同时用于 RPC 和 mux；bootstrap 密钥不能直接作为应用 token。

bootstrap 凭据初始化后约 23 小时失效，应用 token 最长一小时且不超过 bootstrap 到期时间。到期后需受控轮换配置；过期开发配置下重启会拒绝启动。正式上线改为微信认证并删除开发配置，补齐域名和 TLS。公网未开放 8790，也未配置公网开发登录路由；此处仅确认监听地址，未声称核验云防火墙。

### 验证证据

- `pnpm exec tsc -p apps/mobile-gateway/tsconfig.json --noEmit`：通过。
- `pnpm exec vitest run apps/mobile-gateway`：3 个文件、34 个测试通过，包含真实 WebSocket 中继、未授权拒绝、会话归属、撤销 token 后断连、cookie 失效重连和开发认证限制。
- `pnpm --filter @deepseek-ai/dsh-mobile-gateway build`：通过，产出自包含 gateway.cjs。
- 服务器 smoke：健康检查通过、无 token 的 RPC 返回 401、真实 session/list 成功（最终发布核验为 142 个会话）；workspace/follow、session/control、session/follow 均收到初始帧。未向模型发送新 prompt，未修改现有会话。
- 独立只读审查指出握手 cookie 刷新及缺失 Pong 检测两项问题；均已修复并复审，无剩余关键发现。审查者未独立重跑测试。

### 后续与回滚

针对源码、新测试和部署脚本的 lint，以及本次修改的三个文档配对检查通过。全仓 doc-sync 报告现有 Workspace 控制器的 `WorkspaceUploadRequest` 和 `WorkspaceUploadValue` 缺少文档类型映射；全仓 doc-sync 与 lint 在仓库构建完成前停止，不能记录为通过。网关源码与文档仍是本地 worktree 改动，尚未形成推送到远端的 Git 提交。

小程序界面仍需接网关并处理真实事件；看板 HTTP 数据适配器、完整模型生成/取消联调、正式 AppID、真机与原网页回归不由本次 smoke 代替。全部 002 验收完成前不得将其计划标记 completed。

首次发布需要停用时执行 `systemctl disable --now dsh-mobile-gateway.service`，保留发布目录和配置以便恢复。后续版本回滚切换 current 到记录过的兼容发布并重启网关；开发配置必须仍有效。网关重启会撤销所有内存 token，客户端重新登录。
