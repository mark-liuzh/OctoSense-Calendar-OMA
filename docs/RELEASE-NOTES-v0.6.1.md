# OctoSense 日历 v0.6.1 发布说明

> ⚠️ **本版是「测试版 / 提前适配版」** —— 发版时必须向用户讲清楚这一点。
>
> - **为什么发测试版**：v0.6.x 的全部内容是「适配上游 main 新增的宿主服务」，
>   而这些服务在**当前已发布的宿主 rc.6 上还不存在**。先发出来是为了
>   (a) 让人提前用上新能力，(b) 把适配代码交给真实用户先跑一遍。
> - **在 rc.6 上没有任何行为变化**：探测不到服务就静默回落到旧路径。
> - **建议用户继续使用更新前的稳定版本（v0.5.9）**；本版仅供尝鲜与反馈。
>
> **四处同步**（`tools/version_gate.py` 门禁盯着，缺一处即红）：
> 1. `bundle/listing.json` → `subtitle` 前缀「【测试版】」（商店列表页可见）
> 2. `bundle/listing.json` → `description` 开头（商店详情页可见）
> 3. `bundle/listing.json` → `release_notes` 开头（商店详情页可见）
> 4. `bundle/main.splash` → 关于页黄色横幅 + 版本行（应用内可见）
>
> 发布稳定版时四处一并摘掉。

日期：2026-12-21 · 基线：v0.5.21（tag `v0.5.21` → `7267275`）
主题：**新宿主服务适配** —— 上游 OctoSense main 新增的三个宿主服务提前适配，rc.6 上自动回落

## v0.6.1 相对 v0.6.0 的唯一变化：发布件身份机制

**功能零改动**（应用行为、能力声明、ICS 往返判定全部不变），
改的是**发布件的身份机制**：

| 项 | v0.6.0 | v0.6.1 |
|---|---|---|
| `integrity.signature` | 有（`key_id: OMA` 的 Ed25519 签名） | **无** |
| 发布方身份 | 发布者密钥（catalog v14 时代的方式） | **GitHub 证明（`publisher-github-v1` / ADR 0002）** |
| 本地准入检查 | `hub check bundle --publisher-key OMA=…` | `hub check bundle --allow-unsigned --publisher-key OMA=…` |
| 能否跑出 attested pack | **否** | 是 |

**为什么必须改**：App Hub 的 `publisher-prepare` 明确拒绝对**已签名的**清单做 prepare ——
源码 `crates/app-hub/src/publisher_tools.rs`：

```rust
if m.integrity.signature.is_some() || …github.attestation.is_some() {
    return Err("sealed release cannot be prepared or restamped; prepare an unsigned new version".into());
}
```

⇒ 带旧签名的 bundle 跑 GitHub Actions 时直接失败（实测 run `50709087936`：
`Check final files and prepare their signing subject` 步骤退出码 1）。

**为什么用新版本号而不是改 v0.6.0 的 tag**：App Hub 的官方规则是
「Never move, delete or recreate a pushed tag; a correction needs a higher version
and a new tag」（`docs/SUBMITTING.md`）。⇒ 保留 `v0.6.0` 原样，发 `v0.6.1`。

**历史更新链不受影响**：v0.5.21 及以前的版本仍带 `key_id: OMA` 签名；
本应用此前从未被 App Hub 目录收录（catalog 里只有 ymote 的 6 个样例应用），
所以切换发布者身份机制不会断掉任何已收录的更新链。

## 发布件

