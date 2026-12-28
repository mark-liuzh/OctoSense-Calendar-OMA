# Release review records / 发布审核记录

本目录保存**发布方自评**记录，供 App Hub 维护者复核。当前对应版本 **v0.6.2**。

| 文件 | 内容 | 生成方式 |
|---|---|---|
| `GATE.txt` | 准入检查的完整输出 | `hub check bundle --allow-unsigned` |
| `GATE.json` | 同上，机器可读 | `hub check … --json` |
| `QUESTIONS.json` | 扫描包里的 7 个问题（纯问题列表） | `hub scan bundle --packet` 后取 `questions` 字段 |
| `ANSWERS.md` | 发布方对这 7 个问题的逐条答复 | 人工撰写，每条引用源码函数名 |

## 性质说明

- **`ANSWERS.md` 是发布方的自评，不是维护者的结论。** 审核以 `bundle/` 中的
  实际字节为准。
- **`GATE.txt` / `GATE.json` 必须由官方 `hub` 真实产出，不得手工编造。**
  当前这两份是 2026-12-28 在本机用官方 `hub` 二进制实跑出来的：
  `hub check bundle --allow-unsigned` → **PASSED**，
  `hub check bundle --allow-unsigned --json` → 同上（机器可读）。
  另有 `.github/workflows/admission-check.yml` 在 CI 里跑同一套命令并产出
  artifact，**发版前应以下载到的 artifact 为准**。
  手工编一份「PASSED」是伪造证据 —— 一旦与审核者自己跑的结论对不上，
  整份材料的可信度就没了。
- 完整的扫描包（含 bundle 全量快照，~676 KB）**不进 git**，
  按 App Flow 的惯例（原始扫描包属于本地开发产物）。
  需要时用 `hub scan bundle --packet <out.json>` 重新产出。

## ⚠️ 本目录记录的版本与摘要

`GATE.txt` / `GATE.json` 验证的是**它们被生成那一刻**仓库里那一份 bundle。
当前 v0.6.2 的 bundle 摘要为
`5204b48718636a992af8604b78e3e113bafe1735686c5f3cd228c78e840400b4`。

该摘要有**三方独立一致**作为交叉验证：

| 来源 | 值 |
|---|---|
| 官方 `hub check` 实跑产出 | `5204b487…` |
| 本仓库 `tools/digest_gate.py`（纯 Python BLAKE3 + 自实现排序） | `5204b487…` |
| `bundle/manifest.json` 的 `integrity.bundle_blake3` | `5204b487…` |

⚠️ **若 `bundle/` 里的任何字节变了，本目录的记录即失效** ——
`tools/digest_gate.py` 这道静态门禁会当场变红（它比对
`manifest.json` 的 `integrity.bundle_blake3` 与实际字节）。
门禁红了就说明：要么重新生成 GATE 记录，要么把 bundle 改回去。

重算与校验：

```bash
python3 tools/digest_gate.py bundle         # 校验：失配即红，退出码 1
python3 tools/digest_gate.py --stamp bundle  # 重算并写回 manifest
```

## 本版的特别之处

v0.6.2 是**测试版**，且相对 v0.6.1 有**实质行为变化**（9 项安全修复），
详见 `../docs/RELEASE-NOTES-v0.6.2.md`。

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

⚠️ **`hub publisher-prepare` 会自己重算 bundle 摘要并写回 manifest**
（上游 `publisher_tools.rs`），所以发版时摘要会自动更正；
但本目录的 GATE 记录仍需按上面的说明重新生成。

⚠️ **v0.6.0 的 tag 在工作流加入之前就已推送**，跑出来的 attested pack 失败于
`publisher-prepare`（该步骤拒绝对已签名清单做 prepare）。按 App Hub 官方规则
「a correction needs a higher version and a new tag」，保留 `v0.6.0` 原样、发 `v0.6.1`。
工作流因此也加了 `workflow_dispatch`（可对已存在的 tag 补跑，
并确保用 tag 指向的 commit 而非 dispatch 所在分支的 commit）。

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
