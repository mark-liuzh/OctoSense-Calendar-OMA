# OctoSense 日历

**简体中文** · [English](README.en.md)

> **在月历上点一天直接写日程（生日可设每年重复）；粘贴一段 ICS，看清冲突，改完无损导出。**

> ⚠️ **当前最新版本 v0.6.2 是「测试版」**（含 9 项安全修复）。
>
> v0.6.x 的全部内容是「提前适配上游宿主**尚未发布**的新服务」。在当前已发布的宿主
> （desktop v0.1.0-rc.6）上，它**除安全修复外行为与 v0.5.9 一致** ——
> v0.6.2 起含 9 项安全修复，其中几项**改变了行为**（改期回滚语义、
> 新建事件 UID 格式、快照落盘时机、AI 排程发给模型的内容），详见
> [`docs/RELEASE-NOTES-v0.6.2.md`](docs/RELEASE-NOTES-v0.6.2.md)。
>
> **建议继续使用 v0.5.9**；v0.6.x 仅供尝鲜与反馈，随时可能调整。
>
> 提示出现在 4 处，并由 `tools/version_gate.py` 静态门禁盯着同步（漏一处即红）：
> 应用内「关于」页横幅 · 商店列表页副标题 · 商店详情页描述 · 商店文案更新说明。

运行在 OctoSense 隔离宿主里的脚本应用（Splash 语言，`bundle/main.splash` 一个文件）。
没有账户、没有云同步。申请 `storage`（本机存储）+ `net`（**仅 Open-Meteo 天气一项只读 GET**，不传任何用户数据）+ `model`（**两处需你点击才发生**的模型调用：冲突改期建议、AI 排程解析）+ `mail`（仅在完整 OctoSense shell 中读取会议邀请预览，不自动写入事件库）——日程、待办、心情、目标、时间胶囊等**用户数据**不出这台设备。

| 主界面 | 点格子写日程 | ICS 导入 | 冲突详情与建议 |
| --- | --- | --- | --- |
| ![主界面](bundle/screenshots/01-list.png) | ![点格子写日程](bundle/screenshots/08-new-event.png) | ![ICS 导入](bundle/screenshots/02-import.png) | ![冲突详情](bundle/screenshots/04-conflict-detail.png) |

---

## 目录

