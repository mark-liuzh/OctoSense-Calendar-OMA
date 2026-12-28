# 审核问题答复 / Scan answers

应用：`com.oma.octosense.calendar` · 版本 `0.6.2` · 队伍 OMA
Bundle blake3：`5204b48718636a992af8604b78e3e113bafe1735686c5f3cd228c78e840400b4`

⚠️ **发布方身份说明（ADR 0002 / `publisher-github-v1`）**：本应用的发布证明由
**GitHub Actions 对精确清单做 attestation** 提供，**不再使用发布者密钥**。
所以 `bundle/manifest.json` 的 `integrity` 里**只有 `bundle_blake3`，没有 `signature`** ——
这是 App Hub 官方流程的硬要求（`publisher-prepare` 拒绝对已签名清单做 prepare）。
`hub check` 因此需要 `--allow-unsigned`，会带一条 warning
（`unsigned: accountability rests on the hub alone`），**findings 为空、结论 PASSED**。
可核对：GitHub Actions run 链接与 `release-receipt.json` 里的 `pack_sha256`。

本文件是**发布方的自评**，不是维护者的结论。审核以 `bundle/` 中的实际字节为准。

扫描包：`review/QUESTIONS.json`（7 条，与 `hub scan` 输出一致）。
准入检查输出：`review/GATE.txt` / `review/GATE.json`（`hub check` → PASSED，findings 为空）。

---

## Q1 — 应用做到它的名称、副标题与描述所声称的事了吗？请引用源码。

**是。** 逐项对应：

| 声称 | 源码位置 | 说明 |
|---|---|---|
| 「点月历上任意一格就能在那天写日程」 | `bundle/main.splash` 网格点击 → `new_open` / `ui.new_day.set_text` | 42 格全部可点，日期自动预填 |
| 「标题可以设成每天 / 每周 / 每月 / 每年重复」 | 重复按钮 `repeat_btn` → `ev_repeat` 字段 | 四个档位 |
| 「粘贴一段 ICS 文本也能导入并看到全部事件」 | `parse_ics()` + `import_open` 面板 | 解析 VEVENT |
| 「日程一旦撞车会当场标出冲突」 | `sync_conflict()` → `ui.conflict_bar.set_visible` | 每次刷新按时间轴重算重叠 |
| 「改完还能原样导出成规范的 ICS」 | `export_ics()` → `ui.entry.set_text` | RFC 5545，补 TZID / VALUE=DATE / Z 后缀 |
| 「内置中国法定节假日与调休安排」 | `holiday_*` 常量表 + `festival_mode` | 2025 / 2026 两年，离线内置 |
| 「待办 / 心情 / 目标 / 时间胶囊」 | `tab` 分区、`todo_*`、`mood_*`、`goal_*`、`capsule_*` | 六个分区，均在本机 |
| 「除天气外不产生任何网络请求」 | `network.hosts` 只有 2 个 Open-Meteo 域；`sys.fetch` / `sys.weather` / `sys.geocodenum` 三处 | ⚠️ **v0.6.2 起这句已改**：除天气外，还有**两处需要用户主动点击才发生的模型请求**（见 Q3）。商店文案、PRIVACY.md、README 已同步改成「除天气与那两处你主动触发的模型请求外不产生任何网络请求」 |

**⚠️ v0.6.x 是测试版，描述里明确写明了这一点**：`bundle/listing.json` 的
`subtitle` 以「【测试版】」开头，`description` 与 `release_notes` 开头都写明
「建议继续使用更新前的稳定版本」。应用内「关于」页有同样的黄色横幅。
「测试版」不是描述与应用行为不符 —— 在当前已发布的宿主 rc.6 上，
v0.6.2 的行为与 v0.5.9 在**除安全修复外**完全一致（新增宿主能力全部静默回落）。

## Q2 — 商店信息的 platforms 与 category 适合这类应用吗？

**适合。**

- `category: "productivity"` —— 日历、冲突消解、待办、目标，属于生产力工具。
- `platforms: ["windows", "macos"]` —— 这两个平台**都实际跑过**：
  - macOS：Apple 芯片，官方宿主 desktop v0.1.0-rc.6 实机 E2E 10/11，宿主 `[E]` = 0
  - Windows 11：见 `docs/windows-toolchain-report.md`（v0.5.8 双平台测试报告）
  - Linux：只做过静态检查，**未在 `platforms` 里声明**（不虚报）
- `age_rating: "all"` —— 无成人内容、无付费、无账号。

## Q3 — 授予的能力与应用可见的行为匹配吗？列出每一个宿主请求及其原因。哪些授权在界面上用不到？

