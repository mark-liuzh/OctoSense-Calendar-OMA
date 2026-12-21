#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""门禁：rc.6 宿主**没有**的服务，一律不许裸调。

背景（2026-12-18 实测钉死）
  上游 OctoSense main（rc.6 之后）给脚本应用加了三样宿主服务：
    clipboard.write   复制文本        crates/shell/src/app_clipboard.rs
    settings.open     跳到 AI Providers crates/shell/src/app_settings_link.rs
    window.fullscreen 窗口全屏        crates/shell/src/app_fullscreen.rs
  但**已发布的 rc.6 宿主三个都没有** —— 调用会立刻回
    no service answers "<family>" on this device
  （appstore/src/services.rs:381，不挂起、不超时）。

为什么这道门禁必须存在
  宿主**不会**因为「服务不存在」而让应用崩溃 —— 它回一个错误字符串。
  于是裸调的后果极其隐蔽：
    · 回调走进 `!r.is_ok` 分支，若代码没认真处理，用户**看不到任何提示**，
      以为复制成功了；
    · 而如果错误分支里又调了别的 UI 逻辑，还可能**顺带改坏别的东西**。
  本应用对「模型不可用」「邮件不可用」都有明确的降级文案（见 model_err_text），
  但那都是**已发布的**服务。新服务必须同样被显式处理。

  更关键的一条：**不能靠 `runtime.describe` 探测**（已实测，见下），
  所以「先探测再用」这件事本身需要门禁盯着 ——
  万一有人写了个裸调，这条门禁会当场抓住。

  ⚠️ 关于 runtime.describe 探测不到这件事（2026-12-18 实测）：
    main 的 app_clipboard / app_settings_link / app_fullscreen 三个服务
    **都没有覆写 `HostService::api_methods()`**（默认返回空 vec），
    而 `host_api::describe_name()` 只查 METHODS 表与 runtime_features
    ⇒ 即便真机跑 main，describe 也只回 supported=false / implemented=false。
    实测（card-host 探针）：
      runtime.describe {method:"clipboard.write"}
        → supported=false implemented=false authorization="unavailable"
    ⇒ **唯一可靠的探测方式是「直接调一次、读错误原文」**：
      宿主在家族未注册时立刻回 `no service answers`，不挂起、不超时。

本门禁守三条：
  ① 这些服务的每一次 `host.request(...)` 调用，都必须落在**带错误处理**的
     函数里（即该函数体内出现 `r.is_ok` / `r.error` 的分支）。
  ② 探测调用**必须**用「参数不合规」的方式做，绝不能用「会真生效」的方式 ——
     尤其是 clipboard.write：传空串或真文本，在移动端（无 press 规则）
     会**真的覆盖用户的剪贴板**。
  ③ manifest 里**不许**声明 `host_api` 字段：rc.6 宿主会拒
     （实测报 `host_api requires host-api-v1`），加上 requires:["host-api-v1"]
     后又会报 `needs a host implementing app_policy.device_consent@1`。

纯 Python、秒级、不起宿主。
"""
import io
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# rc.6 宿主没有、main 才有的服务家族。
NEW_SERVICES = ("clipboard.write", "settings.open", "window.fullscreen")

# 探测时**允许**出现的调用形态：参数必须不合规，才能被宿主的参数校验拒掉，
# 从而「证明服务存在」而又不真的生效。
PROBE_ALLOWED = {
    # clipboard：多传一个键 → invalid_arguments，且不会触碰用户剪贴板
    "clipboard.write": re.compile(r'host\.request\(\s*"clipboard\.write"\s*,\s*\{[^}]*,\s*\w+\s*:'),
    # settings：pane 传一个不存在的值 → invalid_arguments，admit() 会先拒，
    # 根本走不到「打开设置」那一步
    "settings.open": re.compile(r'host\.request\(\s*"settings\.open"\s*,\s*\{\s*pane\s*:\s*"[^"]*probe[^"]*"\s*\}'),
}

# 探测调用所在函数里**不许**出现的形态：
#   · clipboard.write 传单键 {text: ...} —— 在探测函数里这就是「会真生效」
#   · settings.open 传 "ai-providers" —— 在探测函数里这会真的打开设置面板
PROBE_FORBIDDEN = {
    "clipboard.write": re.compile(r'host\.request\(\s*"clipboard\.write"\s*,\s*\{\s*text\s*:\s*[^,}]+\s*\}'),
    "settings.open": re.compile(r'host\.request\(\s*"settings\.open"\s*,\s*\{\s*pane\s*:\s*"ai-providers"\s*\}'),
}

# 这些函数是**探测函数**，它们里的调用必须是非生效形态。
PROBE_FNS = ("probe_clipboard_cap", "probe_settings_cap")


def strip_comments(src):
    """去掉 // 行注释与 /* */ 块注释，避免注释里的字样被当成真代码。"""
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    out = []
    for line in src.split("\n"):
        # 只去掉不在字符串里的 // —— 本项目代码里 "https://" 这类很常见。
        in_str = False
        esc = False
        cut = len(line)
        i = 0
        while i < len(line):
            ch = line[i]
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = not in_str
            elif ch == "/" and not in_str and i + 1 < len(line) and line[i + 1] == "/":
                cut = i
                break
            i += 1
        out.append(line[:cut])
    return "\n".join(out)


