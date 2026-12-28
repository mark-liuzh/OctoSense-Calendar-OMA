# OctoSense 日历 v0.6.2 发布说明

> ⚠️ **本版是「测试版」** —— 发版时必须向用户讲清楚这一点。
>
> - **为什么发测试版**：v0.6.x 的全部内容是「适配上游 main 新增的宿主服务」，
>   而这些服务在**当前已发布的宿主 rc.6 上还不存在**。先发出来是为了
>   (a) 让人提前用上新能力，(b) 把适配代码交给真实用户先跑一遍。
> - **v0.6.2 额外包含 9 项安全修复** —— 这些修复**改变了行为**
>   （改期回滚语义、新建事件 UID 格式、快照落盘时机、AI 排程发送内容），
>   所以不能悄悄覆盖 v0.6.1，必须提版本号、走新 tag。
> - **建议用户继续使用更新前的稳定版本（v0.5.9）**；本版仅供尝鲜与反馈。

日期：2026-12-28 · 基线：v0.6.1（tag `v0.6.1` → `3da4f25`）
主题：**9 项安全修复 + 两道新静态门禁 + 商店/隐私口径同步**

---

## 一、9 项安全修复

来源：GitHub Code scanning（AI Scan）首次检出的 9 条告警。
真实告警 ID ≠ 列表序号（截图里的 `main.main.splash` 只是显示拼接）。

| # | CWE | 问题 | 修复 |
|---|---|---|---|
| 1 | CWE-407 | 恶意 ICS 塞满同时间槽事件 ⇒ 冲突检测物化 O(n²) 个重叠对、每条建议再全表扫空档，**能把沙箱指令预算耗尽到连删掉恶意日历都做不到** | 三道上限：最多 200 个冲突对 / 60 条建议 / 单条建议最多试 64 个候选起点；`propose_slots` 改为先预筛当天事件再逐候选扫 |
| 2 | CWE-863 | 共享标记用 `\|` 分隔注入 ⇒ 越权共享他人事件 | `is_shared` / `share_all` 拒绝含 `\|` 的 UID |
| 3 | CWE-386 | `new_seq` 每次启动从 0 开始 ⇒ 重启后复用旧 UID，旧事件的共享标记/改期/历史误配到新事件上 | 序号跨重启落盘（`uid_seq.json`），并与整数秒时间戳组合 |
| 4 | CWE-93 | `ORGANIZER` 绕过 `escape_value` 原样输出 ⇒ 邮件发件人字段的 CR/LF 可注入任意 ICS 行 | 统一走 `escape_value`；新增 `clean_sender()` 先剥 CR/LF 再取 `<邮箱地址>` |
| 5 | CWE-200 | 冲突改期请求把**真实 UID** 发给模型（UID 是共享权限的键，且可能含邮箱） | 改用固定别名 `MOVER`，真实 UID 只在本机回填 |
| 6 | CWE-451 | 确认预览显示**原冲突事件日期**而非模型方案日期（模型允许挪 -1..+7 天）⇒ 用户批准的可能是另一天 | 预览改用 `ai_plan.day` |
| 7 | CWE-367 | 方案生成到点击采纳之间日历可能已变化（检查-使用竞态）；回滚误用 `undo_last()` 会连带抹掉导入后新建的所有事件 | 采纳前重跑 `ai_verify`；回滚改为恢复到「本次采纳前」的内存副本 |
| 8 | CWE-459 | 预览阶段就落盘快照 ⇒ 用户取消预览后，未确认的敏感事件仍留在 `snapshots.json`，并可能被后续一次回滚恢复进事件库 | 快照只在 `confirm_import()` 真正落库时写 |
| 9 | CWE-200 | AI 排程把用户**整句原文**发给模型，与隐私声明不符 | 发出前做本地脱敏（邮箱 / URL / 8 位以上连续数字串）+ 限长 200 字 |

### 对应回归

新增 `tools/test_security_fixes.py`（**21 项**，纯 Python、不起宿主），
覆盖上述 9 条的独立判据，并**接入 `tools/_env.sh` 的 `static_gate`** ——
不在回归链路里的测试等于没有测试（下次有人改回旧写法，没有一道门禁会红）。

### ⚠️ 行为变化（不是纯 bugfix，升级前请知悉）

| 项 | v0.6.1 | v0.6.2 |
|---|---|---|
| 模型方案被拒后的回滚 | 回滚到**上一次导入**的快照 | **只撤回本次改期**，不碰导入快照 |
| 新建事件的 UID | `manual-20261228-1` | `manual-20261228-<时间戳>-<序号>`（跨重启不撞号） |
| 快照落盘时机 | 预览阶段就写 | **确认写入时**才写 |
| 发给模型的可动事件标识 | 真实 UID | 固定别名 `MOVER` |
| AI 排程发给模型的文本 | 用户原句 | **本地脱敏后**的文本（上限 200 字） |