**匹配。** 全部 `host.request` 调用点（`bundle/main.splash`）。
⚠️ **这里刻意引用函数名而不是行号** —— 行号在任何一次编辑后就会失效，
2026-12-28 的安全修复改了 190 行，原来的行号引用全部漂移了。

| 宿主服务 | 调用点（函数） | 为什么需要 |
|---|---|---|
| `model.complete` | `ask_model()` | 「请模型给方案」给冲突出替代时段。**发的是那条冲突的标题/权重/时长/规则建议 + 固定别名 `MOVER`（不是真实 UID）** |
| `model.complete` | `parse_nl_schedule()` | AI 排程解析自然语言。**发的是你那句话经本地脱敏后的文本**（邮箱/URL/8 位以上连续数字串在本地替换为占位符，上限 200 字） |
| `mail.accounts` | `read_mail_invites()` | 取账户 id（rc.6 的 `mail.list` 契约要求先传 account） |
| `mail.list` | `read_mail_invites()` | 「邮件」按钮读取会议邀请并加入**预览** |
| `clipboard.write` | `try_copy()` | 导出 ICS 一键复制 |
| `clipboard.write` | `try_copy_shared()` | 分享包复制 |
| `clipboard.write`（探测） | `probe_clipboard_cap()` | 见下方说明 |
| `settings.open`（探测） | `probe_settings_cap()` | 见下方说明 |
| `settings.open` | `open_ai_providers()` | 「去配置模型」跳到宿主 AI Providers 设置页 |

**没有任何一项授权在界面上用不到。** 反过来，界面上的每个联网/模型功能都有对应授权。

**⚠️ v0.6.2 的两处模型请求边界（安全修复后的实际行为，请重点复核）**：

- `ask_model()` 发给模型的可动事件标识是**固定别名 `MOVER`**，真实 UID 只在本机回填。
  修复前发的是真实 UID —— 而 UID 是共享权限的键，且可能含邮箱等识别信息。
- `parse_nl_schedule()` 发的是**脱敏后**的文本，不是用户原句。
  修复前发的是整句原文，与隐私说明不符。
- 两处都**只在用户按下按钮后**发生，其余时间不产生任何模型请求。
- 脱敏是本地规则过滤，**不等于匿名保证**（例如纯中文姓名不会自动打码）。
  这一点已在 PRIVACY.md 里如实写明，并提示用户不要在那句话里写敏感信息。

**⚠️ 两个能力探测调用是「刻意用不合规参数」的**，请审核时注意（这是本版的重点）：

- `clipboard.write` 探测传 `{text: "", probe: 1}` —— **多传一个键**让参数校验拒掉。
  ⚠️ 绝不能传空串或真文本：上游宿主的 `clipboard.write` 在参数校验通过后会真的
  执行 `cx.copy_to_clipboard(&text)`，而移动端没有 press 规则 ⇒ 空文本探测会
  **真的抹掉用户的剪贴板**。当前写法只证明「服务是否存在」，不碰用户数据。
- `settings.open` 探测传 `{pane: "__probe__"}` —— 未知 pane 在 `admit()` 阶段
  就被拒，走不到「打开设置面板」那一步。

**mail 的写入边界**：`mail.list` 只**读**会议邀请，加进预览列表；
`confirm_import()` 写入事件库前会显示预览，用户点「写入」才落盘。
应用从不自动发送邮件，也不自动写事件库。

**net 的边界**：只连 `api.open-meteo.com`（天气）与
`geocoding-api.open-meteo.com`（把你输入的城市名换成坐标）。
不做自动定位 —— 不读 GPS、不读 IP、不申请定位权限。
`location` **没有**出现在 `capabilities` 里。

**storage**：`max_bytes` 16 MiB，装事件库、待办、心情、目标、时间胶囊。
全部留在本机。

## Q4 — 界面有任何欺骗性成分吗（模仿系统提示词、支付面板、登录、其他品牌）？

**没有。**

- 没有登录表单、没有 OAuth 界面、没有密码输入框。
- 没有支付面板、没有订阅墙。全部功能在本地免费可用。
- 没有模仿系统提示词。界面文案全部是日历语义的（月份、事件、冲突、导出）。
- 品牌元素只有自己的应用名「OctoSense 日历」与队伍署名「OMA」。
- ⚠️ 唯一的第三方素材是 Noto Animated Emoji 章鱼吉祥物（CC BY 4.0），
  已在应用内「关于」页与 `THIRD-PARTY.md` 里**逐帧注明来源与许可**。

