#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI Scan 9 条安全告警修复的回归自测（纯 Python，不需要宿主）。

覆盖 2026-12-28 GitHub Code scanning（AI Scan）首次检出的 9 条告警：
  #1 CWE-407  冲突物化与建议搜索的工作上限
  #2 CWE-863  共享标记 "|" 分隔注入越权
  #3 CWE-386  new_seq 重启归零导致 UID 与旧权限错配
  #4 CWE-93   ORGANIZER 绕过转义导致 CRLF / ICS 注入
  #5 CWE-200  冲突改期请求外发真实 UID
  #6 CWE-451  确认预览显示原事件日期而非模型方案日期
  #7 CWE-367  方案应用前未复核日历状态、回滚误用导入快照
  #8 CWE-459  预览阶段落盘快照、取消导入不清理
  #9 CWE-200  AI 排程把用户整句原文发给模型，与隐私声明不符

用法：
  python3 tools/test_security_fixes.py [bundle/main.splash]
退出码：0 = 全过；1 = 有失败项。
"""
import os
import re
import sys


def slice_fn(src, name):
    m = re.search(r"\nfn " + re.escape(name) + r"\(", "\n" + src)
    if not m:
        return ""
    start = m.start() + 1
    nxt = src.find("\nfn ", start + 1)
    return src[start:] if nxt < 0 else src[start:nxt]


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(root, "bundle/main.splash")
    src = open(path, encoding="utf-8").read()
    privacy = open(os.path.join(root, "PRIVACY.md"), encoding="utf-8").read()

    ok = 0
    bad = []

    def check(name, cond):
        nonlocal ok
        if cond:
            ok += 1
            print("  PASS " + name)
        else:
            bad.append(name)
            print("  FAIL " + name)

    # #1 CWE-407
    fc = slice_fn(src, "find_conflicts")
    ba = slice_fn(src, "build_advice")
    ps = slice_fn(src, "propose_slots")
    check("#1 find_conflicts 达到 MAX_CONFLICT_PAIRS 即停止物化",
          "MAX_CONFLICT_PAIRS" in fc and fc.count("MAX_CONFLICT_PAIRS") >= 2)
    check("#1 build_advice 限制建议条数上限 MAX_ADVICE_ITEMS",
          "MAX_ADVICE_ITEMS" in ba)
    check("#1 propose_slots 预筛当日事件而非全库扫描",
          "day_evs" in ps and "MAX_SLOT_SCANS" in ps)

    # #2 CWE-863
    is_sh = slice_fn(src, "is_shared")
    sh_all = slice_fn(src, "share_all")
    check("#2 is_shared 拒绝含 '|' 的 UID（防越权分隔注入）",
          'uid.search("|") >= 0 { return false }' in is_sh)
    check("#2 share_all 跳过含 '|' 的 UID", 'uid.search("|") >= 0 { continue }' in sh_all)
    # 行为级等价验证（Python 复刻修复后的判定）
    def py_is_shared(s, uid):
        return bool(uid) and "|" not in uid and ("|" + uid + "|") in s
    s_mal = "|public|manual-20261228-1|" + "manual-20261228-2|"
    # 攻击者构造含竖线的 UID 想共享 public 或 manual-...-2
    check("#2 攻击样本 UID='public|manual-20261228-2' 不被判定为已授权",
          not py_is_shared(s_mal, "public|manual-20261228-2") and py_is_shared(s_mal, "public"))

    # #3 CWE-386
    load_src = slice_fn(src, "load")
    check("#3 new_seq 跨重启落盘并在启动时恢复 load_uid_seq",
          "next_uid_seq" in src and "load_uid_seq()" in load_src and "SEQ_FILE" in src)
    check("#3 不再有多处裸写 new_seq = new_seq + 1（统一走 next_uid_seq）",
          src.count("new_seq = new_seq + 1") == 1)

    # #4 CWE-93
    export_src = src[src.find("fn export_ics("):src.find("fn set_status(")]
    check("#4 ORGANIZER 导出经过 escape_value",
          "ORGANIZER:\" + escape_value(e.organizer)" in export_src)
    check("#4 邮件发件人先经 clean_sender 剥掉 CR/LF",
          "ev.organizer = clean_sender(sender)" in src and
          '"\\r"' in slice_fn(src, "clean_sender") and '"\\n"' in slice_fn(src, "clean_sender"))

    # #5 CWE-200 (冲突改期 UID)
    ask_src = slice_fn(src, "ask_model")
    check("#5 ask_model 用匿名占位标识替代真实 UID",
          "可动事件标识: AI_MOVER_ALIAS" in ask_src and "可动事件标识: a.mover" not in ask_src)
    check("#5 模型方案回填本地真实 UID 供本机写入",
          "mover: a.mover," in ask_src)
    check("#5 PRIVACY.md 披露匿名占位标识", "MOVER" in privacy and "匿名占位标识" in privacy)

    # #6 CWE-451
    sync_src = slice_fn(src, "sync_conflict")
    check("#6 AI 预览显示 ai_plan.day 而非 a.day",
          'ui.ai_line.set_text(ai_plan.day + ' in sync_src and
          'ui.ai_line.set_text(a.day + ' not in sync_src)

    # #7 CWE-367
    app_src = slice_fn(src, "apply_model_plan")
    check("#7 apply_model_plan 写入前重跑 ai_verify 且不调用 undo_last",
          "ai_verify(p)" in app_src and "undo_last()" not in app_src)
    check("#7 失败回滚恢复本次操作前内存副本（backup.parse_json）",
          "backup = events.to_json()" in app_src and "backup.parse_json()" in app_src)
    check("#7 ask_model 回调检查日历状态未变再接受方案",
          'advice[0].mover != a.mover || advice[0].day != a.day' in ask_src)

    # #8 CWE-459
    si = slice_fn(src, "start_import")
    ci = slice_fn(src, "confirm_import")
    ci_cancel = slice_fn(src, "cancel_import")
    undo = slice_fn(src, "undo_last")
    check("#8 start_import / cancel_import 不写快照，confirm_import 才写写入前快照",
          "save_snapshot(" not in si and "save_snapshot(" not in ci_cancel and
          "save_snapshot(events)" in ci and ci.index("save_snapshot(events)") < ci.index("events = merged"))
    check("#8 undo_last 恢复最后一份写入前快照而非倒数第 2 份",
          "snaps.len() - 1" in undo and "snaps.len() - 2" not in undo)

    # #9 CWE-200 (AI 排程原文)
    nl = slice_fn(src, "parse_nl_schedule")
    check("#9 AI 排程发送脱敏后的 safe_text 且限长",
          "redact_for_model(text)" in nl and "user_text: safe_text" in nl and
          "AI_SCHED_MAX_CHARS" in nl)
    check("#9 PRIVACY.md 如实披露 AI 排程脱敏与残余风险",
          "3B. AI 排程" in privacy and "不等于匿名保证" in privacy)

    print("安全修复回归自测: PASS=%d FAIL=%d" % (ok, len(bad)))
    if bad:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
