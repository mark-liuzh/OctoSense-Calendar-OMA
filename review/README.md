# Release review records / 发布审核记录

本目录保存 v0.6.0 的**发布方自评**记录，供 App Hub 维护者复核。

| 文件 | 内容 | 生成方式 |
|---|---|---|
| `GATE.txt` | 准入检查的完整输出 | `hub check bundle --allow-unsigned --publisher-key OMA=…` |
| `GATE.json` | 同上，机器可读 | `hub check … --json` |
| `QUESTIONS.json` | 扫描包里的 7 个问题（纯问题列表） | `hub scan bundle … --packet` |
| `ANSWERS.md` | 发布方对这 7 个问题的逐条答复 | 人工撰写，每条引用源码位置 |

## 性质说明

- **`ANSWERS.md` 是发布方的自评，不是维护者的结论。** 审核以 `bundle/` 中的
  实际字节为准。
- `GATE.txt` / `GATE.json` 验证的是**当前仓库里这一份** bundle，
  摘要 `216ae2b44cf953eeb0f9d73383a74076ca1cdbbb7d3db2656e1a76367f608d81`。
  它**不**代表 App Hub 目录已收录该版本 —— 目录收录是维护者的独立决定。
- 完整的扫描包（含 bundle 全量快照，681 KB）**不进 git**，
  放在被忽略的 `build/scan-packet-v0.6.0.json`，按 App Flow 的惯例
  （原始扫描包属于本地开发产物）。

## 本版的特别之处

v0.6.0 是**测试版 / 提前适配版**，详见 `../docs/RELEASE-NOTES-v0.6.1.md`。
「测试版」标注落在 4 处，并由 `tools/version_gate.py` 静态门禁盯着同步：

1. 应用内「关于」页黄色横幅（`bundle/main.splash`）
2. 商店列表页 `bundle/listing.json` → `subtitle` 前缀「【测试版】」
3. 商店详情页 `bundle/listing.json` → `description` 开头
4. 商店详情页 `bundle/listing.json` → `release_notes` 开头

发布稳定版时，四处一并摘掉即可（门禁会跟着转绿）。

## GitHub 证明的 Release

App Hub 只接受**带 GitHub 证明的 Release**。本仓库用
`.github/workflows/publish-app.yml` 在 tag 推送时生成
`app.bundle.pack.json` + `octosense-app-manifest.json` + `release-receipt.json`
三个资产，由 GitHub 的 `actions/attest` 对精确清单做证明。

v0.6.1 的 attested pack 由该工作流在 tag 推送时**自动生成**
（run `50710748410`，**success**）。

⚠️ **v0.6.0 的 tag 在工作流加入之前就已推送**，跑出来的 attested pack 失败于
`publisher-prepare`（该步骤拒绝对已签名清单做 prepare）。按 App Hub 官方规则
「a correction needs a higher version and a new tag」，保留 `v0.6.0` 原样、发 `v0.6.1`。
工作流因此也加了 `workflow_dispatch`（可对已存在的 tag 补跑，
并确保用 tag 指向的 commit 而非 dispatch 所在分支的 commit）。
