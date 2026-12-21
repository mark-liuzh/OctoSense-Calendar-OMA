#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""版本号一致性门禁（v0.5.9 A1）。

背景：v0.5.8 关于页写死「版本 0.5.4 · Apache-2.0」，而 manifest.json 已是
0.5.8 —— 用户无法确认实际运行版本（v0.5.8 Windows 报告 P1，本地已核实）。
发版流程以 manifest.json 的 version 为唯一版本源；本门禁保证
manifest.version == 关于页版本串，漂移即红。

用法（与其余静态门禁一致）：
    python3 tools/version_gate.py bundle/main.splash
退出码：0 = 一致；1 = 漂移或任一处缺失。
"""
import json
import os
import re
import sys

# 只认关于页 Label 的 text 串（注释里回溯历史版本不算数——
# v0.5.9 首跑就抓到 L10622 注释里的「版本 0.5.2 ·」误报）。
ABOUT_RE = re.compile(r'text:\s*"版本\s+(\d+\.\d+\.\d+)\s*·')

# ── 测试版声明（v0.6.0）───────────────────────────────────────────────
# 背景：v0.6.0 是**提前适配**上游新宿主服务的测试版，发给用户前必须
# 讲清楚「这是测试版，建议继续用更新前的稳定版」—— 只写在商店文案里不够，
# 因为用户可能是从旧版自动更新上来的，第一眼只看应用内「关于」页。
#
# 三处必须同步，缺一处即红：
#   1. 关于页横幅标题含「测试版」
#   2. 关于页劝退句含「建议继续使用更新前的稳定版本」
#   3. 商店文案（listing.json 的 release_notes）含「测试版」+ 劝退句
#
# 为什么放在 version_gate 而不是新开一道门禁：版本号与「这是不是测试版」
# 是**同一次发版决策**的两面 —— 提版号时最容易忘记改测试版标记，
# 挂在已有的版本门禁上，比再加一道容易忘跑的门禁更有效。
BETA_BANNER_RE = re.compile(r'text:\s*"测试版\s+v?\d+\.\d+\.\d+')
# listing.json 是纯 Markdown，没有 Splash 的 `text: "..."` 语法 ⇒ 单独一套正则。
# ⚠️ 锚定「【测试版」这一对全角方括号 + 紧跟版本号，
#   避免「描述正文里偶然提到『测试版』三个字」被误判成有横幅。
BETA_BANNER_MD_RE = re.compile(r'【测试版\s*v?\d+\.\d+\.\d+')
BETA_ADVICE_RE = re.compile(r'建议继续使用更新前的稳定版本')


def fail(msg):
    print("FAIL: " + msg)
    sys.exit(1)


def main():
    if len(sys.argv) < 2:
        fail("用法: version_gate.py <main.splash>")
    splash_path = sys.argv[1]
    manifest_path = os.path.join(os.path.dirname(os.path.abspath(splash_path)),
                                 "manifest.json")
    if not os.path.exists(manifest_path):
        fail("找不到 manifest.json（应与 main.splash 同目录）：" + manifest_path)
    try:
        manifest = json.load(open(manifest_path, encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        fail("manifest.json 解析失败：%s" % e)
    mver = str(manifest.get("version") or "")
    if not re.fullmatch(r"\d+\.\d+\.\d+", mver):
        fail("manifest.version 不是 X.Y.Z 形状：%r" % mver)

    try:
        src = open(splash_path, encoding="utf-8").read()
    except Exception as e:  # noqa: BLE001
        fail("读不到 %s：%s" % (splash_path, e))
    hits = ABOUT_RE.findall(src)
    if not hits:
        fail("main.splash 里没有「版本 X.Y.Z ·」形状的关于页版本串")
    distinct = sorted(set(hits))
    if len(distinct) > 1:
        fail("关于页出现多个不同版本串 %s —— 必须唯一" % distinct)
    if distinct[0] != mver:
        fail("版本漂移：manifest=%s，关于页=%s —— 以 manifest 为唯一源改齐"
             % (mver, distinct[0]))

    # ── 测试版声明三处同步 ──────────────────────────────────────────
    listing_path = os.path.join(os.path.dirname(manifest_path), "listing.json")
    listing = {}
    if os.path.exists(listing_path):
        try:
            listing = json.load(open(listing_path, encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            fail("listing.json 解析失败：%s" % e)
    subtitle = str(listing.get("subtitle") or "")
    desc = str(listing.get("description") or "")
    notes = str(listing.get("release_notes") or "")

    has_banner = bool(BETA_BANNER_RE.search(src))
    has_advice = bool(BETA_ADVICE_RE.search(src))

    # ⚠️⚠️ 必须**逐处**判，不能只看整份 listing 里有没有「测试版」三个字 ——
    #   2026-12-21 首版就是这么写的，结果「只删掉 release_notes 的横幅」
    #   竟然 PASS（因为 description 里还有「测试版」字样）⇒ 门禁形同虚设。
    #   现在每个落点各查各的，漏任何一处都红。
    has_subtitle_beta = "【测试版】" in subtitle
    has_desc_beta = BETA_BANNER_MD_RE.search(desc) is not None
    has_notes_beta = BETA_BANNER_MD_RE.search(notes) is not None
    has_listing_advice = BETA_ADVICE_RE.search(notes) is not None

    if has_banner and not has_advice:
        fail("关于页有「测试版」横幅，但没有劝退句「建议继续使用更新前的稳定版本」"
             " —— 只标测试版不说别用旧版，等于没提示")
    if has_advice and not has_banner:
        fail("关于页有劝退句，却没有「测试版 vX.Y.Z」横幅标题 —— 声明不完整")
    if has_banner != has_subtitle_beta:
        fail("测试版标记未同步：关于页横幅=%s，商店列表页 subtitle=%s"
             "（subtitle 应以「【测试版】」开头）" % (has_banner, has_subtitle_beta))
    if has_banner != has_desc_beta:
        fail("测试版标记未同步：关于页横幅=%s，商店详情页 description=%s"
             % (has_banner, has_desc_beta))
    if has_banner != has_notes_beta:
        fail("测试版标记未同步：关于页横幅=%s，商店文案 release_notes=%s"
             % (has_banner, has_notes_beta))
    if has_banner and not has_listing_advice:
        fail("商店文案 release_notes 缺劝退句「建议继续使用更新前的稳定版本」"
             " —— 用户从商店看不到该提示")
    if has_banner:
        print("version_gate PASS（测试版声明 4 处已同步：关于页横幅 / subtitle / "
              "description / release_notes）: manifest = 关于页 = %s" % mver)
    else:
        print("version_gate PASS: manifest = 关于页 = %s" % mver)
    sys.exit(0)


if __name__ == "__main__":
    main()
