# Support / 支持

Report reproducible problems at
[mark-liuzh/OctoSense-Calendar-OMA issues](https://github.com/mark-liuzh/OctoSense-Calendar-OMA/issues).
Include the app version, OctoSense/runtime revision, macOS version, steps,
expected/actual behavior, and a fictional reproduction. Say whether you used a
synthetic fixture or a real provider. A redacted screenshot is useful.

Issues are public. Never post OAuth codes, tokens, private keys, account profiles,
private repository contents or unredacted logs. There is no private support or
response-time commitment. For suspected security problems, see [SECURITY.md](SECURITY.md)
— do not post exploit details in a public issue.

请在上述仓库 issue 报告问题，注明应用版本、宿主版本、macOS 版本、操作步骤和预期/
实际结果，使用虚构内容复现，并说明是模拟提供商还是真实账户。可以附脱敏截图。
Issue 公开可见，请勿发布授权代码、令牌、私钥、配置、私有仓库内容或未脱敏日志。
当前不承诺私密支持渠道或响应时间；疑似安全问题请按 [SECURITY.md](SECURITY.md) 的
方式上报，不要在公开 issue 里贴漏洞细节。

---

## v0.6.x 是测试版 / v0.6.x is a test build

v0.6.x 是**提前适配版**：它适配的是上游宿主**尚未发布**的新服务
（`clipboard.write` / `settings.open`）。在当前已发布的宿主
（desktop v0.1.0-rc.6）上，这两个新能力探测不到，会静默回落。

**当前发布基准是 v0.6.2**（tag `v0.6.2`，2026-12-28）。它相对 v0.5.9
**有实质行为变化**，不只是安全修复：

- 改期回滚语义
- 新建事件的 UID 格式
- 快照落盘时机
- AI 排程发给模型的内容

⇒ **v0.5.9 的问题排查结论不能直接套到 v0.6.2 上**，请按 v0.6.2 的实际行为复现。
v0.6.2 同时修复了 9 项安全问题（AI Scan 检出），详见
[`docs/RELEASE-NOTES-v0.6.2.md`](docs/RELEASE-NOTES-v0.6.2.md)。

**建议继续使用 v0.5.9**；v0.6.2 仅供尝鲜与反馈，随时可能调整。
报告问题时请注明用的是哪个版本。

v0.6.x is an **early-adaptation build**: it targets host services the upstream host
has not shipped yet, so on the currently released host (desktop v0.1.0-rc.6)
those two capabilities are not detected and silently fall back.

The current release baseline is **v0.6.2** (tag `v0.6.2`, 2026-12-28). It has
**substantive behaviour changes** relative to v0.5.9 — not just security fixes:
rollback semantics, the UID format of newly created events, when snapshots are
written, and what AI scheduling sends to the model. The v0.5.9 troubleshooting
verdicts therefore **do not carry over** to v0.6.2 — please reproduce against
v0.6.2's actual behaviour. v0.6.2 also fixes 9 security issues reported by AI Scan;
see [`docs/RELEASE-NOTES-v0.6.2.md`](docs/RELEASE-NOTES-v0.6.2.md).

**Stay on v0.5.9** unless you want to try it; v0.6.2 may change at any time.
Please state which version you are reporting on.