---

## 二、发布结果与官方准入检查（真实产出）

**已发布**：tag `v0.6.2` · commit `8b00d84` · workflow run `52293224169`（success）
· Release id `500834033`（**prerelease**，测试版）

| 字段 | 值 |
|---|---|
| Release pack SHA256 | `fb47640f2849977e198adfa4f6f43c771abb01e92741da29a36832e5d9814429`（4,563,613 bytes，远端下载实测一致 ✅） |
| Attested manifest | `bundle_blake3` = `c707bf7b…`（与仓库 manifest 一致） |
| `hub publisher-unpack` | **PASSED，findings 为空** |
| `hub publisher-verify` | **PASSED** |
| 解包字节比对 | `main.splash` / `listing.json` 与仓库 `bundle/` **逐字节一致** |

官方 `hub check` 输出：

用官方 `hub` 二进制实跑：

```
com.oma.octosense.calendar 0.6.2 — PASSED
  [warning] publisher-signature: unsigned: accountability rests on the hub alone
  grants: capabilities {"mail", "model", "net", "storage"},
          hosts {"api.open-meteo.com", "geocoding-api.open-meteo.com"},
          storage 16777216 bytes, agent none
```

`review/GATE.txt` / `review/GATE.json` 即这份输出（不是手工编的）。
唯一一条 warning 是 `unsigned` —— 自 v0.6.1 起走 GitHub 证明路线，
bundle 不带旧 Ed25519 签名，这是**预期**状态。

⚠️ 措辞变化：上游把 `declarations:` 改成了 `grants:`（旧记录来自更早的 hub 版本）。

**digest 三方独立一致**（这是本次新增门禁的交叉验证）：

| 来源 | 值 |
|---|---|
| 官方 `hub check` 实跑 | `c707bf7b…` |
| `tools/digest_gate.py`（纯 Python BLAKE3 + 自实现排序） | `c707bf7b…` |
| `bundle/manifest.json` | `c707bf7b…` |

且官方 `hub stamp bundle` 与 `digest_gate.py --stamp` 输出相同、均幂等。

---

## 三、两道新静态门禁

### `tools/digest_gate.py` —— bundle 完整性摘要

**这次为什么要加**：v0.6.2 的安全修复改了 `bundle/main.splash` 190 行，
而 `manifest.json` 里的 `bundle_blake3` 仍是 v0.6.1 的旧值
（`216ae2b4…`），实际字节已经是 `61f16a71…` ⇒ **digest 失配**。

后果不是「小问题」：上游 `gate.rs` 对 digest 不一致产出
`Finding::refuse("digest", …)` = **Refusal 级** ⇒ `hub check` 结论从
PASSED 变 **REFUSED**，提交直接被拒。而这类缺陷的特征是
**代码全绿、门禁全绿、应用能跑**，唯独审核时炸。

口径**逐字对齐**上游权威实现
（`OctoSense-App-Hub` → `crates/app-contract/src/bundle.rs::digest_dir`）：

1. 递归收集 bundle 内所有文件，**排除 `manifest.json` 自身**
2. 按 **PathBuf 分量序**排序（不是字符串序 —— Rust 逐分量比较，
   `.` 排 `/` 前 ⇒ `kit.json` 与 `kit/kit.json` 顺序敏感）
3. 每个文件喂入 `portable_path(name) + b'\x00' + len(u64 LE) + bytes`
   （长度字段不能省：少了它，一个文件结尾与下一个路径开头相同的字节序列
   可以在不改变摘要的前提下被重排）

### `tools/blake3_pure.py` —— 零依赖的 BLAKE3

门禁按本仓库既有约定**只用标准库、无第三方依赖**（AGENTS.md）。
若 digest 门禁依赖 `pip install blake3`，换台机器 / 换个 CI 环境就会因缺包而
**静默跳过这道门禁** —— 门禁形同虚设。因此内嵌一份纯 Python BLAKE3。

它有官方包时用官方包算，并**交叉验证**纯 Python 实现；
没有时只���纯 Python 实现。

> ⚠️ **实现过程中踩的坑（值得记一笔）**：
> 首版按「先把输入切成完整 chunk 再逐个处理」写，
> 结果在 len=1024/2048/4096 等 **chunk 整数倍**长度上全部失配，
> 而随机长度**恰好一致** —— 因为随机长度几乎不会正好落在 chunk 边界。
> ⇒ **这类「只在边界上错」的 bug 用随机样本测不出来**，必须专门测边界。
> 修正后与官方包在 40 个边界长度 + 300 组随机样本上全部一致。

### 门禁数：15 → 17

`static_gate` 现在是 17 道，两处清单（`tools/_env.sh` 与 `tools/run_all.sh`）
**逐处一致** —— 两处各写各的就会出现「A 处加了门禁、B 处没加」的假绿。

---

## 四、商店与隐私口径同步