| 项 | 值 |
|---|---|
| Commit | `3da4f256e48dada196e77fb399d68845c74f97ef`（main） |
| Tag | `v0.6.1`（已推送） |
| Release | https://github.com/mark-liuzh/OctoSense-Calendar-OMA/releases/tag/v0.6.1 （**prerelease**，符合「测试版」定位） |
| Zip | `octosense-calendar-0.6.1-bundle.zip` · 2,788,286 bytes（22 files） · sha256 `1a93f945fa77134d84ebbb516571c5733b4a355217a2c3b06d2721e4e2c0fec1` |
| Release pack | `app.bundle.pack.json` · sha256 `98f9d1f227ae74ea664aca746f311d1eff9a10cb9c093f396e9462397639a056`（远端下载实测一致 ✅，与 `release-receipt.json` 相同） |
| Attested manifest | `octosense-app-manifest.json` · 带 `integrity.github` + `requires: ["publisher-github-v1"]` |
| Workflow run | https://github.com/mark-liuzh/OctoSense-Calendar-OMA/actions/runs/50710748410 （**success**） |
| App Hub 提交 | [#234](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/234) 评论 id `7899181176`（issue 标题与 Version 字段已更新为 v0.6.1） |
| Bundle blake3 | `216ae2b44cf953eeb0f9d73383a74076ca1cdbbb7d3db2656e1a76367f608d81` |
| 发布方身份 | **GitHub 证明（`publisher-github-v1`）** —— 自 v0.6.1 起**不再使用发布者密钥** |
| Publisher key id | 无（旧版本 v0.5.21 及以前用 `OMA`，那条更新链不受影响） |
| 准入检查 | `hub check bundle --allow-unsigned --publisher-key OMA=46b11cc1…` → **PASSED**（2026-12-21；一条 unsigned warning，findings 为空） |
| capabilities | `["storage", "net", "model", "mail"]`（**不变**，不含 `location`） |
| network.hosts | `["api.open-meteo.com", "geocoding-api.open-meteo.com"]`（**不变**） |

## 一、本版主题

上游 `OctoSense-org/OctoSense` 的 **main** 分支（领先 rc.6 337 commits）给脚本应用加了三样宿主服务。
但**已发布的宿主仍是 desktop v0.1.0-rc.6**（2026-10-11），这三个服务 **rc.6 全都没有**：

| 服务 | 上游位置 | 用途 |
|---|---|---|
| `clipboard.write` | `crates/shell/src/app_clipboard.rs` | 一键复制文本 |
| `settings.open` | `crates/shell/src/app_settings_link.rs` | 跳到 AI Providers 配置模型 |
| `window.fullscreen` | `crates/shell/src/app_fullscreen.rs` | 窗口全屏 |

⇒ 本版做「**有就用、没有就回落**」的适配：**rc.6 上的行为与 v0.5.21 完全一致**，
换到更新宿主后自动获得新能力，不需要再改一版。

## 二、用户能感知的变化

### 2.1 一键复制 ICS

点「↓ 导出」后，若宿主支持 `clipboard.write`，ICS 文本自动进剪贴板，状态条直接说
「已复制 N 个事件的 ICS 到剪贴板」。

宿主要求「最近 5 秒内在应用**自身窗口**内按下过」（`ACTIVATION_SECONDS = 5.0`），
而**导出本身就是一次点击** —— 所以点导出即可复制。

### 2.2 手动复制路径永远保留

文本**照样先灌进输入框**（页面中段立刻可见），一键复制只是锦上添花。
宿主没有该服务、或这次调用被拒（宿主要求刚点过 / 不允许智能体代调），
都会回落到原来的「复制即可带走」并**说明原因**，不会让用户以为复制成功了。

### 2.3 模型没配好时可一键跳去配置

AI 改期与 AI 排程在「模型不可用」时多出一个「配置模型」入口，直达宿主的 AI Providers 设置页。

**只有探测到宿主支持该服务时才显示** —— rc.6 上这个入口不会出现，
而不是变成一个点了没反应的死按钮。

## 三、三个关键技术决策（都是实测钉死的）

### 3.1 ⚠️ 不能用 `runtime.describe` 探测

main 的 `app_clipboard` / `app_settings_link` / `app_fullscreen` 三个服务
**都没有覆写 `HostService::api_methods()`**（默认返回空 vec），
而 `host_api::describe_name()` 只查 METHODS 表与 runtime_features
⇒ **即便真机跑 main**，`describe` 也只回 `supported=false / implemented=false`。

实测（card-host 探针，`runtime.describe {method:"clipboard.write"}`）：

```
supported=false  implemented=false  configured=null  authorization="unavailable"
```

⇒ **唯一可靠的探测方式是「直接调一次、读错误原文」**：宿主在服务家族未注册时
**立刻**回 `no service answers "<family>" on this device`
（`appstore/src/services.rs:381`），**不挂起、不超时** —— 这是可靠的快速失败路径。

> 这条如果搞错，整个特性探测就是**死代码**：探测永远返回「不可用」，
> 新功能在真机上永远不出现，而本机测试还全绿。

### 3.2 ⚠️ 探测必须用不合规参数，否则会**真的生效**

- `clipboard.write` 传 `{text: "", probe: 1}`（多一个键 ⇒ 参数校验拒）。
- `settings.open` 传 `{pane: "__probe__"}`（未知 pane ⇒ `admit()` 先拒，走不到「打开设置」那一步）。

⚠️⚠️ **绝不能传空串或真文本探测 clipboard.write**：main 会执行
`cx.copy_to_clipboard(&text)`（`app_clipboard.rs:150`），而**移动端没有 press 规则**
（`decide()` 里 mobile 直接放行）⇒ 空文本探测会**真的抹掉用户的剪贴板**。

### 3.3 ⚠️ manifest 里不许声明 `host_api`

rc.6 会拒。实测两步：

```
host_api requires host-api-v1
→ 加 requires:["host-api-v1"] 后：
app com.probe.hapi needs a host implementing app_policy.device_consent@1
```

⇒ 本应用**保持 manifest 不声明 host_api**（现状即最安全）。

## 四、宿主的 press 规则（供复审）

- 桌面要求「最近 5 秒内在应用自身窗口内按下过」，且**拒绝智能体的调用**
  （`may_prompt=false` ⇒ `agent_call:`）。应用内**按钮的 on_click 正好满足**。
- `clipboard.write` 与 `settings.open` **不消费** press ⇒ 同一次点击里两个都能用。
- 这三个服务**不需要**任何 capability（上游原文：`No capability is needed`）。

## 五、新增门禁（第 15 道静态门禁）

`tools/host_compat_gate.py` —— 纯 Python、秒级、不起宿主，守三条：

1. 这些服务的每次 `host.request` 调用，都必须落在**有错误处理**的函数里
   （否则 rc.6 上静默失败，用户看不到任何提示）；
2. 探测调用必须用**不合规参数**（否则会真的改用户剪贴板 / 真的打开设置面板）；
3. manifest 里不许出现 `host_api` 字段。

已验证门禁**真的会红**（注入三类违规各被抓住）：裸调无错误处理 / 探测用生效形态 / manifest 声明 host_api。

已接入 `tools/run_all.sh --fast`（静态门禁 14 → **15 道**）。

## 六、不变式

- **不新增** capability / `network.hosts`，日历数据仍全部留在本机；
- ICS 往返无损判定不变（导出文本原样再导入仍是「新增 0 / 改期 0 / 跳过 N」）；
- `reschedule()` 唯一写入点、AI 七道闸判定全部保持；
- rc.6 上**行为与 v0.5.21 完全一致**（宿主没有的路径全部静默回落）。

## 七、验证

| 项 | 结果 |
|---|---|
| 静态门禁 | **15/15 PASS**（含新增 `host_compat_gate`） |
| 能力探测（rc.6 / card-host） | 落盘 `{"clipboard":2,"settings":2}` ⇒ 正确判定宿主**无**这两个服务 |
| 宿主 `[E]` 错误数 | **0** |
| `hub check` | **PASSED**（`com.oma.octosense.calendar 0.6.0`，无警告） |
| 商店截图 | 13 张重出（`07-about.png` 已显示「版本 0.6.0」），md5 各不相同 ✅ |
| 全量回归 | 8/9 通过；唯一失败项 `run_new_features`（3 条）在**基线 v0.5.21 上同样失败** —— 既有问题（auto 事件排期前移），与本版无关 |
