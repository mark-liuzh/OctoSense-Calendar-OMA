#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bundle 完整性摘要门禁（digest_gate）。

背景
----
App Hub 用 BLAKE3 计算 bundle 的完整性摘要，并写进 `manifest.json` 的
`integrity.bundle_blake3`。审核时 `hub check` 会**重算一遍并与 manifest 比对**，
不一致就产出 `Finding::refuse("digest", …)` = **Refusal 级** ⇒ 结论从 PASSED
变成 REFUSED，提交直接被拒。

权威实现（口径必须逐字对齐，否则门禁自己就是错的）：
    OctoSense-App-Hub → crates/app-contract/src/bundle.rs::digest_dir
    （`crates/app-policy/src/bundle.rs` 只是 re-export）
算法：
    1. 递归收集 bundle 内所有文件，**排除 manifest.json 自身**
       （`if relative == Path::new(MANIFEST_FILE) { continue; }`）
    2. 按 **PathBuf 分量序**排序（不是字符串序！Rust 的 `PathBuf: Ord`
       逐分量比较，`.` 排 `/` 前 ⇒ `kit.json` 与 `kit/kit.json` 的顺序敏感）
    3. 每个文件依次喂入 hasher：
           portable_path(name) + b'\x00' + len(u64 little-endian) + bytes
       长度字段不能省 —— 少了它，一个文件结尾与下一个路径开头相同的
       字节序列可以在不改变摘要的前提下被重排。

为什么这道门禁必要
------------------
2026-12-28 实测踩坑：一次安全修复改了 `bundle/main.splash` 190 行，
`manifest.json` 里的 `bundle_blake3` 仍是旧值 `216ae2b4…`，而实际字节
已经是 `61f16a71…` ⇒ **digest 失配**。仓库里的 `review/GATE.txt` 仍写着
PASSED，是过期且会误导审核的记录。

这类缺陷的特征是：**代码全绿、门禁全绿、应用能跑**，唯独审核时才炸。
所以必须有一道静态门禁当场拦住。

用法（与其余静态门禁一致）：
    python3 tools/digest_gate.py [bundle]
