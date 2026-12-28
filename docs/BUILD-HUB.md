# 本地构建官方 `hub`（生成 `review/GATE.*` 的前提）

> 2026-12-28 实测走通。完整版（含排障速查表）在工作区的
> `.toolchain/BUILD-HUB.md`；本文件是仓库内的精简版。

## 为什么需要自己构建

`review/GATE.txt` / `review/GATE.json` 是官方 `hub` 的输出。
**手工编一份「PASSED」是伪造证据** —— 一旦与审核者自己跑的结论对不上，
整份材料的可信度就没了。而 `hub` 没有预编译分发，只能自行构建。

## 步骤

```bash
export PATH="$HOME/.cargo/bin:$PATH"        # Rust 不在默认 PATH 里

mkdir -p hubbuild && cd hubbuild
git clone --depth 1 https://github.com/OctoSense-org/Octoscript-Makepad.git octoscript-makepad
python3 octoscript-makepad/tools/runtime.py prepare --root "$PWD"

git clone --depth 1 --filter=blob:none --sparse \
  https://github.com/OctoSense-org/OctoSense-App-Hub.git app-hub
cd app-hub
git fetch --depth 1 origin 655114c4943cd2490daaefa2173e7b5aaa20669f
git checkout 655114c4943cd2490daaefa2173e7b5aaa20669f
git sparse-checkout disable                # ← 必须，否则缺 workspace 成员

cd ..
ln -sfn ../makepad app-hub/../makepad 2>/dev/null || true   # app-hub 必须与 makepad 同级
cd app-hub && cargo build --release -p octosense-app-hub   # ← 不要加 --locked
```

产物：`app-hub/target/release/hub`

## 四个必踩的坑

| 坑 | 后果 |
|---|---|
| 忘 `git sparse-checkout disable` | `failed to load manifest for workspace member crates/appstore` |
| `cargo build` 加了 `--locked` | `cannot update the lock file ... because --locked was passed`（patch 指向本地路径会让 lock 需要更新） |
| `app-hub` 不与 `makepad` 同级 | `unable to update .../makepad/libs/ai/services`（`Cargo.toml` 的 patch 路径是 `../makepad`） |
| `runtime.py prepare --root` 传错 | `Run the runtime tool from ROOT/octoscript-makepad`（脚本必须在 `<root>/octoscript-makepad/`） |

## 用法

```bash
HUB=app-hub/target/release/hub

$HUB check bundle --allow-unsigned          # 人类可读
$HUB check bundle --allow-unsigned --json    # 机器可读
$HUB scan bundle --packet PACKET.json        # review packet（questions 在 packet 里）
$HUB stamp bundle                            # 重算并写回 manifest 的 digest
```

⚠️ `hub scan` **不把问题列表打到 stdout** —— 它写 packet 到 `--packet` 指定的
文件，packet 的 `questions` 字段才是那 7 个审核问题。

⚠️ `hub check` 必须带 `--allow-unsigned`（自 v0.6.1 起 bundle 不带旧 Ed25519
签名，走 GitHub 证明路线；不加会报 `this hub requires a signed manifest`）。

## 与本仓库新加的门禁的关系

本仓库的 `tools/digest_gate.py` 复刻了上游 `digest_dir` 的摘要口径，
用于**在本地就发现**摘要失配（否则要等审核才炸）。2026-12-28 实测三方一致：

| 来源 | digest |
|---|---|
| 官方 `hub check` | `c707bf7b…` |
| `tools/digest_gate.py` | `c707bf7b…` |
| `bundle/manifest.json` | `c707bf7b…` |

⇒ 门禁可以放心当门禁用；改动 bundle 后用它 `--stamp` 重算即可。