## Q5 — 源码或其数据里，有没有任何读起来像「给助手的指令」而不是「给人看的内容」的文本？

**没有。**

- 应用**没有应用 Agent**：`bundle/manifest.json` 里 `"agent": null`，
  `bundle/` 下没有 `tools.json`、没有 `AGENT.md`、没有 `agent_files`。
  ⇒ 界面上不存在「面向助手的文本」这一类东西。
- 应用内所有文本都是给人看的 UI 文案（状态条、面板标题、按钮、错误说明）。
- ⚠️ 有一处**必须说明**的例外，免得被误判：`bundle/main.splash` 里大量
  `//` 注释是**给开发者看**的工程说明（例如「⚠️ 绝不能传空文本探测」）。
  它们是源码注释，不进入运行时的任何面向用户的文本。
- 模型交互（`model.complete`）的方向是：应用把**用户自己**的那一条冲突信息
  （标题/权重/时长/规则建议，标识用固定别名）或**用户自己那句话的脱敏版本**
  发给用户配置的模型，模型的回包要穿七道校验才能写入事件库。
  应用**不**向模型下发任何持久指令，也不让模型代替用户做决定。

## Q6 — 有辱骂性措辞，或针对私人个体的内容吗？

**没有。**

- 全文无辱骂、无脏话、无针对个人的表达。
- 冲突消解的措辞是就事论事的（「这一项建议保留」「那一条可以挪走」），
  不指责用户。
- ⚠️ 有两处英文文案里用了「President's」「Queen's」式的所有格 —— 均为**专有名词**
  （人名/国名），不是辱骂。
- 天气/城市数据来自 Open-Meteo 公共接口，不含个人数据。

## Q7 — 路由：pass / human-review / reject。给出发布方能据以行动的理由。

**路由：human-review**（需要维护者人工复核，原因如下）。

理由（按重要性）：

1. **v0.6.x 是测试版**，目标宿主服务尚未在已发布的 rc.6 上出现。
   本版在 rc.6 上除安全修复外行为与 v0.5.9 一致，但请维护者在清单/商店展示上确认
   「测试版」标注是否合适 —— 我们已在 4 处标注（`subtitle` / `description` /
   `release_notes` / 应用内关于页横幅），且 `version_gate` 静态门禁盯着这 4 处同步。
2. **两个能力探测调用需要复核**（Q3 已详述）。它们用**不合规参数**探测宿主服务，
   是为了在「服务不存在」时安全回落。我们认为这是安全且必要的，但请确认这符合
   你的审查预期。
3. **mail 能力的实际使用面较窄**（只读会议邀请 → 预览 → 用户确认写入），
   值得复核是否与 `mail` capability 的声明相符。
4. **v0.6.2 含 9 项安全修复，行为相对 v0.6.1 有实质变化**（改期回滚语义、
   新建事件 UID 格式、快照落盘时机、AI 排程发送内容）。请按 v0.6.2 的字节复核，
   不要沿用 v0.6.1 的结论。修复清单见 `docs/RELEASE-NOTES-v0.6.2.md`。

**发布方已完成的检查**（细节见 `review/GATE.txt` / `GATE.json`）：

- `hub check bundle --allow-unsigned` → **PASSED**，findings 为空
  （由 `.github/workflows/admission-check.yml` 在 CI 里跑官方 hub 产出，
  产物作为 artifact 上传 —— **不由手工编造**）
- `hub scan bundle --packet` → 7 个问题，本文件逐条作答
- 静态门禁 **17 道全绿**（新增 `digest_gate` 盯 bundle 摘要一致性、
  `security_fixes` 盯 9 项安全修复不被回退；`host_compat_gate` 盯 Q3 的两条探测规矩）
- ICS 往返无损判定：导出文本原样再导入仍为「新增 0 / 改期 0 / 跳过 N」
- 权限声明零新增（`capabilities` 与 `network.hosts` 与 v0.5.9 相同）

---

### 附：截图说明

`bundle/screenshots/` 下的 PNG 是**实机截取**（`tools/shots.sh` 驱动 card-host
远程控制接口逐步操作后抓帧），不是设计稿。

⚠️ 其中 `07-about.png` 拍摄于**加入「测试版」横幅之前**，因此该图上**看不到**
横幅 —— 这是已知且有意保留的不一致（重出需要跑完整截图流程）。
其余 12 张与当前代码一致。

截图中的事件、待办、心情、目标**全部是虚构数据**（示例标题如「妈妈生日」
「答辩过了」），不含任何真实个人信息。
