# 微信小程序接入 DSH：官方约束调研

范围：仅核对微信官方开发文档中的小程序网络、登录、实时传输和 `web-view` 限制；未检查服务器状态，也未修改应用代码。

## 结论

可以做，但不是把现有 DSH 服务的 IP 地址直接放进小程序。生产路径应是“原生小程序 UI + HTTPS/WSS 网关 + 微信登录后的应用会话”。现有网页可用 `web-view` 做移动端验证，却不适合长期承担实时对话。

## 官方要求

- 小程序只能通信到后台配置的域名：请求为 `https`、Socket 为 `wss`；不能填写 IP 地址或 `localhost`，配置域名必须完成 ICP 备案。[网络](https://developers.weixin.qq.com/miniprogram/dev/framework/ability/network.html)
- TLS 证书必须有效、受系统信任、匹配域名、含完整信任链，并支持 TLS 1.2 或更高；iOS 不接受自签名证书。[网络](https://developers.weixin.qq.com/miniprogram/dev/framework/ability/network.html)
- `wx.login` 返回短期 `code`（官方 API 标为五分钟）；后端用 `code2Session` 换取 `openid`、可选 `unionid` 和 `session_key`，再签发自己的应用会话。`session_key` 不得下发给客户端，`code` 只能使用一次。[小程序登录](https://developers.weixin.qq.com/miniprogram/dev/framework/open-ability/login.html) · [wx.login](https://developers.weixin.qq.com/miniprogram/dev/api/open-api/login/wx.login.html)
- 小程序没有记录浏览器式 `EventSource` API，但 `wx.request` 支持 `enableChunked`，`RequestTask.onChunkReceived` 可接收 `ArrayBuffer` 分片。因此可自行解析 SSE 帧，但需处理 UTF-8 与跨分片边界。[wx.request](https://developers.weixin.qq.com/miniprogram/dev/api/network/request/wx.request.html) · [onChunkReceived](https://developers.weixin.qq.com/miniprogram/dev/api/network/request/RequestTask.onChunkReceived.html)
- `wx.connectSocket` 建立 `wss` 连接，微信推荐用 `SocketTask` 管理每条连接的生命周期；对于提示词、流式回复、取消和重连，WSS 网关比直接复用 SSE 更合适。[wx.connectSocket](https://developers.weixin.qq.com/miniprogram/dev/api/network/websocket/wx.connectSocket.html)
- `web-view` 只能加载已配置的业务域名，个人主体小程序不可用；它会铺满页面，每页仅一个实例，且网页和小程序只能通过微信 JSSDK 通信。`postMessage` 只在特定生命周期时点送达，不能充当实时通道。[web-view](https://developers.weixin.qq.com/miniprogram/dev/component/web-view.html)

## 建议的结构

用已备案的公网域名和受信任 TLS 证书对外提供专用 HTTPS API 与 WSS 网关；网关在服务端访问 DSH，并将微信身份换取的应用会话映射到被授权的 DSH 会话。这样小程序不持有 DSH 管理凭据，且移动端协议与现有网页 UI 独立演进。
