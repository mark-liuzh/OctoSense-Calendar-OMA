# Security Policy / 安全策略

> 本仓库只发布**一个**东西：OctoSense 日历应用（应用 ID `com.oma.octosense.calendar`）。
> 下面说的「应用」「本项目」都指它。

## 支持的版本 / Supported versions

当前最新版本与**最近的稳定版**才收安全报告：

| 版本 | 状态 | 收报告 |
| --- | --- | --- |
| **v0.5.9** | 稳定版（Release，非 prerelease） | ✅ |
| v0.5.21 | 稳定版（Release，非 prerelease） | ✅ |
| v0.6.0 / v0.6.1 / **v0.6.2** | **测试版 / prerelease**（提前适配上游尚未发布的宿主服务） | ⚠️ 只收「测试版特有」的问题 |
| ≤ v0.5.8 | 历史版本 | ❌ 不收 |

**当前发布基准是 v0.6.2**（tag `v0.6.2`，2026-12-28），Release 标记为 prerelease。
它相对 v0.5.9 **有实质行为变化**（改期回滚语义、新建事件 UID 格式、快照落盘时机、
AI 排程发给模型的内容），并修复了 9 项 AI Scan 检出的安全问题 ——
详见 [`docs/RELEASE-NOTES-v0.6.2.md`](docs/RELEASE-NOTES-v0.6.2.md)。

⚠️ **v0.6.x 是测试版**：它适配的宿主服务（`clipboard.write` / `settings.open`）
在当前已发布的宿主（desktop v0.1.0-rc.6）上**还不存在**，应用会静默回落到旧路径。
如果问题在 **v0.5.9** 上不复现、在 v0.6.x 上出现，多半是宿主版本差异而非安全缺陷 ——
报告时请写明两个版本各自的表现。

## 怎么报告 / How to report

**用 GitHub 私密漏洞上报（Security Advisory）——优先走这条。**

仓库 **Settings → Security → Code security → Private vulnerability reporting**
的开关**已开启**（`private-vulnerability-reporting` 接口返回 `enabled: true`）。
本页面的「Report a vulnerability」按钮会出现，提交的内容只有仓库维护者可见。

> ✅ **当前状态：私密上报通道可用。**

**万一按钮不见了**（例如开关被误关或页面报错）：开一个**公开 issue**，但

- 标题只写一行概括，例如「安全：导入路径可越界读取本机文件」，**不要**贴 PoC 代码、
  复现脚本、payload 或 exploit 输出；
- 正文只写「这个疑似安全问题的细节不适合公开，希望走私密渠道，请给一个私密联系方式」；
- **先不要贴任何敏感信息**（真实凭据、真实邮箱、真实日程内容、未脱敏日志）；
- 收到回复后，再在私密渠道里补完整细节。

Issues 是公开的，任何人都能看到，且**不会自动删除**。

## 无论走哪条渠道，都请不要贴这些 / Never post these

| 不要贴 | 为什么 |
| --- | --- |
| OAuth code / access token / refresh token | 贴出来即等于泄露，任何人拿它都能访问你的账户 |
| 私钥、发布者密钥、签名文件 | 同上，且可能牵连发布链路的信任关系 |
| 真实账户的日历、邮件主题、联系人 | 应用的设计前提就是「日程不出设备」，你的真实数据不该出现在公开 issue 里 |
| 未脱敏的宿主日志 | 日志里可能带路径、账户标识或邮件片段 |
| 未脱敏的截图 | 可能含邮箱、姓名、行程 |

**要复现就用虚构数据**：造一段假的 ICS 文本、假的会议标题、假的邮箱。
应用的一切链路都不需要真实账户就能跑通。

## 影响范围 / What the app can reach

判断一个报告值不值得花时间，先看它落在哪一类：

| 面 | 事实 |
| --- | --- |
| 出网能力 | `manifest.json` 里 `network.hosts` **只有 2 个域**：`api.open-meteo.com`、`geocoding-api.open-meteo.com`，宿主沙箱按这份清单限制出网，应用**没有**连其它主机的能力 |
| 能力清单 | `capabilities` 共 4 项：`storage` / `net` / `model` / `mail`。**没有** `location`（不申请定位、不做任何自动定位） |
| 数据落盘 | 只写宿主分配的私有存储目录（上限 16 MiB）。不写系统日历、不写共享空间、不写应用之外的路径 |
| 数据外发 | **事件库不整体外发**。天气请求只带经纬度与日期；城市名只有你输入并点「应用」时才发；冲突改期的模型推理在你点「请模型给方案」后只拿**那一条**冲突的标题/权重/时长/规则建议（UID 以匿名占位符代替）；AI 排程在你点解析后发送你那句话经**本地脱敏**（邮箱/URL/长数字串）的文本；邮件只读列表元数据（`subject` / `sender` / `time`），**不读正文**、不读附件、不读收件人 |
| 剪贴板 | v0.6.x 起，导出后可一键写入剪贴板。**启动时的能力探测不会碰你的剪贴板**——探测用的是不合规参数（多传一个键），宿主在参数校验阶段就拒绝，不会真的写入 |
| 账号与登录 | **没有账户、没有登录、没有遥测、没有崩溃上报** |

完整口径见 [`PRIVACY.md`](PRIVACY.md)（逐项声明）与
[`THIRD-PARTY.md`](THIRD-PARTY.md)（第三方素材与署名）。

## 响应 / Response

**我们不承诺私密渠道，也不承诺响应时间。** 这是两个人维护的公开仓库，
没有安全值班人员。以下是我们实际会做的事：

1. 复现。复现不了的问题会被关掉，但**不会**被无视——会说明缺了什么信息。
2. 定级。影响本地数据、越权读取、或能让应用连到清单外主机的，我们认真处理。
3. 修复并发新版。修复走 `manifest.json` 的版本号 + 新 tag + 新 Release 的既有流程
   （见 `docs/RELEASE-NOTES-v0.6.2.md`）。
4. 披露。修复发布后，公开 issue 会说明「已修复、哪个版本修的」。

⚠️ **如果你需要的是「不公开」**：私密漏洞上报通道**是开启的**
（`Settings → Security → Code security → Private vulnerability reporting`），
请优先用上面的 Security Advisory 入口。只有该入口不可用时，才走「过渡办法」
（先开公开 issue 索取私密联系方式）。我们不会假装有私密渠道——但它确实存在。

## 范围之外 / Out of scope

| 不收 | 理由 |
| --- | --- |
| 上游宿主（OctoSense App Hub / `card-host`）自身的安全问题 | 那是上游仓库的事，请报给上游：<https://github.com/OctoSense-org/OctoSense-App-Hub/issues> |
| OctoSense App Flow / 脚本 API 设计问题 | 上游仓库：<https://github.com/OctoSense-org/OctoSense-App-Flow/issues> |
| Open-Meteo 接口自身的问题 | 第三方服务 |
| 没有实际影响的安全加固建议 | 可以开普通 issue 讨论 |
| 未经报告者同意的「公开披露」 | 我们不会把未修复的问题细节贴到别处 |

---

报告问题请开 issue：
<https://github.com/mark-liuzh/OctoSense-Calendar-OMA/issues>