退出码：0 = 一致；1 = 失配或无法判定。
"""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blake3_pure  # noqa: E402
from blake3_pure import blake3_hex, has_native, native_hex  # noqa: E402

MANIFEST_FILE = "manifest.json"


def fail(msg):
    print("FAIL: " + msg)
    sys.exit(1)


def _path_cmp(a, b):
    """Rust `PathBuf` 的 Ord：逐分量比较。

    注意不能直接用字符串排序 —— Rust 比较的是路径**分量**，
    `.` 排在 `/` 之前，所以 `kit.json` 会排在 `kit/kit.json` 之前，
    而纯字符串排序会给出相反顺序。两者算出的摘要不同。
    """
    ca, cb = a.split(os.sep), b.split(os.sep)
    for x, y in zip(ca, cb):
        if x != y:
            return (x > y) - (x < y)
    return (len(ca) > len(cb)) - (len(ca) < len(cb))


def collect_files(root):
    """递归收集 bundle 内的文件（排除 manifest.json 自身）。

    返回相对路径列表（用 os.sep 分隔）。
    """
    files = []

    def walk(dirpath):
        for entry in os.listdir(dirpath):
            path = os.path.join(dirpath, entry)
            if os.path.islink(path):
                raise ValueError("bundle 内不允许符号链接：%s" % path)
            if os.path.isdir(path):
                walk(path)
                continue
            rel = os.path.relpath(path, root)
            if rel == MANIFEST_FILE:
                continue  # manifest 自身不参与摘要
            files.append(rel)

    walk(root)
    return files


def digest_dir(root):
    """复现上游 `digest_dir` 的摘要。"""
    import functools

    files = collect_files(root)
    files.sort(key=functools.cmp_to_key(_path_cmp))

    hasher = _AccumHasher()
    for rel in files:
        name = rel.replace(os.sep, "/")
        data = open(os.path.join(root, rel), "rb").read()
        hasher.update(name.encode("utf-8"))
        hasher.update(b"\x00")
        hasher.update(struct.pack("<Q", len(data)))
        hasher.update(data)
    return hasher.hexdigest()


def blake3_pure_hasher():
    """返回一个有 update()/hexdigest() 的 hasher。

    官方 `blake3` 包有增量接口；纯 Python 实现也有（`_Hasher`）。
    这里统一用**一次性**接口更简单：把喂进去的字节累积起来，
    最后一次性算 —— 但那样内存会翻倍（bundle 可达 8 MiB，可接受）。
    为避免两套逻辑，累积成 list 最后 join。
    """
    return _AccumHasher()


class _AccumHasher:
    """累积输入、最后一次性算摘要。"""

    def __init__(self):
        self._parts = []

    def update(self, data):
        self._parts.append(data)

    def hexdigest(self):
        if has_native():
            # 有官方包就用官方包算（权威），同时验证纯 Python 实现没跑偏
            joined = b"".join(self._parts)
            official = native_hex(joined)
            mine = blake3_hex(joined)
            if official != mine:
                fail("纯 Python BLAKE3 实现与官方 blake3 包不一致 —— "
                     "digest 门禁会给出错误结论。\n"
                     "  official=%s\n  pure    =%s" % (official, mine))
            return official
        return blake3_hex(b"".join(self._parts))


def main():
    args = sys.argv[1:]
    stamp = False
    if args and args[0] == "--stamp":
        stamp = True
        args = args[1:]
    root = args[0] if args else "bundle"
    if not os.path.isdir(root):
        fail("找不到 bundle 目录：%s" % root)
    manifest_path = os.path.join(root, MANIFEST_FILE)
    if not os.path.exists(manifest_path):
        fail("找不到 %s（应与 bundle 同级）" % manifest_path)

    # ── 先自检实现本身 ────────────────────────────────────────────────
    # ⚠️ 这一步不能省：digest 门禁的价值全靠「它算的值与官方一致」支撑。
    #   若纯 Python BLAKE3 或排序实现被改坏而没人发现，这道门禁会**绿着
    #   说假话** —— 那比没有门禁更危险（2026-12-28 首版就踩过：
    #   chunk 合并规则写错，在 chunk 整数倍长度上全错，却因随机样本恰好
    #   避开边界而「看起来没问题」）。
    if blake3_pure.selftest() != 0:
        fail("BLAKE3 实现自检未通过 —— digest 门禁不可信，先修实现")

    try:
        actual = digest_dir(root)
    except ValueError as e:
        fail(str(e))
    except OSError as e:
        fail("计算摘要失败：%s" % e)

    if stamp:
        # 重算并写回 manifest.json 的 integrity.bundle_blake3。
        # ⚠️ 只改这一个字段，保留其余字节与缩进风格 —— manifest 是发布件，
        #    手工重排 JSON 会让 review 记录里的 diff 变得没法看。
        raw = open(manifest_path, encoding="utf-8").read()
        try:
            manifest = json.loads(raw)
        except Exception as e:  # noqa: BLE001
            fail("%s 解析失败：%s" % (manifest_path, e))
        old = str((manifest.get("integrity") or {}).get("bundle_blake3") or "")
        if old == actual:
            print("digest_gate: 摘要已是最新 = %s（无需改动）" % actual)
            sys.exit(0)
        # 用正则替换原字段，保留原文件的缩进与键序
        import re
        new_raw, n = re.subn(
            r'("bundle_blake3"\s*:\s*")[0-9a-fA-F]{64}(")',
            lambda m: m.group(1) + actual + m.group(2),
            raw, count=1)
        if n != 1:
            fail("在 %s 里没找到 integrity.bundle_blake3 字段，"
                 "无法安全写回（拒绝盲目重写整个文件）" % manifest_path)
        # 校验新内容仍是合法 JSON，且只动了那一个值
        try:
            check = json.loads(new_raw)
        except Exception as e:  # noqa: BLE001
            fail("写回后的 JSON 解析失败：%s" % e)
        if check.get("integrity", {}).get("bundle_blake3") != actual:
            fail("写回校验失败：解析结果与期望摘要不一致")
        open(manifest_path, "w", encoding="utf-8").write(new_raw)
        print("digest_gate: 已重算并写回 %s" % manifest_path)
        print("  %s -> %s" % (old or "(空)", actual))
        sys.exit(0)

    try:
        manifest = json.load(open(manifest_path, encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        fail("%s 解析失败：%s" % (manifest_path, e))

    claimed = str((manifest.get("integrity") or {}).get("bundle_blake3") or "")
    if not claimed:
        fail("manifest.json 里没有 integrity.bundle_blake3 —— "
             "发布件必须声明完整性摘要")

    if actual.lower() != claimed.lower():
        fail("digest 失配 —— App Hub 的 hub check 会因此判 REFUSED，提交被拒。\n"
             "  实际字节摘要 = %s\n"
             "  manifest 声称 = %s\n"
             "  ⇒ 改了 bundle/ 里的任何文件后，必须重新计算并写回 "
             "manifest.json 的 integrity.bundle_blake3。\n"
             "  重算命令：python3 tools/digest_gate.py --stamp %s" % (actual, claimed, root))

    print("digest_gate PASS: bundle 摘要与 manifest 一致 = %s" % actual)
    if not has_native():
        print("  （环境无官方 blake3 包，使用内置纯 Python 实现）")
    sys.exit(0)


if __name__ == "__main__":
    main()