`bundle/listing.json` 的 `description` 原先写「**唯一联网的只有天气一项**」，
但 v0.5.5 起就有 AI 排程会调 `model` —— 商店文案与隐私声明不一致。
现已改成：

- 「默认联网的只有天气一项」
- 新增一段如实披露两处**需用户主动点击才发生**的模型请求：
  冲突改期发那条冲突的标题/权重/时长/规则建议 + 固定别名（**不含真实 UID**）；
  AI 排程发**你那句话经本地脱敏后的文本**（邮箱/URL/长数字串本地替换、上限 200 字）
- 「共享」段的「除天气外不产生任何网络请求」补上同样的例外

`PRIVACY.md` 把模型推理拆成 **3A（冲突改期）/ 3B（AI 排程）** 两节，
并写明脱敏的**残余风险**：「脱敏是本地规则过滤，**不等于匿名保证**
（例如纯中文姓名不会自动打码）」。

两份 README 的 `model` 行同步更新。

---

## 五、准入检查记录的真实来源

`review/GATE.txt` / `review/GATE.json` 是**官方 `hub` 的输出**。
手工编一份「PASSED」是**伪造证据** —— 一旦与审核者自己跑的结论对不上，
整份材料的可信度就没了。

本版这两份是 2026-12-28 **在本机用官方 `hub` 二进制实跑出来的**
（构建方法见 `docs/RELEASE-NOTES-v0.6.2.md` 附注），不是手工写的。

另新增 `.github/workflows/admission-check.yml`：在 CI 里跑官方
`hub check` / `hub scan`，把 `GATE.txt` / `GATE.json` / `QUESTIONS.json` /
`PACKET.json` 产成 artifact。与 `publish-app.yml` 的分工：
后者产发布件（带 GitHub 证明的 pack），前者只产证据（不碰 Release）。

⚠️ **该工作流尚未推送到仓库**：新增 `.github/workflows/*.yml` 需要带
`workflow` scope 的 GitHub token，而当前可用凭据只有 `repo` scope
（GitHub 拒绝：`refusing to allow an OAuth App to create or update workflow`）。
它已写好并在本地**完整实测通过**（产出的 GATE/QUESTIONS 与仓库现有记录一致），
待有权限后推送即可。**不影响本版的审核** —— 审核看的是 `bundle/` 的实际字节，
而那已由官方 `hub` 实跑确认 PASSED。

---

## 六、验证与限制（如实记录）

### 已验证

| 项 | 结果 |
|---|---|
| 官方 `hub check bundle --allow-unsigned` | **PASSED**（一条 warning：`unsigned`，走 GitHub 证明路线，属预期） |
| 静态门禁 | **17 道全绿**（含新增的 `digest` 与 `security_fixes`） |
| 安全修复回归夹具 | `tools/test_security_fixes.py` **21/21 PASS** |
| digest 三方一致 | 官方 `hub check` / `digest_gate.py` / `manifest.json` 完全相同 |
| `hub stamp` 等价性 | 官方 `hub stamp` 与 `digest_gate.py --stamp` 输出相同、均幂等 |
| 纯 Python BLAKE3 | 与官方包在 40 个边界长度 + 300 组随机样本 + 分片喂入上全部一致 |
| digest 门禁反向验证 | 改字节 / 加文件 / 改 manifest 三种失配场景均被拦住 |
| 版本一致性 | `version_gate` PASS（测试版声明 4 处同步） |

### ⚠️ 未验证（请勿默认它通过）

| 项 | 状态 |
|---|---|
| **端到端流程（`run_all.sh` 的 8 条）** | **本机没有 `card-host`，未跑**。静态门禁全绿不等于端到端通过。 |
| **真实宿主上的界面表现** | 未实机验证。9 项修复中 #1（冲突工作上限）、#6（预览日期）、#7（采纳前复核）都改动了交互路径，**建议在官方宿主 rc.6 上走一遍冲突 / 改期 / 回滚流程** |
| **AI 排程的真实模型调用** | 未实机验证（`card-host` 不注册 `model.complete` 服务）。脱敏逻辑 `redact_for_model()` 有静态判据，但**真实文本的脱敏效果需要人看一眼** |
| Windows / Linux | 未跑（v0.6.1 及以前的报告见 `docs/windows-toolchain-report.md`） |

⇒ 审核或发布前，建议至少在官方宿主 rc.6 上跑一遍 `bash tools/run_all.sh`。

---

## 七、不变式

- `reschedule()` 仍是唯一写入点，规则引擎与模型共用
- AI 改期七道闸全部保留，且**新增**「写入前重跑校验」
- ICS 往返无损判定不变：「新增 0 / 改期 0 / 跳过 N」
- 能力声明零新增：`capabilities` = `storage` / `net` / `model` / `mail`，
  `network.hosts` 仍是 2 个 Open-Meteo 域
- `network.hosts` **不新增任何域**（脱敏是本地做的，不发网络）
