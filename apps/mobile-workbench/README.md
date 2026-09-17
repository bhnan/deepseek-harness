# @deepseek-ai/dsh-mobile-workbench

DSH 随身工作台的微信小程序前端(`docs/001-mobile-workbench/`):Taro 4 + React 18 + TypeScript,WeChat 目标 only —— 第一版不构建 H5,不改现有 PC 与手机浏览器入口。

## 当前切片状态

本切片按交付计划第 6 阶段运行在**合成数据**上,尚未连接移动网关:

- 会话抽屉:按项目分组、新建、切换(真实 DSH 会话接入后由 `workspace/follow` 提供分组)
- 底部三 Tab:交易看板(合成净值走势 Canvas 折线 + 持仓列表)、教学日历、成长档案(后两者为占位,等待外部 8787/8797 应用适配器)
- 常驻 composer:会话上下文标签 + 草稿;会话展开为底部 sheet,可全屏
- 状态机不变量(见 `src/state/workbench.ts`,纯函数、有单元测试):看板选择与会话选择相互独立;草稿按会话隔离;流式 chunk 按 会话+消息 路由,切换会话不丢正在进行回复,关闭聊天不取消运行

## 开发

```sh
pnpm install
pnpm --filter @deepseek-ai/dsh-mobile-workbench build:weapp   # 产出 dist/,微信开发者工具导入该目录
pnpm --filter @deepseek-ai/dsh-mobile-workbench dev:weapp     # watch 模式
pnpm vitest run apps/mobile-workbench                          # 状态机单元测试
npx tsc --noEmit -p apps/mobile-workbench/tsconfig.json        # 类型检查(不在根 host/client face 内)
```

`project.config.json` 的 `appid` 为占位 `touristappid`;正式 AppID、域名白名单与发布流程是需求文档列明的外部前置条件。`libVersion` 固定 `2.33.0`:基础库 3.17.x 与 `miniprogram-automator` 0.12 的 Element API 不兼容(查询永久挂起),2.33.0 是自动化验证可用的版本。webpack 固定 `5.91.0`(与 `@tarojs/webpack5-runner` 的精确依赖一致,更新 webpack 会让其 ProgressPlugin 选项校验失败)。

## 模拟器自动化验证(已跑通)

前提:微信开发者工具已装且登录,`设置 → 安全设置 → 服务端口` 开启(首次 `cli` 调用会交互式询问)。验证链路:

```sh
pnpm --filter @deepseek-ai/dsh-mobile-workbench build:weapp
/Applications/wechatwebdevtools.app/Contents/MacOS/cli auto \
  --project "$PWD/apps/mobile-workbench" --auto-port 9420
# 另一进程: npm i miniprogram-automator 后连接 ws://127.0.0.1:9420,
# reLaunch 页面 → 截图(canvas 图表)→ element.tap 抽屉选会话 →
# element.input 输入 → tap 发送 → 等流式完成 → 切 Tab 断言会话标签不变
```

2026-09-17 已验证:抽屉分组选择、composer 输入与发送、流式回复渲染、切看板后会话保持、canvas 净值折线渲染。真机(软键盘 `adjustPosition`、前后台切换、iOS/Android canvas 差异)仍需预览验证,依赖正式 AppID。

## 后续接入点

- `src/data/synthetic.ts` 是网关接入前唯一的假数据源;替换为 `apps/mobile-gateway` 的 `/mobile/v1/auth/wechat` + `/mobile/v1/rpc/*` 调用
- 发送流程替换为 `session/prompt`(携带 client-minted `requestId` 做重试去重);流式替换为 `session/follow` 的 mux 通道(网关侧增量为流中继)
- 工具审批策略在连接真实会话前单独定义;移动端无法完成的审批显示阻断并引导回桌面