def fn_bodies(src):
    """取所有 `fn <name>(...) { ... }` 的函数体（按大括号配平，不靠正则猜）。

    返回 {name: (body_text, body_start_offset)} —— offset 用来判断
    「某次 host.request 调用落在哪个函数里」。
    """
    bodies = {}
    for m in re.finditer(r"^fn\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", src, re.M):
        name = m.group(1)
        # 找到函数体起始的 {
        i = src.find("{", m.end())
        if i < 0:
            continue
        depth = 0
        in_str = False
        esc = False
        j = i
        while j < len(src):
            ch = src[j]
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = not in_str
            elif not in_str:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        break
            j += 1
        bodies[name] = (src[i:j + 1], i)
    return bodies


def owner_of(bodies, pos):
    """返回包含偏移 pos 的那个函数名（取**范围最大**的那个 = 最外层函数）。"""
    best = None
    best_len = -1
    for name, (body, start) in bodies.items():
        if start <= pos <= start + len(body):
            if len(body) > best_len:
                best = name
                best_len = len(body)
    return best


def fail(msg):
    print("FAIL: " + msg)
    sys.exit(1)


def main():
    if len(sys.argv) < 2:
        fail("用法: host_compat_gate.py <main.splash>")
    splash_path = sys.argv[1]
    if not os.path.exists(splash_path):
        fail("找不到 " + splash_path)
    with io.open(splash_path, encoding="utf-8") as f:
        raw = f.read()

    src = strip_comments(raw)
    bodies = fn_bodies(src)

    problems = []

    # ── ① 每次调用都必须落在有错误处理的函数里 ──────────────────────
    for svc in NEW_SERVICES:
        pat = re.compile(r'host\.request\(\s*"%s"' % re.escape(svc))
        hits = [m.start() for m in pat.finditer(src)]
        if not hits:
            continue
        for pos in hits:
            # 找到包含这一调用的函数
            owner = owner_of(bodies, pos)
            if owner is None:
                # 不在任何函数里（顶层语句）—— 不允许
                problems.append(
                    "%s 在函数外被调用（顶层语句）——必须放进带错误处理的函数" % svc)
                continue
            body = bodies[owner][0]
            if not re.search(r"\br\.is_ok\b|\br\.error\b|is_ok", body):
                problems.append(
                    "函数 %s 里的 %s 调用没有错误处理分支（缺 r.is_ok / r.error）—— "
                    "rc.6 上它会静默失败，用户看不到任何提示" % (owner, svc))

    # ── ② 探测调用必须是非生效形态 ──────────────────────────────────
    for fn in PROBE_FNS:
        entry = bodies.get(fn)
        if entry is None:
            problems.append("缺少探测函数 %s —— 新服务必须先探测再用" % fn)
            continue
        body = entry[0]
        for svc, forbidden in PROBE_FORBIDDEN.items():
            if svc in body and forbidden.search(body):
                problems.append(
                    "探测函数 %s 里对 %s 的调用会**真的生效**（参数合规）——"
                    "探测必须用不合规参数，否则会真的改用户剪贴板 / 真的打开设置面板"
                    % (fn, svc))
        for svc, allowed in PROBE_ALLOWED.items():
            if svc in body and not allowed.search(body):
                problems.append(
                    "探测函数 %s 里对 %s 的调用形态不对 —— "
                    "必须用不合规参数探测（clipboard 多传一个键 / settings 传不存在的 pane）"
                    % (fn, svc))

    # ── ③ manifest 不许声明 host_api ───────────────────────────────
    manifest_path = os.path.join(os.path.dirname(os.path.abspath(splash_path)),
                                 "manifest.json")
    if os.path.exists(manifest_path):
        import json
        try:
            manifest = json.load(open(manifest_path, encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            fail("manifest.json 解析失败：%s" % e)
        if "host_api" in manifest:
            problems.append(
                "manifest.json 声明了 host_api —— rc.6 宿主会拒（实测报 "
                "`host_api requires host-api-v1`；加 requires:[\"host-api-v1\"] 后又报 "
                "`needs a host implementing app_policy.device_consent@1`）")

    if problems:
        seen = set()
        for p in problems:
            if p not in seen:
                seen.add(p)
                print("FAIL: " + p)
        sys.exit(1)

    print("OK: 宿主兼容性门禁通过（rc.6 缺失服务 %s：探测形态正确、调用均有错误处理、"
          "manifest 未声明 host_api）" % " / ".join(NEW_SERVICES))


if __name__ == "__main__":
    main()