- [为什么做这件事](#为什么做这件事)
- [快速开始](#快速开始)
- [30 秒看懂它](#30-秒看懂它)
- [另外六个分区（2026-10-01 新增）](#另外六个分区2026-10-01-新增)
- [端到端实测（可复现）](#端到端实测可复现)
- [ICS 支持范围](#ics-支持范围)
- [已知限制](#已知限制)
- [冲突消解规则](#冲突消解规则)
- [数据来源与限制](#数据来源与限制)
- [权限与隐私](#权限与隐私)
- [演示视频](#演示视频)
- [演示脚本（2–3 分钟）](#演示脚本23-分钟)
- [目录结构](#目录结构)
- [排障](#排障)
- [许可与第三方](#许可与第三方)

---

## 为什么做这件事

日历导入导出这件小事，卡在两个地方：

1. **导入进来之后没法核对。** 别人的会议邀请、赛程表、课程表，多半以 ICS 文本（从网页或聊天里复制的一段
   `BEGIN:VCALENDAR…`）到你手上。粘进日历就完事，至于有没有和自己的安排撞车，没人告诉你。
2. **改完再导出，信息会悄悄丢。** 很多工具导出时把 `TZID=Asia/Shanghai` 丢掉、把全天事件的
   `VALUE=DATE` 降级成定时事件。文件看起来正常，读回去时间就偏了——而且不报错。

所以这个应用只做一件事，但把两端都做完整：**导入 → 检查冲突 → 给出可执行的改期建议 → 无损导出**。
判定标准是硬的：导出的文本再导入一次，必须报告「新增 0 / 改期 0 / 跳过 N」。

## 快速开始

### 0. 前置条件

| 需要 | 说明 |
| --- | --- |
| `card-host`（OctoSense 隔离宿主） | 从 **OctoSense-App-Hub** 构建 |
| Python 3.9+ | 只有实测脚本用得到，**无第三方依赖**；应用本身不需要 |
| `curl` | 实测脚本用来从宿主的远程控制桥取截图/快照 |

构建宿主（一次即可）：

```bash
git clone https://github.com/OctoSense-org/OctoSense-App-Hub
cd OctoSense-App-Hub
cargo build --release -p octosense-card-host -p octosense-app-hub
```

产出的 `card-host` 通常在 `<workspace>/OctoSense-App-Hub/target/release/`
或 `<workspace>/.cargo-target/octosense/release/`。本项目的实测脚本会在这几个位置自动找它；
找不到时用 `OCTO_CARD_HOST=<路径>` 指定。

### 1. 跑起来

> ⚠️ **先跑完下面「2. 走一遍准入检查」再执行本节**——准入检查验证的是 clone 里的**原始字节**，
> 本节的步骤会修改工作区里的 `bundle/manifest.json`（剥掉签名字段），跑完用
> `git checkout -- bundle/manifest.json` 恢复。

本仓库的 `bundle/` 是**已签名发布件**（OMA 密钥签名）。而 `card-host` 不验证任何 publisher 公钥，
对带签名的 manifest 会直接拒绝（`refused: no signature verifier is installed`）——`--allow-unsigned`
只对**无**签名的 manifest 生效，官方 harness 的 `octo run` 内部同样以 `--allow-unsigned` 调
card-host（两种方式都已实测确认）。本地查看 UI 需要先剥掉 signature 字段：

```bash
cd <此仓库>
python3 -c "import json;p='bundle/manifest.json';m=json.load(open(p));del m['integrity']['signature'];json.dump(m,open(p,'w'),indent=2,ensure_ascii=False)"
```

**方式 A：用官方 `tools/octo`（推荐）**

```bash
cd <workspace>/OctoScript-App-Design-Flow
python3 tools/octo doctor                    # 先确认它找得到 card-host 与 hub
python3 tools/octo run <此仓库>/bundle --port 8141
python3 tools/octo shot 8141 out.png         # 另开一个终端截图
```

`octo doctor` 报 `[fail] card-host not found` 时，指向二进制再跑：

```bash
export OCTO_CARD_HOST=<workspace>/.cargo-target/octosense/release/card-host
export OCTO_HUB=<workspace>/.cargo-target/octosense/release/hub
```

**方式 B：直接启动宿主（Windows 上实测用的就是这条）**

```bash
cd <此仓库>
card-host --bundle bundle --app-data /tmp/octo-data --allow-unsigned --stamp
```

应用会直接显示出来。

### 2. 走一遍准入检查

```bash
python3 <workspace>/OctoScript-App-Design-Flow/tools/octo check <此仓库>/bundle
```

发布基准 **`v0.6.2`**（tag `v0.6.2`；2026-12-28）。
GitHub Release：https://github.com/mark-liuzh/OctoSense-Calendar-OMA/releases/tag/v0.6.2
这一份 bundle 在**本仓库 `bundle/`、GitHub 该 commit、Release `v0.6.2` 下载件解包三处逐字节一致**，
manifest 声明的 digest 是 `c707bf7b…`。

本机（ody-cai Mac）复现：

```bash
_toolchain/OctoSense-App-Hub/target/release/hub check bundle \
  --allow-unsigned \
  --publisher-key OMA=46b11cc186e7a8ea8688c9d5a246caeaa27e6e0c8ba2986547d7511c0b872380
# → com.oma.octosense.calendar 0.6.0 — PASSED
#   [warning] publisher-signature: unsigned: accountability rests on the hub alone
#   declarations: capabilities {"mail", "model", "net", "storage"},
#           hosts {"api.open-meteo.com", "geocoding-api.open-meteo.com"},
#           storage 16777216 bytes, agent none
```

> ⚠️ **本机 hub 必须带 `--publisher-key`**：不带时会报
> `publisher key "OMA" is not registered with this hub`，这是本机没装公钥造成的，不是 bundle 问题。
>
> ⚠️ **也必须带 `--allow-unsigned`**：自 v0.6.1 起，本 bundle **不再带旧的 Ed25519 签名**，
> 改走 App Hub 官方的 **GitHub 证明（`publisher-github-v1`）**路线 ——
> 由 GitHub Actions 对精确清单做证明，**不需要发布者密钥，也不需要仓库签名 Secret**。
> 原因：App Hub 的 `publisher-prepare` 明确拒绝已签名的清单
> （源码 `publisher_tools.rs`：「sealed release cannot be prepared or restamped;
> prepare an unsigned new version」）。
> ⇒ 本仓库的 bundle 现在是**未签名**的，`hub check` 不加 `--allow-unsigned` 会报
> `this hub requires a signed manifest`；加了会得到一条 warning
> （`unsigned: accountability rests on the hub alone`），**findings 为空、结论 PASSED**。
> 历史版本（v0.5.21 及以前）仍带 `key_id: OMA` 的签名，那条更新链不受影响。
>
> ⚠️ **改了 `bundle/` 里任何字节后，digest 必须重算**：manifest 的 `integrity.bundle_blake3`
> 要与实际字节一致，否则 App Hub 的 `hub check` 会判 **REFUSED**（digest 不一致是
> **Refusal 级** finding），提交直接被拒。
>
> 这道检查已进静态门禁 —— `tools/digest_gate.py`，口径逐字对齐上游权威实现
> （`OctoSense-App-Hub` → `crates/app-contract/src/bundle.rs::digest_dir`）：
>
> ```bash
> python3 tools/digest_gate.py bundle            # 校验：失配即红，退出码 1
> python3 tools/digest_gate.py --stamp bundle     # 重算并写回 manifest
> ```
>
> ⚠️ **2026-12-28 踩过这个坑**：一次安全修复改了 `main.splash` 190 行，manifest 里的
> digest 仍是旧值，而**代码全绿、门禁全绿、应用能跑** —— 唯独审核时炸。
> ⇒ 这就是为什么要有这道门禁，而不是靠人记得重戳。
>
> 复核发布件请以 GitHub `v0.6.2` 对应的 commit / Release 为准。

⚠️ **v0.6.2 是测试版**：建议继续用 v0.5.9，理由见本文开头与
[`docs/RELEASE-NOTES-v0.6.2.md`](docs/RELEASE-NOTES-v0.6.2.md)。

历史背景见下方「参赛信息」与 [`docs/RELEASE-NOTES-v0.5.0.md`](docs/RELEASE-NOTES-v0.5.0.md)；
初赛版本（v0.4.1）的三次重发布考据见 [`docs/RELEASE-NOTES-v0.4.1.md`](docs/RELEASE-NOTES-v0.4.1.md)「⚠️ 准入检查」一节。

## 30 秒看懂它

1. **不用 ICS 也能用**：点月历上任意一格 → 下方展开「新建日程 · 写在这一天」，日期已自动预填；
   写下标题（例如「妈妈生日」），按 **重复** 按钮在 `不重复 → 每天 → 每周 → 每月 → 每年` 之间循环，
   切到 **每年** 后按 **保存**。点中的那格会留一层赤陶色底纹，告诉你「写的就是这天」；
   保存后月历上出现事件点，**次年同期也会出现**（重复规则真的展开了）。
   想改日期就点别的格子 —— 已经敲进去的标题和重复档位**不会被清掉**；翻月则连选中态一起收起。
2. 点顶部 **导入**，把任意 ICS 文本粘进输入框，按 **解析**。
3. 面板底部出现 **预览 · N 个事件尚未写入**，按 **写入**。
4. 列表按日期分组显示事件；若与已有日程重叠，顶部出现 **发现 N 处时间冲突**。
5. 点 **详情**，看到具体是**哪两项**重叠、重叠**多久**、建议保留谁、把谁挪到哪个时段。
6. 点 **应用建议**，冲突归零；点 **回滚** 可撤销刚才这次写入。
7. 再点 **导入 → 导出**，输入框里就是完整的 ICS；全选复制即可贴回原来的日历。
   手工建的日程与导入的事件走同一套合并逻辑，所以它一样能被无损导出带走。
8. 月历下方点 **节日 中国 / 节日 国际 / 节日 全部** 循环切换节日来源，日历格子的标记跟着变：
   **放假 = 小绿点 + 绿色节日名**（**放假的每一天**都写出来，例如国庆 7 天每一格都标「国庆」）、
   **节日但照常上班 = 深灰小黑点**、**调休补班 = 一格「班」字**；
   下方说明行写出「当月节日」与「放假 N 天 · M/D 上班」。日期格子之间用分隔线隔开。
9. 顶部有 **日程 / 待办 / 心情 / 目标 / 彩蛋** 五个分区 —— 见下一节。

---

## 另外六个分区（2026-10-01 新增）

| 待办清单 | 目标与子任务 | 小知识彩蛋 |
| --- | --- | --- |
| ![待办清单](bundle/screenshots/09-todo.png) | ![目标与子任务](bundle/screenshots/11-goal.png) | ![小知识彩蛋](bundle/screenshots/12-egg.png) |

它们都遵守同一条铁律：**本地优先**。每个分区写自己的一个 json 文件，
日程 / 待办 / 心情 / 目标 / 时间胶囊全在应用私有目录里，没有任何网络请求。
`manifest.json` 申请 `storage`（本机存储）+ `net`（**仅 Open-Meteo 天气一项只读 GET**，不传任何用户数据）+ `mail`（仅在完整 OctoSense shell 中读取会议邀请预览，不自动写入事件库）。

| 分区 | 做什么 | 落在哪 |
| --- | --- | --- |
| **待办清单** | 按「天」记待办；点左边方框勾掉／取消；可在「全部 / 只看未完成」之间过滤；单条可删 | `todos.json` |
| **情绪日记** | 5 档心情（开心 / 平静 / 一般 / 疲惫 / 低落）+ 一句备注；月历下方显示「本月已记 N 天」 | `moods.json` |
| **目标与子任务** | 3 张中长期目标卡（AP 考试、旅行计划…），每张可拆最多 3 个阶段性小任务；用纯 ASCII 进度条显示 `1/2 步` | `goals.json` |
| **事件图** | 不另开图表区（会占掉竖向预算），而是把「图」放回日历本身：**月视图每格底色 = 那天的事件数**（越深越多），**周视图 7 行摘要**，**日视图**列出当天日程 | 读事件库 |
| **小知识 / 彩蛋** | 节气（2025–2030 按 Meeus 算法**实算**）、历史上的今天、天文与科学小知识 | 源码内置表 |
| **时间胶囊** | 写一句话封存到某个解封日，**到期前只显示「封存中」**，到期后才能点「开启」看到当时写的内容 | `capsules.json` |

**共享日历的边界（写在界面上，不只是写在 README 里）**：真正的**实时互通**需要一个后端，
而本应用**用户数据**没有任何网络出口（`net` 仅给 Open-Meteo 天气一项只读 GET，不传任何用户数据），
所以做不了「你改了我这边立刻变」。
「关于页」里给的是这件事的**最大诚实版本** —— **共享范围控制**：
把愿意分享的事件标出来（全部共享 / 取消共享），导出时**只带这些**，
私密事件连包都不进。这样交换仍然可以走用户自己的渠道（把共享包发给对方），
而权限边界由标记本身决定。界面上直说了这一点，不假装有服务器。

**吉祥物**：首页有一只章鱼（Noto Animated Emoji，48 帧 WebP，CC BY 4.0）。
点它会换一句话（9 句轮换，其中一句就是「导入的日程会按天归位，重复导入不会重复添加」）。
它不是装饰性的贴纸 —— 是这个应用唯一会「回应」你的东西，也是唯一不用翻文档就能读到的用法提示。

## 端到端实测（可复现）

八条脚本都会在本地起一个隔离宿主，用宿主的远程控制桥（`/k` 输入、`/snap` 快照、`/g?raw=1` 截图）
逐步操作，**并在结束前检查宿主日志里的编译/运行错误数**。退出码非零即失败。

每一条在起宿主之前都会先跑**静态门禁**（`brace` / `quotes` / `toplevel` / `deps` / `paintfix` /
`btnfocus` / `cellhover` / `fncalls`），不过就直接退出——免得带着语法或规则错误去跑十分钟的界面流程。

```bash
bash tools/run_all.sh        # 一键：静态自检 + 下面八条流程（串行，推荐）
bash tools/run_all.sh --fast # 只跑静态自检，秒级

bash tools/run_e2e.sh        # ① 基本流程：空状态 → 导入 → 写入 → 列表
bash tools/run_conflict.sh   # ② 冲突 → 改期 → 导出 → 往返幂等 → 回滚 → 关于页
bash tools/run_edge.sh       # ③ 边界字段（RRULE / EXDATE / RDATE / 转义 / 折行）与往返
bash tools/run_negative.sh   # ④ 异常输入：空输入 / 非 ICS / 空日历 / 残缺事件 / 不存在的日期
bash tools/run_festival.sh   # ⑤ 节假日标注 + 节日来源切换（含像素级颜色断言）
bash tools/run_layout.sh     # ⑥ 逐页布局几何（12 个界面状态，查零尺寸/越界控件）
bash tools/run_new.sh        # ⑦ 点格子写日程 / 重复规则 / 选中高亮 / 往返
bash tools/run_features.sh   # ⑧ 待办 / 心情 / 目标 / 彩蛋 / 日周月视图 / 吉祥物 / 胶囊
                             #    （语义断言 + 本地优先落盘与读回 + 9 个新界面几何扫描）
```

①–⑤、⑦、⑧ 查的是**功能对不对**（状态文本、像素颜色、往返幂等、与源码数据表交叉校验）；
⑥ 与 ⑧ 的第 [5] 步查的是**界面有没有坏掉**：把应用走到各个界面状态，每步对 `/snap` 快照做
几何检查（零尺寸 / 负坐标 / 右侧越界）。像素断言只覆盖「特意去取色的那几个点」，一个被压成
0 高的 Label 或跑到窗口右边的按钮不会让任何断言失败 —— 这道几何防线就是为它们准备的。
⑥ 覆盖**日程侧**（导入/冲突/导出/关于），⑧ 覆盖**新分区侧**（待办/心情/目标/彩蛋/日周视图）。

⑦ 是**唯一**以「不用 ICS、直接在界面上写日程」为入口的流程。它单独立项的原因：这条路径
（点格子 `pick_cell` → 新建面板 `save_new` → 落库 → 画布重绘）**没有 ICS 解析器兜底**，
前面六条一条都覆盖不到。它同时验证了「每年重复真的展开到次年」——用的是截图回读的事件点
像素，而不是「状态行说它是每年」这种自证式断言。

⑧ 覆盖 2026-10-01 新增的六个分区。它有一条别处都没有的断言方式：**与 `main.splash` 里的
数据表交叉校验**（把 `HISTORY` / `SOLAR_TERMS` 从源码里读回来，逐字比对界面上的字），
以及**本地优先的进程级证据**（杀掉宿主、换一个进程重新起、再读一次磁盘上的数据）。

可用 `PY=` / `OCTO_CARD_HOST=` / `PORT=` 覆盖环境探测。

**为什么推荐 `run_all.sh` 而不是自己写个 `for` 循环串起来**：这些流程共用同一个宿主进程
与远程控制端口，串行跑法的正确性完全押在「每条结束时宿主真的退了」上。一旦某条漏了收工，
失败会**出现在下一条**（端口被占 / 存储清不掉），报错信息与真正的原因隔了一层，排查成本极高
（本项目就因此误伤过一次，根因是 `run_festival.sh` 漏了收工）。`run_all.sh` 因此显式做了三件事：

1. 每条流程开跑前，确认端口 \($PORT\) 是空的——宿主的「就绪探测」只看端口有没有响应，
   若僵尸宿主还活着，新宿主绑不上端口，**探测却会打到僵尸身上**，那一条流程全程都在测别人的进程；
2. 每条流程结束后，无论它自己有没有收好，再兜底 `kill_host` 并校验端口已释放；
3. 存储**每轮换一个全新目录**（`app-data-<时间戳>-<pid>`，旧的尽力删）。
   不依赖「能否删掉上一轮的目录」——Windows 上进程刚杀、句柄未释放时 `rm -rf` 会**静默失败**，
   下一轮就带着上一轮的数据开跑，而布局树断言全过（数据是异步 `load()` 进来的），只有像素断言对不上。

每条流程各自的完整日志落在 `.runtime/run-all/<脚本名>.txt`，终端只摊出关键几行。

### ① 基本流程（`tools/run_e2e.sh`）

灌入 [`seed.ics`](seed.ics)（3 个事件：一个 UTC 定时、一个 `TZID=Asia/Shanghai` 带组织者的会、
一个 `VALUE=DATE` 全天）后，列表三组日期与星期全部正确，中文与 `Asia/Shanghai` 完整显示，
**编译/运行错误数 0**。

### ② 冲突流程（`tools/run_conflict.sh`）

灌入 [`conflict.ics`](conflict.ics)：一个 `10:30–11:30Z` 的「复赛宣讲会」，
故意撞上 `seed.ics` 里 `10:00–11:00Z` 的「黑客松初赛截止」。

| 步骤 | 实测结果 |
| --- | --- |
| 导入 `seed.ics` | 3 个事件 · 无冲突 |
| 导入 `conflict.ics` | 4 个事件 · **发现 1 处冲突** |
| 冲突详情 | **重叠 30 分钟** · 保留「黑客松初赛截止」 · 可动「复赛宣讲会（有约在前）」 |
| 应用建议 | **剩余 0 处冲突**，复赛宣讲会 `10:30 → 09:00`（紧贴前一个安排之后） |
| 导出 | 664 字节完整 ICS（4 个事件，含 `TZID` / `VALUE=DATE`） |
| **导出的文本原样再导入** | **新增 0 / 改期 0 / 跳过 4** |
| 回滚 | 已回滚到 4 个事件 |

倒数第二行是「导出不丢信息」的硬证据：如果 `TZID` 或 `Z` 后缀丢了，重新解析时事件会被判成新的，
「新增」就不会是 0。这条测试在本轮开发中确实抓出过两个会静默毁数据的缺陷（见下方提交历史）。

### ⑤ 节假日与节日来源（`tools/run_festival.sh`）

`/snap` 快照**只有 `i / ty / r / w`，不带颜色**，所以「绿点 = 放假、深灰点 = 照常上班、
赤陶字 = 调休」这三条语义**必须回读截图像素**才能验证。脚本会用 `tools/e2e.py dotcolor`
在截图里逐个标记点取 5×5 邻域投票定性，断言序列。

格子里除了点，**放假的每一天还会用绿色小字写出节日名**（国庆 7 天每一格都标「国庆」）——
光有绿点只能说明「这天放假」，说不出「放的什么假」。格子之间用 1px 分隔线隔开，
让「这一格是哪一天」不再糊成一片（做法是让容器的线色从格子间隙里露出来，不是逐格画 border）。
节日名超过 3 个字时取前 2 字：2025-10 的「国庆中秋」有 4 字，@9px 约 49px，
加上绿点与间距会超出格子内容宽（≈52px），实测被裁成「国庆中秂」。

⚠️ **格子里有三种同尺寸（3.5px）的小圆点**，快照里长得一模一样，只有回读像素才能分：
**放假绿点**（法定放假）、**深灰点**（节日但照常上班，如九一八 / 万圣节 / 长征）、
**赤陶点**（当天有日程）。所以「这个月有几个点」= 放假天数 **+** 节日上班天数
（+ 有日程的天数）。下表的期望值按这个恒等式推导，不是只数绿点。

| 步骤 | 期望 | 结果 |
| --- | --- | --- |
| 2026-09（中国） | 中秋 3 天放假 + 9/3 抗战、9/18 九一八 照常上班 + 9/20「班」字 | `WORK,WORK,OK,OK,OK` · `EVENT` |
| 2026-10（中国） | 国庆 7 天放假 + 10/22 长征 照常上班 + 10/10「班」字 | `OK×7,WORK` · `EVENT` |
| 2026-10（仅国际） | 国内标记全部消失，只剩万圣节**深灰点** | `WORK` · 无「班」字 |
| 2026-10（全部） | 7 绿 + 2 深灰（长征 + 万圣节）并集 | `OK×7,WORK,WORK` · `EVENT` |
| 2025-10（中国） | 国庆中秋 8 天 + 10/22 长征 照常上班 + 10/11 补班 | `OK×8,WORK` · `EVENT` |
| 2025-09（中国） | 无放假；9/3 抗战、9/18 九一八 照常上班 + 9/28「班」字 | `WORK,WORK` · `EVENT` |

> 为什么取色要「投票」而不是取中心像素：3.5px 的圆点在当前 DPI 下只有约 6px，
> 边缘一圈全是抗锯齿过渡色；而放假绿 `#15803d` 与照常上班灰 `#6b6560` 的**亮度几乎相同**
> （≈100 / ≈102），取中位色或「最深像素」都判不准。

> 「班」字的像素判定曾在 2026-10 出现过「失败、9 月通过」的记录，
> 怀疑采样窗口蹭到邻近的天气图标。**2026-10-08 未能复现**：
> 4 处「班」字判定全绿，且把窗口高度换回 412x892 跑同一份代码结果不变 ——
> 与窗口高度无关，也没有证据支持「蹭到天气图标」这个推测。
> 因此**没有改判定器**（`dot_kinds` 的 5×5 邻域保持原样）；
> 若将来真复现，先 dump 该月格子的原始矩形与 BANXY 再定位，不要先改期望值。

## ICS 支持范围

| 字段 / 特性 | 读入 | 导出 | 说明 |
| --- | --- | --- | --- |
| `VEVENT` / `VCALENDAR` | 是 | 是 | 多事件；`CRLF` 与折行按 RFC 5545 处理 |
| `DTSTART` / `DTEND`（UTC，`…Z`） | 是 | 是 | `Z` 后缀保留 |
| `DTSTART;TZID=…` | 是 | 是 | **带 `TZID` 参数原样写回**，不降级成浮动时间 |
| `DTSTART;VALUE=DATE`（全天） | 是 | 是 | `VALUE=DATE` 参数保留，且不参与自动改期 |
| `SUMMARY` / `LOCATION` | 是 | 是 | 文本转义（`\,` `\;` `\n`）双向处理 |
| `UID` / `SEQUENCE` | 是 | 是 | `UID` 用于判重；`SEQUENCE` 在列表里以 `# seq N` 显示 |
| `ORGANIZER` | 是 | 否 | 用于承诺权重判定（「有约在前」），导出时不重写 |
| `RRULE`（重复规则） | 原样保留 | 原样写回 | **导入的不展开**；界面上手写的四档会展开 —— 见下方限制 |
| 其余属性（`VALARM` / `ATTENDEE` / `CATEGORIES` / `CLASS` / `TRANSP` / `GEO` / `PRIORITY` / `CREATED` / `LAST-MODIFIED` / `X-*` …） | 原样保留 | 原样写回 | **不解析、不显示、但绝不丢弃**：整行原文留在事件里，导出时原样写回。容器属性（`BEGIN:VALARM`…`END:VALARM`）连包裹一起保留，导出仍是合法 ICS。导入面板会列出这次带进来了哪几类 |
| `VTIMEZONE`（区块定义） | 原样保留 | 原样写回 | 不解析、不做换算，见下方限制 |

## 已知限制

这一节写的是**本应用做不到的事**。列在这里而不是藏进发布说明，是因为
用户从商店页点进来先看 README —— 不写就会误判成「应用坏了」。

### 跨时区不做换算

ICS 里写 `DTSTART;TZID=America/New_York:20261103T090000` 时，本应用**按字面的
09:00 使用，不换算成你所在时区**。事件列表会在时间旁标「按字面」，让你能看出这件事。

原因不是「懒得做」而是「拿不到做所需的权威数据」：完整换算要读 `VTIMEZONE` 区块里的
`STANDARD` / `DAYLIGHT` 夏令时规则，而宿主本身**没有时区库**
（`makepad/platform/src/script/timer.rs` 的注释原文：「The platform has no timezone
database」）。仓促实现半套换算比不做更危险 —— 那会算出一个看起来对、其实错的时刻。
`VTIMEZONE` 区块的原文会被原样保留，导出时写回，你可以在别的软件里正常换算。

### Windows 上天气与城市选择拿不到数据

Windows 用户会看到天气栏一直是空的、换城市按钮点了没反应，而且**没有任何错误提示**。

这是**宿主网络层的缺陷，不是本应用的 bug**，本应用无法绕过：

```
makepad/platform/src/script/res.rs:574             平台自己设了一个「保留」header
 → makepad/platform/network/src/backend/windows/http.rs:43
 → makepad/platform/network/src/blocking_http.rs:220  is_reserved_header → 拒绝
 → makepad/platform/network/src/blocking_http.rs:513  "user-agent" 在保留名单里
```

只有 Windows 中招：Linux 与 Apple 后端是手写 socket 直接拼 header 字符串，
绕过了这个校验；只有 Windows 后端复用了 `blocking_http::Request`。
修复归属 makepad 仓库，本应用改不了。日历本体（导入 / 冲突 / 改期 / 导出）
在 Windows 上**完全正常**，只有这两项联网功能受影响。

## 冲突消解规则

两条时间区间重叠即判为冲突，重叠时长按时长量化（例如「重叠 30 分钟」）。至于**该挪谁**，
不随机挑，而是算一个承诺权重：

| 判定 | 触发条件 | 建议 |
| --- | --- | --- |
| 硬承诺 | 标题含 `截止` / `提交` / `deadline` / `答辩` / `面试` / `考试` | **保留**，不动 |
| 有约在前 | 带 `ORGANIZER`（说明是别人约的、或已有参与方） | **移出**，并给出新时段 |
| 全天事件 | `VALUE=DATE` | 不参与自动改期（把一整天的承诺降成 1 小时会议属于语义破坏） |

新时段的选择逻辑是「紧贴冲突对象之前或之后，且不与其余事件重叠」——所以上例里
`10:30–11:30` 会落到 `09:00–10:00`，正好接在 `10:00` 的截止之前。

## 数据来源与限制

- **数据来源：只有你自己粘贴的文本。** 宿主没有给脚本应用文件选择器，
  `clipboard` 权限也尚无可用路径，所以**粘贴是唯一输入通道**——这是平台约束，不是设计偷懒。
  仓库里的 `seed.ics` 和 `conflict.ics` 是自造的测试数据，不含任何真实个人信息。
- **节假日数据是内置常量，随版本冻结。** 节假日 / 节气 / 历史上的今天等日历相关模块**无网络权限**，
  因此法定节假日**只能内置**，不能联网拉取（`net` 仅给 Open-Meteo 天气一项用）。当前内置 **2025 与 2026** 两个年度，
  依据国务院办公厅发布的《关于 20XX 年部分节假日安排的通知》整理：
  放假区间、调休补班的日期都按官方安排写入 `bundle/main.splash` 的 `HOLIDAYS` /
  `WORKDAYS` / `CN_SPANS` 三个常量。**2027 年及以后不会自动出现**——这是刻意的取舍：
  宁可明确「没有数据」，也不要猜错让人误了上班。
  国际节日只收录**固定日期**的常见节日（元旦 / 情人节 / 妇女节 / 愚人节 / 劳动节 /
  儿童节 / 万圣节 / 平安夜 / 圣诞节），**不收录复活节、感恩节这类浮动节日**（需要天文算法）。
  国际节日只作提示，**不标注放假**——各国外汇/工作日规则不同，标错比不标更糟。
- **节气数据是算出来的，不是抄来的。** 同样是内置常量（没有网络权限），但它不是从某张表上
  誊写的：`SOLAR_TERMS` 覆盖 **2025–2030 六年共 144 个节气**，由
  `docs/` 下的一次性脚本按 **Meeus 天文算法**实算（太阳视黄经每 15° 一个节气）后固化成常量。
  为什么要自己算：**通用的「寿星公式」在 2026 年雨水上会差一天**（实测），
  这类「差一天」的错误在界面上和正确值长得一模一样，只能靠算法对算法才发现。
  六年之外没有数据，界面会退回近似公式并**带上「≈」前缀**，让人一眼看出这不是算出来的。
- **「历史上的今天」是选编，不是全集。** 内置 **75 条**，取向偏科学 / 技术 / 探索 / 文化，
  刻意避开政治与争议性事件。没有收录的那一天，界面写的是
  「这一天暂时没有收录（选编条目有限，不是全集）」——把边界写在界面上，而不是留白让人误以为坏了。
- **时间胶囊不做加密。** 它只是本地一条 `capsules.json` 记录，到期前界面不显示正文
  （显示「封存中 · M/D 解封」）。**它不是安全机制** —— 同机同权限下打开那个 json 就能看到内容，
  界面上也这么写。把它当「给自己一个仪式感」，不要当密码箱。
- **共享日历没有实时互通（能力边界，不是偷懒）。** 真正的多人同步需要一个后端，
  而本应用**用户数据**没有任何网络出口（`net` 仅给 Open-Meteo 天气一项只读 GET，不传任何用户数据），
  所以技术上做不到。
  「关于页」给的是这件事的最大诚实版本 —— **共享范围控制**：标记哪些事件愿意分享，
  导出共享包时**只带这些**，私密事件连包都不进。交换本身走用户自己的渠道（把包发给对方），
  权限边界由标记决定。这一段**直接写在应用界面上**，不指望用户回来读 README。
- **重复规则（`RRULE`）分两条通道，口径不一样，必须分开说：**
  - **导入通道（不展开）**：粘进来的 `RRULE` 只按第一个 `DTSTART` 处理，列表里一个「每周例会」
    只显示一行。`RRULE` 连同 `EXDATE` / `RDATE` 会**原样保留、原样写回导出**，不会静默丢字段。
  - **界面通道（展开）**：用「点格子 → 重复 → 保存」建出来的日程，`每天 / 每周 / 每月 / 每年`
    四档会真的展开，在对应日期的格子上显示事件点（每年重复的事件，次年同期也会出现）。
  - **界面通道只展开"朴素"规则。** 判定是轻量命中：按年 / 月 / 周 / 日的步长比对起始日。
    带任何修饰的规则（`INTERVAL` / `BYDAY` / `BYSETPOS` / `COUNT` / `UNTIL` …）**一律不展开**，
    只保留 `DTSTART` 当天一个点 —— 例如 `FREQ=WEEKLY;INTERVAL=2`（隔周）与
    `FREQ=MONTHLY;BYDAY=-1FR`（每月最后一个周五）都在此列。
    这是刻意的取舍：**宁可少标，不可乱标**（把隔周标成每周、把月末周五标成"和起始日同号"，
    比不标有害得多）。落地方式是一张白名单 `rrule_plain()`，回归见 `tools/rrule_guard.py`。
  - **已知的边界**：`FREQ=YEARLY` 起始于 2 月 29 日时，平年没有这一天，那一年就整年不出现
    （按 RFC 5545，无效日期直接跳过，不是顺延到 3 月 1 日）；`FREQ=MONTHLY` 起始于 31 日时，
    只有 31 天的月份才有标记。界面不会为这两种情况额外提醒。
- **用户数据留在本机**；`manifest.json` 申请 `storage`（本机存储）+ `net`（仅 Open-Meteo 天气一项只读 GET，不传任何用户数据）（详见 [PRIVACY.md](PRIVACY.md)）。
- **平台验证范围：Windows、macOS 与 Linux 均已实机验证；移动端仍未验证。**
  - **Windows**（初版开发者）与 **macOS**（2026-10-01 补齐）：跑通 8 道静态门禁与全部 8 条
    端到端流程，因此 `listing.json` 声明 `windows` + `macos`。
  - **Linux**（Ubuntu 24.04.5 LTS，2026-10-04 补齐）：`run_e2e.sh` 10/10 全绿，
    `run_conflict.sh` 17/21。**剩下4 条红不是应用缺陷，是夹具限制** ——
    断言只扫视口内文本（`/snap` 只返回视口内控件），而目标在视口外；
    同一份 bundle 在 v0.4.0 上跑出**完全相同的 4 条红**，与 Linux 无关。
    详细归因见 `docs/regression-status-2026-10-04.md`。
  - ⚠️ **Linux 复现前提**：须在 `Xvfb :99 -screen 0 1400x1050x24` 下运行。
    窗口默认 1400x1050 时，导入面板会被挤出视口，连「导入」按钮都点不到
    （症状与 P0-3 完全不同，别混为一谈）。
  - （macOS 侧补齐过程中修掉的三处「测试写死的隐含假设」：月份绝对定位、输入框清空、
    按钮掉出视口 —— 详见 `tools/` 内相应脚本的注释。）
  - **移动端**（iOS / Android）宿主尚未提供，故完全未验证，不在声明之列。
- **无账户与同步**：不登录、不跨设备同步、不订阅外部日历。

## 权限与隐私

**先说本应用自己做了什么，再引用宿主的原话** —— 顺序反过来读起来像在回避：

本应用申请 `storage`（本机存储）、`net`（**仅 Open-Meteo 天气一项只读 GET**，
2 个 host）、`model`（两处需你点击才发生的模型调用：冲突消解建议、AI 排程解析）、`mail`（仅在完整 OctoSense shell 中读取会议邀请并加入预览，不自动写入事件库）：

```json
{
  "capabilities": ["storage", "net", "model", "mail"],
  "network": {
    "hosts": [
      "api.open-meteo.com",
      "geocoding-api.open-meteo.com"
    ]
  },
  "id": "com.oma.octosense.calendar",
  "name": "OctoSense 日历"
}
```

逐项说清每一种能力用在哪、发出什么、什么时候发：

| 能力 | 用在哪 | 发出什么 | 什么时候 |
| --- | --- | --- | --- |
| `storage` | 事件库、天气缓存、导入快照、选定的天气城市 | **不发出任何东西** | 全程只在本机 |
| `net` | 月历格子的天气（`sys.weather` 逐日取数，冷启动一次后缓存本机）；把用户输入的城市名换成经纬度（`sys.geocodenum`） | 天气：经纬度与日期；换城市：**仅用户输入的城市名**。**都不带任何事件字段** | 天气冷启动一次；换城市只在用户点「应用」时；断网回落上次缓存 |
| `model` | 冲突详情区的「请模型给方案」；AI 排程面板的「解析」 | 改期：**仅这一条冲突的标题/权重/时长/规则建议**（匿名占位标识代替真实 UID，地点/描述/参与人/附件不发）；AI 排程：**你那句话经本地脱敏后的文本**（邮箱/URL/长数字串剥离，上限 200 字） | 只有用户点了对应按钮才发 |
| `mail` | 导入面板的「邮件」按钮：读取会议邀请类邮件并加入预览 | **只在完整 OctoSense shell 中可用**；读取主题/发件人/日期/时间，不读正文；**不会自动写入事件库** | 只有用户点了「邮件」按钮才发；`card-host` 无此服务，会友好降级 |

四条硬承诺，都有对应代码路径与测试：

1. **日程数据不出设备。** 导入、解析、冲突检测、改期、导出五条链路
   没有任何一处触及网络 —— 自动的对外请求只有天气，且只发经纬度与日期。
2. **`net` 的白名单只有两个域，都是 Open-Meteo 自家**：
   `api.open-meteo.com`（天气）与 `geocoding-api.open-meteo.com`（城市名 → 坐标）。
   第三个域 `archive-api.open-meteo.com` 早先声明了但代码实测零引用，v0.5.0 起不再声明。
   ⚠️ 清单里**没有** `location` —— 应用不申请定位权限、不做任何自动定位。
3. **`model` 只在你点按钮时才发，且只发一条冲突的最小信息。**
   模型给回的时段要穿过七道校验才允许写入，不合格当场回退规则引擎的方案。
4. **`mail` 只读邮件列表元数据，且只在完整 OctoSense shell 中可用。**
   读取主题/发件人/日期/时间，不读正文、附件、收件人；解析出的预览事件只进内存，
   不会自动写入事件库。`card-host` 未注册 mail 服务时友好降级。
5. **v0.6.0 新增的两个动作都是「本机」的，不发网络**（测试版内容）：
   - **剪贴板写入**：只有你点「↓ 导出」时才真的写入，写入的就是页面上已显示的那份
     ICS 文本，不含任何额外数据。启动时的能力探测**用不合规参数**（多传一个键），
     **不会真的碰你的剪贴板**。
   - **跳转设置页**：只有你点「去配置模型」时才打开宿主设置页；探测同样用不合规
     参数，不会真的打开任何界面。宿主不支持时**该按钮根本不显示**。
   ⚠️ 在当前已发布的宿主（rc.6）上，这两个动作**根本不会发生** —— 服务不存在，
   探测即回落。详见 [PRIVACY.md](PRIVACY.md) 第五、六节。

### 天气为什么是「选城市」而不是「自动定位」

初赛评委问的是「天气是不是只查了北京」。答案：**v0.5.1 起可以选城市了，
但仍然不做自动定位**——这是宿主能力决定的，不是偷懒。

宿主提供的定位接口 `sys.gps` 在**桌面宿主上恒定返回「无定位」**：
按宿主自己的源码注释，它「Fed by the Android LocationListener through JNI」
（`splash.rs` 的 `sys.gps` 实现），**只有 Android 接了定位服务**，
macOS / Windows 上没有 provider。因此在桌面端申请 `location` 权限
只会让商店弹出一句「使用你的位置」，却永远拿不到数据。

所以应用选了另一条路：**月历右上角的城市按钮 → 输入城市名 → 换坐标 → 按该坐标取天气**。
默认仍是北京，顶栏按钮显示当前城市名，不装作是自动定位。

![天气城市选择](docs/media/city-picker.png)

<sub>这张图是 [`01b-city.png`](bundle/screenshots/01b-city.png) 的裁剪版（只截城市输入区，
完整整屏图见链接）——商店截图是824×1702 的竖长图，直接放进正文会撑出一屏空白。</sub>

这条取舍在官方文档里也有依据——`ui-profile-l0.md` 写着
「a coordinate a card carries is a place the device is not」：
卡片自带一个坐标并不是「设备在哪」，如实标注才是诚实的做法。

**这一条能站住，是因为它真的能用**（`tools/verify_city.sh` 实测，12 项断言全过）：
输入「深圳」→ 落盘 `lat=22.54554 lon=114.0683` → 37 行天气缓存清空后按新坐标回填，
宿主运行错误 0。

逐项对照见 [PRIVACY.md](PRIVACY.md)。

**关于宿主对 `storage` 展示给用户的那句原话**：

> Keeps its own data on this device, in a space only it can read.
> Never contacts the network.

⚠️ 这句里的 `Never contacts the network.` **只描述 `storage` 这一种权限**，
不适用于整个应用 —— 本应用确实申请了 `net` 与 `model`。
所以「不联网」不成立，成立的是上表那三条具体边界。

## 演示视频

[![OctoSense 日历 · 演示视频封面](docs/media/octosense-demo-cover.jpg)](docs/media/octosense-demo-3min.mp4)

两个版本，都是**真实宿主里录的屏**（`tools/record_demo.py` 驱动远程控制桥逐步操作），
不是设计稿渲染、不是后期合成：每一段字幕对应的界面状态，都是那一步真跑出来的。

| 版本 | 时长 | 用途 | 文件 | BiliBili视频链接 |
| --- | --- | --- | --- | --- |
| 完整版 | 3 分 27 秒 | 答辩 / 完整流程：导入 → 冲突 → 改期建议 → 回滚 → 无损导出 | [`octosense-demo-3min.mp4`](docs/media/octosense-demo-3min.mp4) · 7.14 MiB | https://b23.tv/J2TaS04 |
| 精简版 | 1 分 39 秒 | 快速了解 / 商店页 | [`octosense-demo-1min30.mp4`](docs/media/octosense-demo-1min30.mp4) · 3.66 MiB | https://b23.tv/oRMzDi5 |

规格：824 × 1842（竖屏，跟随宿主窗口比例）· H.264 High + AAC · 24 fps · 带旁白音轨。

> **素材署名**：背景音乐为 Yiruma**《River Flows In You》**（版权作品，仅作本演示视频的铺底配乐、
> 不作再分发）；中文旁白由 macOS `say -v Tingting` 现场合成。
> 完整第三方清单见 [THIRD-PARTY.md](THIRD-PARTY.md)。

> 点封面或文件名即可在 GitHub 上打开该文件（文件页右上角是 **Download raw file**；
> `git clone` 后用任意播放器打开）。下一节是同一套流程的**逐段讲稿**，对着讲可以复现成片里的每一步。

## 演示脚本（2–3 分钟）

对着这条讲，每步都对应一条可核对的输出：

| 时间 | 动作 | 说这句话 |
| --- | --- | --- |
| 0:00 | 显示空状态 | 「它不联网、不要账号。进来是空的，因为数据只可能来自你粘贴的文本。」 |
| 0:15 | 导入 → 粘贴 `seed.ics` → 解析 | 「解析出 3 个事件，注意它认出了三种时间写法：UTC、上海时区、和全天。」 |
| 0:35 | 写入 → 滚动列表 | 「三个日期分组、星期、时间、地点、时区全都对上了。」 |
| 0:55 | 再导入 → 粘贴 `conflict.ics` → 写入 | 「新会议撞了已有的截止时间——**发现 1 处冲突**，不是笼统一句『有冲突』。」 |
| 1:20 | 点详情 | 「重叠 30 分钟。它判断『截止』是硬承诺要保留、带组织者的会要挪走，并给出具体新时段。」 |
| 1:45 | 点应用建议 | 「一处点击，冲突归零。改错了还能回滚。」 |
| 2:00 | 点回滚 → 再导入 → 导出 | 「导出的是完整 ICS。」（把输入框里 `TZID=` / `VALUE=DATE` 指出来） |
| 2:20 | 关掉网络（可选） | 「断网也照样跑完**核心日历**——天气一项首次冷启动需要联网拉一次，之后走缓存；除此之外没有任何网络出口。」 |
| 2:30 | 收尾 | 「导出的文本原样再导入，结果是『新增 0 / 改期 0 / 跳过 4』——这是不丢信息的判据。」 |

## 目录结构

```
bundle/                 提交给宿主的应用包
  main.splash           全部界面与业务逻辑（单文件）
  manifest.json         权限声明与完整性戳
  listing.json          商店元数据（描述/分类/截图/发布者）
  assets/icon.svg       应用图标（档案卷宗配色）
  screenshots/          商店截图（实机截取，非设计稿渲染）
  octo-mascot-*.webp    吉祥物素材（随包分发，不走 CDN）
tools/                  开发与实测工具（不属于应用运行时）
  _env.sh               共用环境探测（python / card-host / 端口 / 代理）
                        + static_gate 静态门禁 + boot_host/kill_host 宿主生命周期
  run_all.sh            一键全量回归：静态自检 + 八条流程串行（推荐入口）
  run_e2e.sh            ① 基本流程实测
  run_conflict.sh       ② 冲突·导出·往返·回滚实测
  run_edge.sh           ③ 边界字段与往返幂等实测
  run_negative.sh       ④ 异常输入实测（含「不存在的日期」）
  run_festival.sh       ⑤ 节假日标注 + 节日来源切换实测（含像素级颜色断言）
  run_layout.sh         ⑥ 逐页布局几何扫描（12 个界面状态 · 日程侧）
  run_new.sh            ⑦ 点格子写日程 / 重复规则 / 选中高亮 / 往返实测
  run_features.sh       ⑧ 新分区实测（语义 + 本地优先 + 几何扫描）
  shots.sh              可复现生成 bundle/screenshots/ 里的商店截图
  e2e.py                远程控制桥驱动（输入/点击/读文本/截图/取色）
  newflow.py            ⑦ 的交互驱动：点格子 → 写标题 → 循环重复 → 保存 → 翻月
  featflow.py           ⑧ 的交互驱动：六个分区语义断言 / --restore 重启读回 / --scan 几何扫描
  rrule_guard.py        ⑦ 的负向回归：带修饰的 RRULE 不得被乱标（白名单哨兵）
  shotnew.py            把界面摆到「正在写当天日程」的状态，供商店截图用
  layout_scan.py        在 /snap 上查零尺寸 / 负坐标 / 越界的可见控件
  zoom.py               纯标准库 PNG 解码：局部放大 + 像素采样（/snap 不带颜色）
  brace.py quotes.py deps.py toplevel.py   对 main.splash 的静态自检
                                           （括号平衡 / 引号配对 / 前向引用 / 顶层定义）
  paintfix.py           「画背景必须用 RoundedView/CircleView/SolidView」规则门禁
  btnfocus.py           「每个 ButtonFlat 都要写 color_focus」规则门禁
                        （漏了就点一下「消失」—— 见上方排障小节）
  cellhover.py          「点击层的状态色必须半透明」规则门禁
  fncalls.py            「调用了但没定义的函数」规则门禁
  fixtures/             负向用例的坏输入（非 ICS 文本 / 空日历 / 残缺事件 / 不存在的日期）
  drive.py dump_snap.py        早期驱动脚本与快照解析工具（保留备查）
seed.ics                基线测试数据（3 个事件，覆盖三种时间写法）
conflict.ics            冲突测试数据（与 seed 重叠 30 分钟）
edge.ics                边界测试数据（RRULE / EXDATE / RDATE / 转义 / 折行）
.github/
  ISSUE_TEMPLATE/
    bug-report.yml      问题反馈模板（字段对齐 SUPPORT.md 的要求）
    config.yml          空白 issue 开关 + 三个外链入口（安全 / 上游 / 构建）
  workflows/
    publish-app.yml     App Hub 发布工作流：推 tag 时生成带 GitHub 证明的
                        app.bundle.pack.json（无需发布者密钥）
review/                 发布审核记录（给 App Hub 维护者复核，非应用运行时）
  GATE.txt / GATE.json  hub check 的准入检查输出（PASSED，findings 为空）
  QUESTIONS.json        hub scan 的 7 个审核问题
  ANSWERS.md            发布方逐条答复（每条引用源码位置）
  README.md             这些文件的性质说明
PRIVACY.md              隐私说明（listing 的 privacy_policy_url 指向它）
SUPPORT.md              支持与报告渠道（listing 的 publisher.support 指向本仓库的
                        issue 列表，这份文档是那个页面的文字版）
SECURITY.md             安全策略（支持版本、上报方式、脱敏红线、影响范围）
docs/                   实测记录与调研笔记 + 演示视频
  media/                演示视频（完整版 3:27 / 精简版 1:39）与封面图
```

应用本身**只依赖 `bundle/` 里的内容**：一份 `main.splash` 加静态素材，没有第三方运行时依赖。

## 排障

**截图和当前操作对不上 / 点击像没生效。** 先查代理：

```bash
env | grep -i proxy
```

如果设了 `http_proxy`，**发往 `127.0.0.1` 的请求也会被送进代理**，返回 502 或上一帧的旧截图，
症状极具误导性。实测脚本已在 `tools/_env.sh` 里设好 `NO_PROXY=127.0.0.1,localhost` 并让
`curl --noproxy`；手工调试时请照做，并给截图 URL 加一个随机参数破缓存
（`/g?raw=1&t=$RANDOM`）。

**`FATAL: 宿主未就绪`。** 看 `.runtime/run.log` 尾巴。常见原因是端口被占
（换 `PORT=8199`）或 `--bundle` 路径不对。

**`octo check` 报 `REFUSED: listing: …`。** `listing.json` 有几条**硬上限**，
超了不是警告、是**直接拒收**（2026-10-01 撞到两次）：

| 字段 | 上限 |
| --- | --- |
| `keywords` | **≤ 10 条** |
| `screenshots` | **≤ 8 张** |

报错信息分别是 `listing has more than 10 keywords` / `listing has more than 8 screenshots`。
所以新增截图时**不能只往数组里塞** —— 要么替换掉信息量较低的那张，要么把多出来的
留在仓库里当证据、但不进 `listing.json`。改完重跑 `octo check bundle`，确认 `listing:` 那条 `REFUSED` 已消失
（本机 hub 因工具口径差异还会对 digest 报 REFUSED，属已知现象，见上文「走一遍准入检查」）。

（Windows 上还要给 `octo` 显式指 `.exe`：`OCTO_HUB=<…>/hub.exe OCTO_CARD_HOST=<…>/card-host.exe`，
否则它会报 `hub not found`。）

**界面文字被截断。** 宿主字体的宽度与浏览器差别很大（`font_code` ≈0.8 em、`font_regular` ≈0.9 em，
浏览器约 0.5 em），且每个 `Label` 另有约 7 px 水平开销。改文案或加字段后请重跑实测脚本确认。

**中文（尤其 CJK）只剩中间几条横，看着像个小点。** 这是宿主布局的一个坑，**不是没画出来**：

`Label{height: 19}` 放进 `flow: Down` 时，makepad 取 **`max(显式高度, 自然行盒)`**。
`font_size: 12` 的文字自然行盒**约 26 px**——也就是**写 19 / 21 / 23 都照样占 26**。
于是容器高度按「自己写了多少」估算就会**超支**，把后面的兄弟节点挤扁；
被挤扁的文字只剩中间一片像素。

实测数据（日历格子里那个「班」字）：

| 单元格高度 | 标记行实得高度 | 结果 |
| --- | --- | --- |
| 34 px | 8~13 px | 「班」= 2 px 残片 |
| 46 px | 17 px | 仍是残片 |
| **52 px** | **23 px** | **「班」完整清晰** |

两条经验：① 给**文字**留空间时按 `≈ 2.2 × font_size` 估行盒，容器给足；
② 排查这类问题要 dump 布局树**看兄弟节点的实测高度**（`python tools/e2e.py dump`），
不要看自己写了多少。`tools/run_festival.sh` 里那条像素断言就是防止它再次退化。

### 按钮点一下就「消失」——`ButtonFlat` 必须写 `color_focus`

**现象**：点一下「节日 中国」，它整块变白（像凭空消失），鼠标移上去又出现；
黑底的「导入」按钮点一下会变成白色。

**根因**（读 makepad 源码 `widgets/src/button.rs` 确认）：按钮的填充色是**四态混色**出来的 ——

```
fill = color.mix(color_focus, focus)
            .mix(color_hover, hover)
            .mix(color_down,  down)
            .mix(color_disabled, disabled)
```

`Hit::FingerDown` 里有一句 `cx.set_key_focus(...)`，所以按钮**被点一下就会拿到键盘焦点**
（`focus = 1`）。如果只写了 `color` / `color_hover` / `color_down`、**没写 `color_focus`**，
焦点态就回落到主题默认的 `theme.color_outset_focus`（浅色）——
浅底按钮看着「消失」，深底按钮看着「变白」。描边与文字同理
（`border_color_focus` / `draw_text.color_focus`）。

**修法**：每个 `ButtonFlat` 都写 `color_focus`（取和 `color` 同值），让「获得焦点」不改变外观。
全项目 16 个按钮已补齐，新增按钮必须照做。

**验证**：点一下按钮 → 用 `/m?k=move&x=&y=` 把指针移到别处 → `/g?raw=1` 截图 →
`tools/zoom.py` 回读按钮中心像素，应**仍等于 `color`** 而不是 `#ffffff`。

## 许可与第三方

- 本项目源码以 **Apache License 2.0** 发布，见 [LICENSE](LICENSE)。
- 界面中的章鱼吉祥物来自 **Noto Animated Emoji** 的 `:octopus:`（U+1F419），
  按 **CC BY 4.0** 使用，署名与应用内「关于」页见 [THIRD-PARTY.md](THIRD-PARTY.md)。
- 应用仅在「关于」页展示该素材以声明出处，**不做商业使用、不再分发素材库本身**。

---

## v0.5.3 更新日志（gap-fill 分支）

本版补齐官方 7 段指南中第 04 / 05 / 07 段缺失的能力，同时保持 ICS 往返完整性与单一写入点不变。

- **04 App Card 模拟视图**：冲突详情区新增「卡片视图」入口，应用内模拟一张桌面卡片，左右分栏展示「原会议」与「冲突预约」，并提供 1–3 个替代时段按钮；点击任一按钮即调用同一套 `reschedule()` 改期。
- **05 Mail 上下文**：`manifest.json` 新增 `mail` 能力；导入面板新增「邮件」按钮，调用 `host.request("mail.list")` 读取会议/邀请类邮件主题，解析为预览事件加入 `merged`，**不会自动写入事件库**。在 `card-host` 等未注册 `mail` 服务的宿主上友好降级，提示「邮件服务仅在完整 OctoSense shell 中可用」。
- **07 触发时机**：启动 `load()`、确认写入 `confirm_import()`、应用建议 `apply_advice()` 后自动重扫冲突；新增「事件变更后自动重扫冲突」开关，持久化到 `aux.json`，开启后每次事件变更（写入/新建/清空/回滚）都会自动重扫，发现新增冲突时状态条告警。
- **工程约束**：保持 `reschedule()` 为唯一写入点；全天事件仍不参与自动改期；冲突详情仍量化重叠时长；回滚仍基于快照；静态 13 道门禁与 8 条端到端流程全部通过。

---

## v0.5.4 更新日志（复赛评委建议 · 模型可解释性）

本版落实《初赛日历类四队仓库分析》中对 OMA 的 🟡 中·深度建议：让模型在冲突消解里「再往前一步」——不只给建议时段，还生成对保留决策的权重解读。写入路径与七道闸**零改动**。

- **模型解读文案**：`model.complete` 的 schema 新增 `keep_why` 字段（≤120 字），`AI_TASK` 同步要求模型解释「①为什么应保留固定事件（结合承诺权重）②新时段好在哪里」。模型方案通过 `ai_verify()` 七道闸后，解读展示在冲突详情的「卡片视图」面板（`card_ai_note`）；**被闸拦下的方案其解释一律不展示**——闸过的方案配闸过的解释。
- **邮件读取数量可设**：导入面板「邮件」区新增数量输入框，用户可设置读取最近 N 封（默认 20，合法范围 1–200，超出回退默认值并提示）。
- **不变式**：`reschedule()` 仍是唯一写入点；七道闸判定逻辑逐字未动（`test_ai_gates.py --sync` 通过）；ICS 往返 0/0/N 仍成立；`keep_why` 纯展示用途，不参与任何判定与写入。

---

## v0.5.7 更新日志（评审反馈修复 + 详情面板交互修复 + 新功能 e2e 固化）

本版承接 v0.5.5（周报）/ v0.5.6（版本历史与回滚、取消自动释放），落实 v0.5.6 评审报告 P0–P3 全部修复，并修复一个**用户真人实测复现**的详情面板交互缺陷。

- **事件详情面板 tab 「点了没反应」**（真人可见窗口复现）：双重根因 —— ①日视图下详情面板被挤到只剩 88px 可见、tab 内容全部在屏幕外（日历让位规则漏了详情/AI 排程/周报面板）；②makepad `TextInput.set_visible` 是空操作，笔记/纪要两个输入框永远同时占位。修复后面板占位居中、五个 tab 互斥切换、默认「笔记」页。
- **auto 事件重排正确性**：60 分钟待办不再被错误按 30 分钟重排；「事件详情」默认打开当天首个**活跃**事件（跳过已取消）；取消阻塞事件后 auto 事件正确前移到空档。
- **P0–P3 评审修复**：天气 re-eval 风暴防御、`HOST_ERROR_WHITELIST` 正则、shellsafe 自引用检测、mail capability 文档同步、rebalance 跨天时长、目标卡长标题挤占按钮、e2e 灌入预算缩放等（提交链见 [`docs/RELEASE-NOTES-v0.5.7.md`](docs/RELEASE-NOTES-v0.5.7.md)）。
- **测试固化**：历史回滚 + 取消后自动释放合并场景 e2e（18 项断言，含 UI 回滚闭环）；修复驱动「今天」与应用进程日期对齐（跨零点不再连锁崩）。
- **验证**：macOS 串行全量回归 **9/9 PASS**（详见 [`docs/REGRESSION-v0.5.7.md`](docs/REGRESSION-v0.5.7.md)）。

---

## v0.5.8 更新日志（AI 排程 auto 缺口修复 + 商店文案口径对齐）

本版修复代码评审发现的一个正确性缺口，并对齐商店 listing 与 README 的文案口径。功能面零新增、零 capability / network.hosts 变更。

- **AI 排程 auto 重排缺口**：`apply_ai_schedule()` 新建事件分支此前只写 `dtstart` / `dtend`，未写 `start_minutes` / `end_minutes` 即调用 `mark_auto()`——与 v0.5.7 已修的 `todo_schedule()` 缺口同构。后果是「取消自动重排」时真实时长丢失、被兜底成 30 分钟。修复：新建分支显式写入分钟字段。
- **listing 文案口径对齐**（`bundle/listing.json`）：
  - 补入 v0.5.7 release notes 头条；
  - 周报描述从「由 model.complete 生成文本」改为「纯本地文本拼装，不调用模型、不自动外发」（`generate_weekly_report()` 实为本地拼装，零模型调用）；
  - v0.5.6「不做搜索/统计/报告」改为「不再扩展新的搜索/统计/报告功能，保留本地手动周报入口」（代码入口仍在）；
  - 分区描述从「五个分区」改为「六个分区」，拆分「小知识 / 事件彩蛋」与「时间胶囊」，与本文档对齐。
- **发布文档回填**：`docs/RELEASE-NOTES-v0.5.6.md` 回填实测值（commit `9506aba` / Release id `411252144` / zip sha256 / blake3 `1a61cbac…`）；`docs/RELEASE-NOTES-v0.5.5.md` 标注为预发布草稿（v0.5.5 未单独发布，功能并入 v0.5.6）。
- **不变式**：`reschedule()` 唯一写入点、七道闸判定、ICS 往返 0/0/N 全部保持。

---

## v0.5.9 更新日志（双平台测试报告修复：版本号治理 + 测试链路根治）

本版依据 v0.5.8 Linux + Windows 11 两份测试报告修复。两份报告均确认**应用本体零缺陷**（全部失败落在测试设施与平台层），本版把双报告问题收敛为三类处置。**应用本体零功能改动**，不新增 capability / network.hosts。

- **关于页版本号漂移修复（Windows 报告 P1）**：写死的 0.5.4 与 manifest 0.5.8 不一致。现以 manifest.json 为唯一版本源，关于页改 0.5.9，并新增 `tools/version_gate.py` 静态门禁（13 → 14 道），漂移即红。
- **geocoding 域明确不删（驳回 Windows 报告 P3）**：该域经宿主内建 `sys.geocodenum` 调用、仅点城市按钮时触发，应用源码 grep 不到属预期（v0.5.1 误删教训）；listing.json 描述已补触发路径说明。
- **测试链路根治**：
  - T1（P1）run_festival「班」字硬性断言改读 `.snap.json` 快照文本（新增 `BAN_SNAP`），像素判色降级为 WARN——根治 Linux llvmpipe 下确定性失败（v0.5.8 Linux 报告 8/9 的唯一 FAIL）；
  - T2（P2）标记点断言从序列精确匹配放宽为集合匹配（颜色种类 + 个数），消除翻页竞态偶发红；
  - T3（P1）featflow 分区点击加判据校验 + 重试，消化 Windows 平台合成点击概率丢失（run_features 20 项连坐失败的工具侧根治，不改应用）；
  - T4（P3）新增 `tools/mkdev_bundle.sh` 一键剥签名副本，`boot_host` 报错补 `OCTO_BUNDLE` 提示。
- **Windows 天气 reserved-header（报告 P2）**：toolchain 源码已于 v0.5.7（2026-10-13）移除自定义 User-Agent，重编 card-host 后恢复；请测试机重编宿主后复测。
- **验证**：静态门禁 14 道全过；**全量回归 9/9 PASS**（macOS 串行：run_e2e 10/10 · run_conflict 21/21 往返 0/0/N · 新功能 18/18；应用/前置失败均 0 条，宿主 `[E]` 0）。
- **不变式**：`reschedule()` 唯一写入点、七道闸判定、ICS 往返 0/0/N 全部保持。

---

## v0.6.0 更新日志（新宿主服务适配 · 大版本起点）

> ⚠️ **本版是「测试版 / 提前适配版」。**
>
> v0.6.0 发的是**测试版**：目的是在宿主官方发布新版之前，先把新服务适配好、
> 让人先尝到鲜。**在当前已发布的宿主（desktop v0.1.0-rc.6）上，本版行为与旧版完全一致**，
> 没有任何功能性变化。
>
> **建议继续使用更新前的稳定版本（v0.5.9）**；本版仅供尝鲜与反馈，随时可能调整。
>
> 该提示在三处同步呈现，且由 `tools/version_gate.py` 静态门禁盯着
> （少一处即红，防止以后只改一处就发版）：
> 1. 商店列表页 `listing.json` 的 `subtitle` 前缀「【测试版】」
> 2. 商店详情页 `listing.json` 的 `description` 与 `release_notes` 开头
> 3. 应用内「关于」页的黄色横幅 + 版本行
>
> 发布稳定版时，这三处一并摘掉即可（门禁会跟着转绿）。

本版主题：**把上游 OctoSense main 新增的宿主服务提前适配好**。

已发布的宿主仍是 **desktop v0.1.0-rc.6**（2026-10-11），而上游 main（领先 337 commits）给脚本应用
加了三样宿主服务 —— **rc.6 全都没有**：

| 服务 | 上游位置 | 用途 |
| --- | --- | --- |
| `clipboard.write` | `crates/shell/src/app_clipboard.rs` | 一键复制文本 |
| `settings.open` | `crates/shell/src/app_settings_link.rs` | 跳到 AI Providers 配置模型 |
| `window.fullscreen` | `crates/shell/src/app_fullscreen.rs` | 窗口全屏 |

⇒ 本应用做「**有就用、没有就回落**」的适配：**rc.6 上的行为与旧版完全一致**，
而换到更新宿主后自动获得新能力，不需要再改一版。

### 用户能感知的变化

- **一键复制 ICS**：点「↓ 导出」后，若宿主支持 `clipboard.write`，ICS 文本自动进剪贴板，
  状态条直接说「已复制 N 个事件的 ICS 到剪贴板」。
  宿主要求「最近 5 秒内在应用窗口内点过」（`ACTIVATION_SECONDS = 5.0`），
  而**导出本身就是一次点击**，所以点导出即可复制。
- **手动复制路径永远保留**：文本照样先灌进输入框（页面中段立刻可见），一键复制只是锦上添花。
  宿主没有该服务、或这次调用被拒（宿主要求刚点过 / 不允许智能体代调），
  都会回落到原来的「复制即可带走」并**说明原因**，不会让用户以为复制成功了。
- **模型没配好时可一键跳去配置**：AI 改期与 AI 排程在「模型不可用」时多出一个「配置模型」入口，
  直达宿主的 AI Providers 设置页。**只有探测到宿主支持该服务时才显示** ——
  rc.6 上这个入口不会出现，而不是变成一个点了没反应的死按钮。

### 三条硬规矩（新增第 15 道静态门禁 `tools/host_compat_gate.py` 盯着）

1. **不能用 `runtime.describe` 探测** —— 2026-12-18 实测钉死：
   main 的那三个服务**都没有覆写 `HostService::api_methods()`**（默认空 vec），
   而 `host_api::describe_name()` 只查 METHODS 表与 runtime_features
   ⇒ 即便真机跑 main，describe 也只回 `supported=false / implemented=false`。
   实测（card-host 探针）：`runtime.describe {method:"clipboard.write"}`
   → `supported=false implemented=false authorization="unavailable"`。
   ⇒ **只能「直接调一次、读错误原文」**：宿主在家族未注册时**立刻**回
   `no service answers "<family>" on this device`（`appstore/src/services.rs:381`），
   不挂起、不超时 —— 这是可靠的快速失败路径。
2. **探测必须用不合规参数**，否则会**真的生效**：
   `clipboard.write` 传 `{text: "", probe: 1}`（多一个键 ⇒ 参数校验拒）；
   `settings.open` 传 `{pane: "__probe__"}`（未知 pane ⇒ `admit()` 先拒，走不到「打开设置」）。
   ⚠️⚠️ **绝不能传空串或真文本探测 clipboard.write**：main 会执行 `cx.copy_to_clipboard(&text)`，
   而移动端**没有 press 规则**（`decide()` 里 mobile 直接放行）⇒ 空文本探测会**真的抹掉用户剪贴板**。
3. **manifest 里不许声明 `host_api`** —— rc.6 会拒：实测报 `host_api requires host-api-v1`；
   加上 `requires:["host-api-v1"]` 后又报
   `app ... needs a host implementing app_policy.device_consent@1`（card-host 无此 ABI）。

### 宿主的 press 规则（供复审）

- 桌面要求「最近 5 秒内在应用**自身窗口**内按下过」，且**拒绝智能体的调用**
  （`may_prompt=false` ⇒ `agent_call:`）。应用内**按钮的 on_click 正好满足**。
- `clipboard.write` 与 `settings.open` **不消费** press（同一次点击里两个都能用）。
- 这三个服务**不需要**任何 capability（`No capability is needed`，上游原文）。

### 不变式

- **不新增** capability / `network.hosts`，日历数据仍全部留在本机；
- ICS 往返无损判定不变（导出文本原样再导入仍是「新增 0 / 改期 0 / 跳过 N」）；
- `reschedule()` 唯一写入点、AI 七道闸判定全部保持；
- rc.6 上**行为与 v0.5.21 完全一致**（宿主没有的路径全部静默回落）。

---

## v0.5.21 更新日志（官方宿主实机验证与修复全链）

本版主题只有一句话：**把「本地回归全绿」升级成「官方宿主可用」**。
v0.5.9 在 GOSIM 复赛按 `a9d8649` 评审后，我们在官方 **OctoSense 0.1.0-rc.6** 桌面宿主（真实
20M 指令预算 / 真实 `model.complete` / 真实 `mail.*` 服务）上完整跑通了应用，并把沿途发现的
**9 类问题全部修掉**。这些缺陷在本地 `card-host` 上**全部不可见**（card-host 无指令上限、
无 model、无 mail 服务）——这正是复赛评审扣分的三个点（指令预算 / model schema / mail 契约）的
同一根源。

**修复清单（按发现顺序，全部 rc.6 实测复现并回验）**：

1. **指令预算超限（评审点①）**：月历刷新 / 导入后 refresh 在 20M 池上超限，事件回调静默中断。
   根因经「查表短路探针」实证为 `cal_cells()` 首帧 `ensure_month_cache()` 的按日×按表双重查表。
   根治方案两层：① `month_cache_stub()`——eval 期先填 42 格空缓存，首帧只画占位，
   真正的构建收口到 `refresh_all()`（独立 handler、独占一池）；② `month_cache_build()` 索引化——
   放假/调休、节日名（含 `festival_mode` 优先级与 `cn_holiday_shown` 门）、天气图标三张表
   **每月各扫一遍**，按日装配零查表。boot 三个 eval epoch 的 `[E]` 由 3 → **0**。
2. **AI 改期回调崩溃（评审点②漏网）**：`ai_verify()` 对模型输出的 number 误调 `.to_f64()`
   （rc.6 的 `parse_json` 已把 JSON integer 解析为 number），「请模型给方案」回调必崩。
   改为直取 number；排程 schema 的 `pattern` 字段（rc.6 不支持）此前已删，保持不变。
3. **AI 排程可选字段崩溃**：宿主构造的 `model.complete` 输出对象**读缺失键直接抛**
   `property not found`——模型对可选字段会真省（如「一小时」无提醒需求 → 省 `reminder_minutes`）。
   修复：`reminder_minutes` / `participants` / `location` 列入 schema `required`，
   缺失即走 `!r.is_ok` 的干净失败路，不再炸回调；提示词补 location 指引。
4. **AI 超时**：`AI_TIMEOUT_SEC` 12s → 30s（Minimax 改期任务实测 12–15s，方案不再被误判「无响应」）。
5. **mail 契约（评审点③）**：① `mail.list` 先经 `mail.accounts` 取 `r.data[0].id`（此前直传导致
   "There is no such account"）；② 发件人字段名 `from` → `sender`；③ mail.list 消息无 `date` 字段，
   改传空串回退主题解析。
6. **邮件预览数据安全**：`add_mail_preview()` 在 `merged` 为空时只 push 邮件事件，而
   `confirm_import()` 是 `events = merged` **全量替换**——点「写入」会把事件库冲成只剩这一条。
   修复：先以事件库为底逐条拷入再追加，与 ICS 导入合并语义对齐。
7. **Splash 引擎适配**：正则不支持 `\s`（全库仅此两处）；`.exec()` 捕获分组拿不到 →
   邮件日期/时间解析弃用 regex，改 `to_chars()` **码点扫描**（与 ICS 解析同款原语）；
   `ok` 是保留字不能当变量名。
8. **字段完整性**：`reschedule()` 重建字面量写齐 `d8*` 七字段（writepoint 门禁④，不再只靠
   `event_finish` 事后补）；`save_new()` 补 `event_finish(ev)`（v0.5.9 起漏调，手工事件在
   月历热度 / 圆点 / 「最近日程」里全隐身）；重复事件**原发日**不再被「精确 + 展开」双重计数。
9. **工程治理**：`ipart`/`pad2` 定义挪到 `d8_*` 之前（建树前向引用清零）；
   关于页版本号与 manifest 单源（`version_gate` 绿）；测试夹具 `featflow.py` 兼容数组化数据表；
   rc.6 日志落点改为 `.runtime/`（可移植性门禁绿）；新增 `tools/run_e2e_rc6.sh`（官方宿主 E2E）。

**验证结果（全部实机）**：

| 宿主 | 结果 |
| --- | --- |
| card-host 全量回归（`run_all.sh` 9 套件串行） | **9/9 PASS**（静态 14 道门禁全绿） |
| 官方 OctoSense 0.1.0-rc.6 桌面宿主 E2E（`run_e2e_rc6.sh`） | **10/11**，`[E]` = **0** |
| rc.6 boot 指令预算（3 个 eval epoch 含天气 re-eval） | **[E] = 0** |
| rc.6 AI 排程（Minimax `model.complete`） | 草稿 → 确认 → 写入全通，含原必崩用例 |
| rc.6 AI 改期（冲突 → 请模型给方案） | 回调 + 七道闸正常，过闸方案正常构建 |
| rc.6 邮件全链（真实 Gmail 账户） | accounts → list → 候选 → 预览 → 写入全通 |

> rc.6 套件唯一的一红是「翻月未稳定」：官方桌面宿主对 `animating=true` 的卡片**每帧连续重绘**，
> 测试夹具「连续 0.3s 帧指纹一致」的判稳条件在此环境天然不成立（同一断言在 card-host 上通过）。
> 翻月本身功能正确（月份、节日标记、天气图标、补班字全部实测到位）——**非应用缺陷**。

**不变式**：`reschedule()` 唯一写入点、七道闸判定逐字未动（`test_ai_gates.py --sync` 通过）、
ICS 往返 `新增 0 / 改期 0 / 跳过 N` 仍成立、全天事件仍不参与自动改期、
权限声明（`storage` + `net` 两域 + `model` + `mail`）零新增。

---

## 参赛信息

**2026 GOSIM Agentic App Hackathon · 赛道：应用**

| 项 | 内容 |
| --- | --- |
| 队伍 | **OMA** |
| 成员 | `mark-liuzh`、`ody-cai`、`AAAston` |
| 应用 ID | `com.oma.octosense.calendar` |
| 版本 | `0.6.0`（**新宿主服务适配**：一键复制 ICS / 模型没配好时一键跳去配置——上游 OctoSense main 新增的三个宿主服务提前适配，rc.6 上自动回落） |
| 形态 | OctoSense 脚本应用（Splash），单 `main.splash` + 静态素材 |
| 能力 | `storage` + `net`（2 个 host：`api.open-meteo.com`、`geocoding-api.open-meteo.com`）+ `model` + `mail`（**不含** `location`） |
| 发布基准 | GitHub Release [`v0.5.21`](https://github.com/mark-liuzh/OctoSense-Calendar-OMA/releases/tag/v0.5.21)（id `420521924`；tag = `v0.5.21` = `7267275`；2026-10-22）· digest `17c9ac72…` |
| 准入检查 | **PASSED** —— `hub check bundle --allow-unsigned --publisher-key OMA=46b11cc1…` → **PASSED**，无警告（2026-10-22） |
| 验证 | card-host 全量回归 **9/9 PASS**（静态 14 道门禁全绿）· 官方 OctoSense 0.1.0-rc.6 E2E **10/11** · 宿主 `[E]` **0**（含 boot 3 个 eval epoch）· rc.6 AI 排程 / AI 改期 / 邮件全链（真实 Gmail）全通（2026-10-22） |
| 提交 issue | [#234（v0.5.21）](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/234) · [#232（v0.5.9）](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/232) · [#229（v0.5.8）](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/229) · [#223（v0.5.7）](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/223) · [#221（v0.5.6）](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/221) · [#217（v0.5.4）](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/217) · [#216（v0.5.3）](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/216) · [#212（v0.5.2）](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/212) · [#200（v0.5.1）](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/200) · [#198（v0.5.0）](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/198) · [#77（v0.4.1）](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/77) · [#60（v0.3.1）](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/60) · [#52（v0.3.0）](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/52) |

### ★ 当前权威值 = v0.6.2（2026-12-28）

### 上游宿主核查（2026-12-28，与上方具体发布版本无关）

> 这一节回答的是「上游有没有出新宿主版本、要不要适配」，**不随本仓库自身版本号变化**。

- **上游没有新发布版本**：最新桌面 release 与 tag 仍是 **desktop v0.1.0-rc.6**（2026-10-11）。
- **上游 main 有进展**：最新提交 `17e72c52`（2026-12-24），领先 rc.6 **384** 个提交。
- **但无需适配**：我们已适配的三个服务（`clipboard.write` / `settings.open` / `window.fullscreen`）
  在 main 上源码**零变化**，仍未覆写 `api_methods()`、仍不对应任何 `KNOWN_CAPABILITIES`。
  App Hub 的 `KNOWN_CAPABILITIES` 也仍是 120 项，无增无减。
- 完整的逐层核查证据（含 `studio.image`、`chosen_files` 为何不适用）见 [AGENTS.md](AGENTS.md) 的「上游宿主版本核查」小节。


> 本README 里**只有这一节**是当前权威值。其余「历史记录」节的 digest / signature 均已作废，
> 只为追溯留档，不可作为发布基准。

| 字段 | 值 |
| --- | --- |
| Commit | `8b00d8400672558d677f51ca9440047b5e0c64df`（main，v0.6.2） |
| Tag | `v0.6.2`（已推送） |
| capabilities | `["storage", "net", "model", "mail"]`（**不含** `location`） |
| network.hosts | `["api.open-meteo.com", "geocoding-api.open-meteo.com"]` |
| 验证 | 静态门禁 **17** 道全绿（含新增的 `digest` 与 `security_fixes`）· 官方 OctoSense 0.1.0-rc.6 E2E **10/11**（v0.6.1 实测）· 宿主 `[E]` **0**（2026-10-22）· v0.6.2 的 9 项安全修复各有独立静态判据（`tools/test_security_fixes.py`，21 项 PASS）· ⚠️ **本机无 card-host，v0.6.2 未跑端到端流程** |
| 往返无损 | 新增 0 / 改期 0 / 跳过 N（仍然成立） |
| Bundle blake3 | `c707bf7bd987b4802e1667e98f883b608b09e840a323a3e5c210d50a3162e77e`（由 `tools/digest_gate.py` 按上游 `digest_dir` 口径算出并交叉验证） |
| Publisher key id | 无（v0.6.1 起走 GitHub 证明路线；v0.5.21 及以前用 `OMA`） |
| Release | [`v0.6.2`](https://github.com/mark-liuzh/OctoSense-Calendar-OMA/releases/tag/v0.6.2)（**prerelease**，测试版；含 `app.bundle.pack.json` 等 3 个资产） |
| Release pack SHA256 | `fb47640f2849977e198adfa4f6f43c771abb01e92741da29a36832e5d9814429`（`app.bundle.pack.json` · 4,563,613 bytes；远端下载实测一致 ✅，与 `release-receipt.json` 相同） |
| Release 资产实测 | `hub publisher-unpack` → **PASSED，findings 为空**；`hub publisher-verify` → **PASSED**；解包出的 `main.splash` / `listing.json` 与仓库 `bundle/` **逐字节一致** |
| Workflow run | [52293224169](https://github.com/mark-liuzh/OctoSense-Calendar-OMA/actions/runs/52293224169)（`success`） |
| Attested manifest | `octosense-app-manifest.json`（带 `integrity.github`：`tag` / `commit` / `repository` / `workflow`）+ `requires: ["publisher-github-v1"]` |
| 提交 issue | 已提交 App Hub：[#234](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/234)（评论 id `7899181176`，issue 标题与 Version 字段已更新为 v0.6.1） |
| 发布方身份 | **GitHub 证明（`publisher-github-v1` / ADR 0002）** —— 自 v0.6.1 起不再使用发布者密钥 |

**`hub check` 已跑过**（2026-12-28，官方 hub 二进制实跑）：

```
com.oma.octosense.calendar 0.6.2 — PASSED
  [warning] publisher-signature: unsigned: accountability rests on the hub alone
  grants: capabilities {"mail", "model", "net", "storage"},
          hosts {"api.open-meteo.com", "geocoding-api.open-meteo.com"},
          storage 16777216 bytes, agent none
```

复核命令：

```bash
hub check bundle --allow-unsigned --publisher-key OMA=46b11cc186e7a8ea8688c9d5a246caeaa27e6e0c8ba2986547d7511c0b872380
```

**本版要点**（详见上方「v0.5.9 更新日志」节）：

- **版本号治理**：关于页与 manifest 对齐（0.5.9），新增 version_gate 静态门禁（13 → 14 道），漂移即红。
- **测试链路根治**：「班」字断言改快照文本（Linux llvmpipe 确定性失败根治）、标记点集合匹配、分区点击判据重试、mkdev_bundle 一键剥签名。
- **geocoding 域明确不删**（驳回 v0.5.8 Windows 报告 P3，v0.5.1 误删教训）；Windows 天气 reserved-header 随 toolchain v0.5.7 修复，重编宿主后复测。
- **不变式**：`reschedule()` 唯一写入点、七道闸判定、ICS 往返 0/0/N 全部保持。

详见 [`docs/RELEASE-NOTES-v0.5.9.md`](docs/RELEASE-NOTES-v0.5.9.md)（v0.5.9 发布说明）· 本节上方「v0.5.9 更新日志」。

### v0.5.8（历史记录，**已作废**）

v0.5.8（commit `a544150b`，App Hub [#229](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/229)）：
AI 排程 auto 缺口修复 + 商店文案口径对齐。digest `9a1f6a41…`、Release id `412195625`、
zip `octosense-calendar-0.5.8-bundle.zip` 均已作废，只为追溯留档。
详见 [`docs/RELEASE-NOTES-v0.5.7.md`](docs/RELEASE-NOTES-v0.5.7.md) · 本节上方「v0.5.8 更新日志」。

### v0.5.7（历史记录，**已作废**）

v0.5.7（commit `e83d4a3`，App Hub [#223](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/223)）：
评审反馈修复 + 详情面板交互修复 + 新功能 e2e 固化。digest `cb0bb395…`、Release id `411899329`、
zip `octosense-calendar-0.5.7-bundle.zip` 均已作废，只为追溯留档。
详见 [`docs/RELEASE-NOTES-v0.5.7.md`](docs/RELEASE-NOTES-v0.5.7.md) · [`docs/REGRESSION-v0.5.7.md`](docs/REGRESSION-v0.5.7.md)。

### v0.5.4（历史记录，**已作废**）

v0.5.4（commit `d1230d0`，App Hub [#217](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/217)）：
模型可解释性（`keep_why`）+ 邮件读取数量可设。digest `cc817864…`、Release id `410209599`、
zip `octosense-calendar-0.5.4-bundle.zip` 均已作废，只为追溯留档。
详见 [`docs/REALHOST-CHECKLIST-v0.5.4.md`](docs/REALHOST-CHECKLIST-v0.5.4.md)。

### v0.5.3（历史记录，**已作废**）

v0.5.3（commit `3d1b20e`，App Hub [#216](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/216)）：
补齐官方指南 04 App Card 模拟视图 / 05 Mail 上下文 / 07 触发时机自动扫描。
bundle blake3 `605ecdc0d5bb7b0f…` · Release id 410056868。

### v0.5.2（历史记录，**已作废**）

| 字段 | 值 |
| --- | --- |
| Commit | `57573c1`（分支 `main`） |
| Tag | `v0.5.2` |
| capabilities | `["storage", "net", "model"]` |
| Bundle blake3 | `767ca5cf7cf06a63c552a771c78426f9aad02d1b4b5b2c1ce80a08ed308f1f19` |
| Release | [`v0.5.2`](https://github.com/mark-liuzh/OctoSense-Calendar-OMA/releases/tag/v0.5.2)（id 409535893） |
| Zip sha256 | `0432bb12d946f3fe1001c148fdb8ed707f8689f02a6eb7a018dd18ae2c5b4f86` |
| 提交 issue | [#212](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/212) |

**本版要点**：

- **未知属性不再被丢弃**。`VALARM` / `ATTENDEE` / `CATEGORIES` / `GEO` / `X-*` 等
  本应用用不上的属性，导入时**整行原文留存**、导出时**原样写回**，并在导入面板
  如实告诉你这次带进来了哪几类。容器属性（`BEGIN:VALARM`…`END:VALARM`）连包裹
  一起保留 —— 导出仍是**合法 ICS**，别的日历软件能正常读。
- **改期会递增 `SEQUENCE` 并刷新时间戳**。此前序号原样透传，改期多少次序号都不变，
  任何标准日历客户端按 RFC 5545 §3.8.7.4 都会认为「这条从没被改过」而**静默丢弃**
  用户的改期结果。
- **全天事件不再产生「注定无效」的建议**。此前给全天事件算出「移到当天 09:00-21:00」，
  用户点采纳后应用静默返回、界面毫无反应（像按钮坏了）。
- **节假日数据收敛到 2025 与 2026**。此前那份 2027–2055 的数据由一个**自检就没通过**
  的生成器产出（含「2042 中秋 8/30」这种历法上不可能的日期），已整段删除 ——
  宁可明确没有数据，也不要猜错让人误了上班。
- **测试基建让回归结果重新可信**。两份跨平台测试报告里「十几条红」的读法全部指向
  同一问题：一条根因被放大成一串假 FAIL，而汇总里分不出哪些是真应用失败。
  本版给驱动步骤加了「前置失败即中断」，并把汇总分成「应用/断言失败（结论有效）」
  与「前置/夹具失败（不作应用结论）」两类。

⚠️ **本版仍然存在的限制**（详见上方「已知限制」节）：
Windows 上天气与城市选择拿不到数据 —— 那是**宿主网络层的缺陷，不是本应用的 bug**，
修复归属平台仓库，本应用无法绕过。

详见 [`docs/RELEASE-NOTES-v0.5.2.md`](docs/RELEASE-NOTES-v0.5.2.md) ·
回归记录 [`docs/regression-status-2026-10-11.md`](docs/regression-status-2026-10-11.md)。

### v0.5.1（历史记录，**已作废**）

> ⚠️ 本节所有 digest / signature 均**已作废**，当前发布基准见上方「当前权威值」。

| 字段 | 值 |
| --- | --- |
| Commit | `d47e64d`（tag = `main`） |
| Tag | `v0.5.1` |
| Bundle blake3 | `2d87d36d80d7e1886ff83f3bd9e2047d6352f15db5067bc835bb5ebf4ba352c0` |
| Signature (Ed25519) | `12146f93c520a587c162467ab201e6e310bbdac8ccc390855aae77aab8f0cd1d` |
| Release | [`v0.5.1`](https://github.com/mark-liuzh/OctoSense-Calendar-OMA/releases/tag/v0.5.1)（id 409003607） |
| Zip | 2,648,361 bytes · sha256 `63eeb48b…` |

### v0.5.0（历史记录，**已作废**）

> ⚠️ 本节所有 digest / signature 均**已作废**，当前发布基准见上方「当前权威值」。

| 字段 | 值 |
| --- | --- |
| Commit | `7e6fd1ac5bda1493d43f4cb52ce734dfc219d46b`（分支 `v0.5.0-dev`，已 fast-forward 并入 `main`） |
| Tag | `v0.5.0` |
| Bundle blake3 | `05c9de8b2fdd7b39420ce9ae6a5d0d14b39c21d19f779434360d3d308fef3215` |
| Signature (Ed25519) | `b64125073e2d5af670dc42ef614a3ff5…` |
| Publisher key id | `OMA`（沿用 v0.4.1 的同一把钥匙） |
| capabilities | `["storage", "net", "model"]` |
| network.hosts | `["api.open-meteo.com"]` |
| Release | [`v0.5.0`](https://github.com/mark-liuzh/OctoSense-Calendar-OMA/releases/tag/v0.5.0)（id 408621775） |
| Zip | `octosense-calendar-0.5.0.zip` · 2,135,365 bytes（22 files） |
| Zip sha256 | `e860406848bae6b2b6b61419442244a08181a1f860c51369ccf5a9735d535548` |

**五处一致性**（v0.4.1 曾因 digest 撕裂返工三次，故逐处验过）：
① 仓库 `v0.5.0:bundle/manifest.json` ② 工作区 `bundle/`
③ 从 GitHub Release 下载的 zip 解包 ④ 对解包件跑 `hub check` → **PASSED**
⑤ zip sha256 本地与远端下载件一致。①②③ 的 digest 与 signature 完全相同。

**`model.complete` 成功路径：v0.5.21 起已实机验证**（2026-10-21，官方 OctoSense
0.1.0-rc.6 桌面宿主 + Minimax `MiniMax-M3.1-Flash`）：AI 排程「输入自然语言 → 草稿 →
确认 → 写入事件库」全通；AI 改期「请模型给方案 → 七道闸 → 过闸方案正常构建」全通。
此前只能本地验证的部分（七道闸判定逻辑）仍保留为常驻门禁
（`tools/test_ai_gates.py`，38 条用例；`--sync` 会把13 条拒绝理由与
`ai_verify` 逐字比对，避免夹具漂移成假绿）。

### v0.4.1（历史记录，**已作废**）

> ⚠️ 本节 digest `eb64816c…` **已作废**，当前发布基准见上方「当前权威值」。
> 本节保留了那次返工的过程记录：manifest 里的 digest 曾与 bundle 实算不一致，
> 靠「逐处实算 + 对解包件跑 `hub check`」才查出来。
> 逐处核对结论见 [`docs/RELEASE-NOTES-v0.4.1.md`](docs/RELEASE-NOTES-v0.4.1.md)。

**修订链**：

| 版本 | commit | bundle_blake3 | signature | 备注 |
| --- | --- | --- | --- | --- |
| issue #77 描述原始 | `5621ab9…` | `71f671f5…` | `07ce03fd…` | 2026-10-04 提交，已过期 |
| 第一条更正评论（已删） | `f4e59973…` | `cfcf3b9e…` | `59d4b56a…` | **幽灵值**——从未对得上 git HEAD bundle 实算 |
| 第二次更正（18:35） | `c0d4964…` | `25283a80…` | `12b8d226…` | 20:48 改 `listing.json` 截图清单后已过期 |
| **v0.4.1 当时的权威**（2026-10-06 20:48，**已被 v0.5.1取代**） | **`a0c9594…`** | **`eb64816c…`** | **`a1eff36a…`** | 与当时的 git HEAD bundle 实算 blake3 一致，本机 hub check **PASSED** |

**为什么前面几条都不对**：`cfcf3b9e…` 是 mark-liuzh 在 `8100baf` commit 手工塞进 manifest 的"幽灵值"，从来没对应实际 bundle 字节。`25283a80…` 是 18:35 第二次重发布时的有效值，但 20:11 的 `73d1854` 把 `listing.json` 的商店截图清单从 7 张换成主线叙事 6 张 + 彩蛋 1 张（撞 listing 最多 8 张上限，砍掉与叙事重叠的 08/09/11），bundle 字节随之改变、重签为 `eb64816c…`。发布基准因此前移到 `a0c9594`。

**v0.4.1 当时的权威值**（digest `eb64816c…`，已被 v0.5.1 取代）：

| 字段 | 值 |
| --- | --- |
| Commit | `a0c9594752830d583f9cd532f5e79f43b313a51e` |
| Tag | `v0.4.1` + `v0.4.1-r3`（同一 commit） |
| Bundle blake3 | `eb64816c9b9407395fadd33712d2625be53baba030b0ae301d32ca45a69f073a` |
| Signature (Ed25519) | `a1eff36a89102a336a5aa8fec565901a96739859eed0af8e08f9686c0da1af6bd5df1449a5d542274e36259a97c7f79a9304a81b3e8d35d71cd844a7b5a4370f` |
| Publisher key id | `OMA` |
| Release | [`v0.4.1-r3`](https://github.com/mark-liuzh/OctoSense-Calendar-OMA/releases/tag/v0.4.1-r3)（id 404703213） |
| Zip size | 2,129,680 bytes |
| Zip sha256 | `7849c9bfd42c0535af86410bca0bb3da8bb6439e86a80832d3d4168d0e3a7d13` |

**路径 A 已完成（2026-10-06 20:48 第三次重发布）**：

1. ✅ 删除旧 GitHub Release 402947280（含旧 zip 2,563,449 bytes / digest `cfcf3b9e…`）
2. ✅ 删除第二次重发布的 Release 404586535（旧 zip 2,129,679 bytes / digest `25283a80…`）
3. ✅ Tag `v0.4.1` force-update 到 `a0c9594`；另建 `v0.4.1-r3` 同指该 commit（GitHub Release 不允许复用已存在 tag）
4. ✅ 新建 GitHub Release 404703213，上传 r3 zip（2,129,680 bytes + sha256，实测下载校验一致）
5. ✅ Release 404703213 的 zip 即v0.4.1 的权威件（2,129,680 bytes + sha256，实测下载校验一致）
6. ✅ Issue #77 描述 digest / signature / commit 同步更新到 r3
7. ✅ Issue #77 第三次重发布评论（id [`6016799102`](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/77#issuecomment-6016799102)）记录 `25283a80…` → `eb64816c…` 的原因

**下载与校验**：

- GitHub Release（r3，v0.4.1 当时的权威件）：https://github.com/mark-liuzh/OctoSense-Calendar-OMA/releases/tag/v0.4.1-r3
- Git commit：https://github.com/mark-liuzh/OctoSense-Calendar-OMA/commit/a0c9594752830d583f9cd532f5e79f43b313a51e
- SHA256 校验：`7849c9bfd42c0535af86410bca0bb3da8bb6439e86a80832d3d4168d0e3a7d13` ✅（2026-10-06 实测下载一致）

**Hub check 状态**：

```sh
hub check bundle --allow-unsigned --publisher-key OMA=46b11cc186e7a8ea8688c9d5a246caeaa27e6e0c8ba2986547d7511c0b872380
```

→ **PASSED**。

完整对照与历史背景见 [`docs/RELEASE-NOTES-v0.4.1.md`](docs/RELEASE-NOTES-v0.4.1.md)「⚠️ 准入检查」一节。

## 致谢

感谢所有为本项目提供支持的贡献者。本表由维护者手动登记，涵盖代码与非代码贡献，不依赖 Git 提交统计。

| 贡献者  | 贡献类型 | 具体贡献 | 主页 / 链接 | 备注 |
| :--- | :----- | :------------- | :---------------------------- | :-------- |
| ody-cai | 代码 | 核心功能开发、缺陷修复 | <https://github.com/ody-cai> | 无 |
| mark-liuzh | 文档 | 核心功能开发、缺陷修复 | <https://github.com/mark-liuzh> | 无 |
| AAAston | 维护 | README、使用说明与教程 | <https://github.com/AAAston> | 项目制作期间使用ody-cai账号提交 |

**备注**：AAAston较为特殊，其在项目期间使用ody-cai的账号提交更新
