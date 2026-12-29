# OctoSense Calendar

> **Click any day on the month view to write an event (set birthdays to recur yearly); paste ICS text, see conflicts clearly, reschedule, and export without losing data.**

[简体中文](README.md) · **English**

> **Note**: If this English version conflicts with the Chinese version, the latest [Chinese README](README.md) takes precedence.

> ⚠️ **The current latest version, v0.6.2, is a test build** (it carries 9 security fixes).
>
> Everything in v0.6.x is "adapt host services that upstream has **not shipped yet**".
> On the currently released host (desktop v0.1.0-rc.6) it behaves like v0.5.9
> **apart from the security fixes** — v0.6.2 adds 9 security fixes, and a few of them
> **change behaviour** (rollback semantics, the UID format of newly created events, when
> snapshots are written, what AI scheduling sends to the model). See
> [`docs/RELEASE-NOTES-v0.6.2.md`](docs/RELEASE-NOTES-v0.6.2.md).
>
> **Stay on v0.5.9** unless you want to try it; v0.6.x may change at any time.
>
> The notice appears in four places, and `tools/version_gate.py` fails the build if
> they drift apart: the About page banner in the app · the store subtitle · the
> store description · the store release notes.

A script application running inside the OctoSense sandbox host (Splash language, a single `bundle/main.splash` file). No accounts and no cloud sync. The app requests `storage` (on-device storage), `net` (**one read-only GET to Open-Meteo for weather, with no user data sent**), `model` (**two model calls, each only after you press a button**: conflict rescheduling suggestions and AI scheduling parsing), and `mail` (reads meeting-invitation previews only in the full OctoSense shell, and never writes to the event store automatically). **User data** — events, to-dos, moods, goals, and time capsules — never leaves the device.

| Main view | Write an event from a cell | ICS import | Conflict details and suggestions |
| --- | --- | --- | --- |
| ![Main view](bundle/screenshots/01-list.png) | ![Write an event from a cell](bundle/screenshots/08-new-event.png) | ![ICS import](bundle/screenshots/02-import.png) | ![Conflict details](bundle/screenshots/04-conflict-detail.png) |

---

## Contents

- [Why this exists](#why-this-exists)
- [Quick start](#quick-start)
- [The 30-second tour](#the-30-second-tour)
- [Six more sections (added 2026-10-01)](#six-more-sections-added-2026-10-01)
- [End-to-end tests (reproducible)](#end-to-end-tests-reproducible)
- [ICS support](#ics-support)
- [Known limitations](#known-limitations)
- [Conflict resolution rules](#conflict-resolution-rules)
- [Data sources and limits](#data-sources-and-limits)
- [Permissions and privacy](#permissions-and-privacy)
- [Demo videos](#demo-videos)
- [Demo script (2-3 minutes)](#demo-script-2-3-minutes)
- [Repository layout](#repository-layout)
- [Troubleshooting](#troubleshooting)
- [License and third-party assets](#license-and-third-party-assets)

---

## Why this exists

Calendar import and export fail at two points:

1. **You cannot verify an import.** Other people's meeting invitations, schedules, and class timetables usually reach you as ICS text (a `BEGIN:VCALENDAR…` block copied from a web page or chat). You paste it into a calendar and that is the end of it. Nothing tells you whether it collides with your own plans.
2. **Export silently loses information.** Many tools drop `TZID=Asia/Shanghai` on export and downgrade all-day `VALUE=DATE` events to timed events. The file looks fine, but the times shift when you read it back — with no error message.

This app does one thing and covers both ends: **import → check conflicts → suggest actionable reschedules → export without loss**. The acceptance criterion is strict: import the exported text again, and the app must report "0 added / 0 rescheduled / N skipped."

## Quick start

### 0. Prerequisites

| Requirement | Notes |
| --- | --- |
| `card-host` (the OctoSense sandbox host) | Build it from **OctoSense-App-Hub** |
| Python 3.9+ | Only the test scripts need it; **no third-party dependencies**. The app itself needs none. |
| `curl` | The test scripts use it to fetch screenshots and snapshots from the host's remote-control bridge. |

Build the host once:

```bash
git clone https://github.com/OctoSense-org/OctoSense-App-Hub
cd OctoSense-App-Hub
cargo build --release -p octosense-card-host -p octosense-app-hub
```

The resulting `card-host` is usually in `<workspace>/OctoSense-App-Hub/target/release/`
or `<workspace>/.cargo-target/octosense/release/`. The test scripts search these locations automatically.
If the binary lives elsewhere, point to it with `OCTO_CARD_HOST=<path>`.

### 1. Run it

> ⚠️ **Run "2. Run the admission check" below first.** That check verifies the **original bytes** in the clone.
> The steps here modify `bundle/manifest.json` in your workspace (they strip the signature field).
> Afterwards, restore it with `git checkout -- bundle/manifest.json`.

The `bundle/` in this repository is a **signed release** (signed with the OMA key). `card-host` installs no publisher
verification keys, so it rejects a signed manifest outright (`refused: no signature verifier is installed`).
The `--allow-unsigned` flag applies only to manifests with **no** signature; the official harness's `octo run`
also invokes card-host with `--allow-unsigned` internally (both routes were verified in testing).
To view the UI locally, strip the signature field first:

```bash
cd <this repository>
python3 -c "import json;p='bundle/manifest.json';m=json.load(open(p));del m['integrity']['signature'];json.dump(m,open(p,'w'),indent=2,ensure_ascii=False)"
```

**Option A: use the official `tools/octo` (recommended)**

```bash
cd <workspace>/OctoScript-App-Design-Flow
python3 tools/octo doctor                    # Confirm it finds card-host and the hub
python3 tools/octo run <this repository>/bundle --port 8141
python3 tools/octo shot 8141 out.png         # Take a screenshot from a second terminal
```

If `octo doctor` reports `[fail] card-host not found`, point to the binary and run again:

```bash
export OCTO_CARD_HOST=<workspace>/.cargo-target/octosense/release/card-host
export OCTO_HUB=<workspace>/.cargo-target/octosense/release/hub
```

**Option B: start the host directly (this is the route verified on Windows)**

```bash
cd <this repository>
card-host --bundle bundle --app-data /tmp/octo-data --allow-unsigned --stamp
```

The app appears directly.

### 2. Run the admission check

```bash
python3 <workspace>/OctoScript-App-Design-Flow/tools/octo check <this repository>/bundle
```

Release baseline **`v0.6.2`** (tag `v0.6.2`; 2026-12-28).
GitHub Release: https://github.com/mark-liuzh/OctoSense-Calendar-OMA/releases/tag/v0.6.2
This bundle is byte-for-byte identical in **this repository's `bundle/`, that GitHub commit, and the unpacked
Release `v0.6.2` download**. The manifest declares digest `c707bf7b…` (unsigned — see below).

Reproduced locally (ody-cai's Mac):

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

> ⚠️ **The local hub requires `--publisher-key`**: without it, the hub reports
> `publisher key "OMA" is not registered with this hub`. The key is missing on this machine; the bundle is fine.
>
> ⚠️ **It also requires `--allow-unsigned`**: since v0.6.1 this bundle **no longer carries the old
> Ed25519 signature**. It now uses App Hub's official **GitHub-attested route (`publisher-github-v1`)** —
> GitHub Actions attests the exact manifest, so **no publisher key and no repository signing secret
> are needed**. The reason: App Hub's `publisher-prepare` rejects an already-signed manifest
> (source: `publisher_tools.rs` — "sealed release cannot be prepared or restamped; prepare an unsigned
> new version").
> ⇒ The bundle in this repository is therefore **unsigned**. `hub check` without `--allow-unsigned`
> reports `this hub requires a signed manifest`; with it, you get one warning
> (`unsigned: accountability rests on the hub alone`), **no findings, and a PASSED verdict**.
> Earlier versions (v0.5.21 and before) still carry the `key_id: OMA` signature; that update chain is
> unaffected.
>
> ⚠️ **The digest must be recomputed after any change to `bundle/`**: the manifest's `integrity.bundle_blake3`
> has to match the actual bytes, otherwise App Hub's `hub check` returns **REFUSED** (a digest mismatch is a
> **Refusal-level** finding) and the submission is rejected.
>
> That check is now a static gate — `tools/digest_gate.py`, byte-for-byte aligned with the upstream
> implementation (`OctoSense-App-Hub` → `crates/app-contract/src/bundle.rs::digest_dir`):
>
> ```bash
> python3 tools/digest_gate.py bundle            # verify: red on mismatch, exit code 1
> python3 tools/digest_gate.py --stamp bundle     # recompute and write back into the manifest
> ```
>
> ⚠️ **We hit exactly this on 2026-12-28**: a security fix changed `main.splash` by 190 lines while the
> manifest kept the old digest — and **the code, the gates and the app were all green**. It only blew up
> at review time. Hence the gate, rather than relying on someone remembering to restamp.
>
> To verify the release, use the `v0.6.2` commit / Release as the reference.

⚠️ **v0.6.2 is a test build**: stay on v0.5.9 unless you want to try it — see the note at the top of this
README and [`docs/RELEASE-NOTES-v0.6.2.md`](docs/RELEASE-NOTES-v0.6.2.md).

For historical context, see "Competition information" below and
[`docs/RELEASE-NOTES-v0.5.0.md`](docs/RELEASE-NOTES-v0.5.0.md). For the three re-releases of the
first-round version (v0.4.1), see the "⚠️ Admission check" section of
[`docs/RELEASE-NOTES-v0.4.1.md`](docs/RELEASE-NOTES-v0.4.1.md).

## The 30-second tour

1. **You can use it without ICS**: click any cell on the month view → the "New event · write on this day" panel opens below, with the date prefilled;
   enter a title (for example, "Mom's birthday"), press the **Repeat** button to cycle through `No repeat → Daily → Weekly → Monthly → Yearly`,
   switch to **Yearly**, and press **Save**. The cell keeps a terracotta background to show "you wrote on this day."
   After you save, an event dot appears on the month view, **and the event appears again at the same date next year** (the recurrence rule is really expanded).
   To change the date, click a different cell — the title and repeat setting you typed **are not cleared**. Turning the page collapses the selection as well.
2. Press **Import** at the top, paste any ICS text into the input, and press **Parse**.
3. A **Preview · N events not yet written** banner appears at the bottom of the panel; press **Write**.
4. The list groups events by date; if an event overlaps an existing one, **N time conflicts found** appears at the top.
5. Press **Details** to see **which two events** overlap, **how long** the overlap lasts, which one to keep, and which time slot to move the other to.
6. Press **Apply suggestion** and conflicts drop to zero; press **Undo** to reverse the last write.
7. Press **Import → Export** again. The input now holds the complete ICS; select all and copy it back to your original calendar.
   Manually created events and imported events go through the same merge logic, so they export losslessly as well.
8. Below the month view, press **Festival CN / Festival Intl / Festival All** to cycle festival sources; cell markers change accordingly:
   **A day off = a small green dot plus a green festival name** (write the name on **every day** of the holiday — for example, all seven National Day cells),
   **a festival on a working day = a dark-gray dot**, and **a make-up workday = a cell marked "班"**.
   The line below spells out "festivals this month" and "N days off · work on M/D." Separator lines divide the date cells.
9. The top bar has five sections — **Events / To-dos / Moods / Goals / Easter eggs** — see the next section.

---

## Six more sections (added 2026-10-01)

| To-do list | Goals and subtasks | Trivia easter eggs |
| --- | --- | --- |
| ![To-do list](bundle/screenshots/09-todo.png) | ![Goals and subtasks](bundle/screenshots/11-goal.png) | ![Trivia easter eggs](bundle/screenshots/12-egg.png) |

All six follow the same rule: **local first**. Each section writes its own JSON file.
Events, to-dos, moods, goals, and time capsules all live in the app's private directory, and none of them makes a network request.
`manifest.json` requests `storage` (on-device storage), `net` (**one read-only GET to Open-Meteo for weather, with no user data sent**), and `mail` (reads meeting-invitation previews only in the full OctoSense shell, and never writes to the event store automatically).

| Section | What it does | Where it lands |
| --- | --- | --- |
| **To-do list** | To-dos by day; tap the box on the left to check or uncheck; filter between **All** and **Unfinished only**; delete individual items | `todos.json` |
| **Mood journal** | Five mood levels (happy / calm / okay / tired / low) plus a one-line note; shows "N days recorded this month" below the month view | `moods.json` |
| **Goals and subtasks** | Three medium- and long-term goal cards (AP exams, travel plans…), each with up to three stage tasks; a plain-ASCII progress bar shows `1/2 steps` | `goals.json` |
| **Event heatmap** | No separate chart panel (it would consume the vertical budget). The "chart" lives in the calendar itself: **each month-view cell is shaded by that day's event count** (darker means more), the **week view shows seven summary rows**, and the **day view lists the day's events** | Reads the event store |
| **Trivia / easter eggs** | Solar terms (computed with the Meeus algorithm for **2025–2030**), this day in history, and astronomy and science facts | Tables compiled into the source |
| **Time capsule** | Write a line, seal it until an unlock date. Before that date the UI shows **only "Sealed"**; after it, press **Open** to read what you wrote | `capsules.json` |

**The boundary of shared calendars is stated in the UI, not just in this README**: real **live sync** needs a backend,
and the app sends **no user data** over the network (`net` covers one read-only weather GET, with no user data sent).
Live "edit here, change there" is therefore impossible.
The **About** page gives the most honest available version of this — **share-scope control**:
mark the events you are willing to share (share all / stop sharing), and export **only those**.
Private events never enter the package. Users still exchange packages through their own channels,
and the markers define the permission boundary. The UI says this plainly; it does not pretend a server exists.

**Mascot**: the home view has an octopus (Noto Animated Emoji, 48 WebP frames, CC BY 4.0).
Tapping it cycles through nine lines, one of which reads "imported events land on their day, and re-importing does not add duplicates."
It is not decorative: it is the only thing in this app that "answers" you, and the only usage hint you can read without opening the docs.

## End-to-end tests (reproducible)

All eight scripts start an isolated host locally, drive it through the host's remote-control bridge
(`/k` for input, `/snap` for a snapshot, `/g?raw=1` for a screenshot), step by step,
**and check the host log for compile/runtime errors before they finish**. A nonzero exit code means failure.

Before starting the host, each script first runs the **static gates** (`brace` / `quotes` / `toplevel` / `deps` / `paintfix` /
`btnfocus` / `cellhover` / `fncalls`) and exits immediately on a failure — so a syntax or rule error never wastes
ten minutes on a UI flow.

```bash
bash tools/run_all.sh        # One command: static checks + the eight flows below (serial, recommended)
bash tools/run_all.sh --fast # Static checks only, in seconds

bash tools/run_e2e.sh        # ① Basic flow: empty state → import → write → list
bash tools/run_conflict.sh   # ② Conflict → reschedule → export → round-trip idempotence → undo → About page
bash tools/run_edge.sh       # ③ Edge fields (RRULE / EXDATE / RDATE / escapes / folded lines) and round-trip
bash tools/run_negative.sh   # ④ Invalid input: empty / non-ICS / empty calendar / partial event / nonexistent date
bash tools/run_festival.sh   # ⑤ Holiday markers + festival-source switching (including pixel color assertions)
bash tools/run_layout.sh     # ⑥ Per-screen layout geometry (12 UI states, zero-size/offscreen widgets)
bash tools/run_new.sh        # ⑦ Write an event from a cell / recurrence / selection highlight / round-trip
bash tools/run_features.sh   # ⑧ To-dos / moods / goals / easter eggs / day-week-month views / mascot / capsules
                             #    (semantic assertions + local-first persistence and read-back + 9 new geometry scans)
```

Flows ①–⑤, ⑦, and ⑧ check **functional correctness** (state text, pixel colors, round-trip idempotence,
and cross-checks against source data tables). Flow ⑥ and step [5] of flow ⑧ check **whether the UI broke**:
they walk the app into each UI state and run geometry checks on every `/snap` snapshot
(zero size / negative coordinates / offscreen to the right). Pixel assertions cover only "the points we deliberately sampled" —
a Label squashed to zero height or a button pushed off the right edge fails no pixel assertion. The geometry guard exists for those cases.
⑥ covers the **events side** (import / conflict / export / About); ⑧ covers the **new-sections side** (to-dos / moods / goals / easter eggs / day-week views).

⑦ is the **only** flow that enters through "write an event in the UI without ICS." It earns its own script because that path
(cell `pick_cell` → new-event panel `save_new` → store → canvas redraw) **has no ICS parser to fall back on**, and none of the
first six flows reaches it. It also verifies that "yearly recurrence really expands into the next year" using event-dot
pixels read back from a screenshot, not a self-certifying assertion that "the status line says yearly."

⑧ covers the six sections added on 2026-10-01. It has an assertion method used nowhere else: **cross-checking against the
data tables in `main.splash`** (read `HISTORY` / `SOLAR_TERMS` back from the source and compare them character by character with
the UI text), plus **process-level evidence for local-first behavior** (kill the host, restart it in a different process, and read the data from disk again).

Override environment detection with `PY=` / `OCTO_CARD_HOST=` / `PORT=`.

**Why use `run_all.sh` instead of writing your own `for` loop**: these flows share one host process and one remote-control port,
so serial correctness depends entirely on "each flow really exits when it finishes." One flow that forgets to clean up
makes the failure **appear in the next flow** (port occupied / storage not cleared), and the error message sits one step away
from the real cause — expensive to diagnose. This project was burned by that once, when `run_festival.sh` failed to shut down.
`run_all.sh` therefore does three things explicitly:

1. Before each flow, confirm that port `$PORT` is free. The host's "readiness probe" only checks whether the port responds,
   so a zombie host still listening makes the new host fail to bind **and the probe hit the zombie**. The entire flow then tests someone else's process.
2. After each flow, call `kill_host` as a fallback regardless of how the flow exited, and confirm the port is released.
3. Use a **fresh storage directory for every round** (`app-data-<timestamp>-<pid>`, with a best-effort delete of the old one).
   It does not depend on deleting the previous directory: on Windows, `rm -rf` **fails silently** while a just-killed process still holds
   the handle, so the next round starts with the previous round's data, every layout-tree assertion passes (data loads asynchronously via `load()`),
   and only the pixel assertions disagree.

Each flow's full log lands in `.runtime/run-all/<script>.txt`; the terminal shows only the key lines.

### ① Basic flow (`tools/run_e2e.sh`)

Load [`seed.ics`](seed.ics) (three events: a UTC timed event, a `TZID=Asia/Shanghai` meeting with an organizer,
and a `VALUE=DATE` all-day event). All three date groups and weekdays render correctly, Chinese and `Asia/Shanghai` display intact,
and the **compile/runtime error count is 0**.

### ② Conflict flow (`tools/run_conflict.sh`)

Load [`conflict.ics`](conflict.ics): a `10:30–11:30Z` "Final info session" that deliberately collides with the
`10:00–11:00Z` "First-round deadline" from `seed.ics`.

| Step | Verified result |
| --- | --- |
| Import `seed.ics` | 3 events · no conflicts |
| Import `conflict.ics` | 4 events · **1 conflict found** |
| Conflict details | **30-minute overlap** · keep "First-round deadline" · move "Final info session (booked earlier)" |
| Apply suggestion | **0 conflicts remaining**; final info session moves `10:30 → 09:00` (immediately after the previous item) |
| Export | A complete 664-byte ICS (4 events, including `TZID` and `VALUE=DATE`) |
| **Re-import the exported text unchanged** | **0 added / 0 rescheduled / 4 skipped** |

The second-to-last row is the hard evidence that "export loses nothing": if `TZID` or the `Z` suffix were dropped,
re-parsing would treat the events as new and "added" would not be 0. This test caught two data-silently-destroying
defects during development (see the commit history below).

### ⑤ Holidays and festival sources (`tools/run_festival.sh`)

A `/snap` snapshot has **only `i / ty / r / w` and no color**, so the three meanings — "green dot = day off, dark-gray dot =
working festival, terracotta text = make-up workday" — **must be verified by reading screenshot pixels back**.
The script uses `tools/e2e.py dotcolor` to sample a 5×5 neighborhood around each marker in the screenshot,
vote on its color, and assert the resulting sequence.

Cells show not only dots but also **the festival name in small green text on every day off** (all seven National Day cells say
"国庆"). A green dot alone only proves "this is a day off," not "which holiday." Separate cells with a 1px divider so "which day is this"
stops blurring together (the container's line color shows through the gap rather than drawing a border on every cell).
When a festival name exceeds three characters, the app takes the first two: "国庆中秋" (2025-10) renders at about 49px at 9px font,
and with the green dot and spacing it overflows the roughly 52px cell content width — it was observed clipped as "国庆中秂".

⚠️ **Three same-size (3.5px) dots appear in cells** and look identical in snapshots; only pixel read-back distinguishes them:
**green** (public holiday), **dark gray** (festival on a working day, such as 9/18, Halloween, or the Long March anniversary),
and **terracotta** (a scheduled event). So "the number of dots in a month" = days off **+** working festivals
(+ days with events). The expected values below follow that identity; they do not just count green dots.

| Step | Expected | Result |
| --- | --- | --- |
| 2026-09 (CN) | Mid-Autumn 3 days off + 9/3 and 9/18 working festivals + a "班" marker on 9/20 | `WORK,WORK,OK,OK,OK` · `EVENT` |
| 2026-10 (CN) | National Day 7 days off + 10/22 working festival + a "班" marker on 10/10 | `OK×7,WORK` · `EVENT` |
| 2026-10 (Intl only) | All CN markers disappear; only Halloween's **dark-gray dot** remains | `WORK` · no "班" marker |
| 2026-10 (All) | Union of 7 green + 2 dark-gray (Long March and Halloween) | `OK×7,WORK,WORK` · `EVENT` |
| 2025-10 (CN) | National Day + Mid-Autumn, 8 days + 10/22 working festival + make-up work on 10/11 | `OK×8,WORK` · `EVENT` |
| 2025-09 (CN) | No days off; 9/3 and 9/18 working festivals + a "班" marker on 9/28 | `WORK,WORK` · `EVENT` |

> Why sample by "voting" rather than reading the center pixel: at the current DPI, a 3.5px dot is only about 6px across,
> and its edge is antialiased; the holiday green `#15803d` and working gray `#6b6560` have **nearly the same brightness**
> (≈100 vs ≈102), so a median or "darkest pixel" rule misclassifies both.

> The "班" marker pixel check once "failed in October, passed in September" (2026-10). The suspected cause was the sampling window
> touching a nearby weather icon. **It could not be reproduced on 2026-10-08**: all four "班" checks passed, and the result did not
> change after restoring the window height to 412x892 and rerunning the same code — no dependence on window height, and no evidence
> for the weather-icon theory. The detector was therefore **left unchanged** (the 5×5 neighborhood in `dot_kinds` stays as-is).
> If it reproduces, dump that month's raw cell rectangles and BANXY first; do not change the expected values first.

## ICS support

| Field / feature | Read | Export | Notes |
| --- | --- | --- | --- |
| `VEVENT` / `VCALENDAR` | Yes | Yes | Multiple events; `CRLF` and folded lines follow RFC 5545 |
| `DTSTART` / `DTEND` (UTC, `…Z`) | Yes | Yes | The `Z` suffix is preserved |
| `DTSTART;TZID=…` | Yes | Yes | **The `TZID` parameter is written back unchanged**, never downgraded to floating time |
| `DTSTART;VALUE=DATE` (all-day) | Yes | Yes | The `VALUE=DATE` parameter is preserved, and all-day events are excluded from automatic rescheduling |
| `SUMMARY` / `LOCATION` | Yes | Yes | Text escapes (`\,` `\;` `\n`) are handled in both directions |
| `UID` / `SEQUENCE` | Yes | Yes | `UID` drives deduplication; `SEQUENCE` appears in the list as `# seq N` |
| `ORGANIZER` | Yes | No | Used to weight commitment ("booked earlier"); not rewritten on export |
| `RRULE` (recurrence rule) | Preserved verbatim | Written back verbatim | **Imported rules are not expanded**; four UI-created repeat settings are expanded — see limitations below |
| Other properties (`VALARM` / `ATTENDEE` / `CATEGORIES` / `CLASS` / `TRANSP` / `GEO` / `PRIORITY` / `CREATED` / `LAST-MODIFIED` / `X-*` …) | Preserved verbatim | Written back verbatim | **Not parsed or displayed, but never dropped**: each original line stays with the event and is written back unchanged. Container properties (`BEGIN:VALARM`…`END:VALARM`) keep their wrappers, so the export remains valid ICS. The import panel lists which property types came in |
| `VTIMEZONE` (block definition) | Preserved verbatim | Written back verbatim | Not parsed and not converted; see limitations below |

## Known limitations

This section lists **what the app cannot do**. It is here rather than buried in release notes because
users arrive from the store page and read the README first — leaving these out makes people think the app is broken.

### No cross-time-zone conversion

When an ICS file contains `DTSTART;TZID=America/New_York:20261103T090000`, the app **uses the literal 09:00 and does not
convert it to your time zone**. The event list marks such times "literal" so you can tell.

The reason is not laziness but missing authoritative data: a full conversion requires reading the `STANDARD` / `DAYLIGHT`
rules in the `VTIMEZONE` block, and the host **has no time-zone database**
(per the source comment in `makepad/platform/src/script/timer.rs`: "The platform has no timezone database").
A half-implemented conversion is more dangerous than none — it produces a time that looks right but is wrong.
The `VTIMEZONE` block is preserved verbatim and written back on export, so other software can convert it properly.

### Weather and city selection fail on Windows

Windows users see an empty weather field and a city button that does nothing, with **no error message**.

This is **a defect in the host network layer, not an app bug**, and the app cannot work around it:

```
makepad/platform/src/script/res.rs:574             the platform sets a "reserved" header itself
 → makepad/platform/network/src/backend/windows/http.rs:43
 → makepad/platform/network/src/blocking_http.rs:220  is_reserved_header → rejected
 → makepad/platform/network/src/blocking_http.rs:513  "user-agent" is on the reserved list
```

Only Windows is affected: the Linux and Apple backends hand-build header strings on raw sockets and
bypass this check; only the Windows backend reuses `blocking_http::Request`.
The fix belongs in the makepad repository. The calendar itself (import / conflict / reschedule / export)
works **fully** on Windows; only those two network features are affected.

## Conflict resolution rules

Two overlapping time intervals count as a conflict, and the overlap is reported as a duration (for example, "30-minute overlap").
The app does not pick which event to move at random; it computes a commitment weight:

| Rule | Trigger | Suggestion |
| --- | --- | --- |
| Hard commitment | Title contains `截止` / `提交` / `deadline` / `答辩` / `面试` / `考试` | **Keep**, do not move |
| Booked earlier | Has an `ORGANIZER` (someone else invited you or attendees already exist) | **Move**, with a new time slot |
| All-day event | `VALUE=DATE` | Excluded from automatic rescheduling (reducing a whole-day commitment to a 1-hour meeting would break its meaning) |

The new slot sits "immediately before or after the conflicting event, without overlapping any other event" —
so in the example above, `10:30–11:30` becomes `09:00–10:00`, right before the 10:00 deadline.

## Data sources and limits

- **Data comes only from text you paste.** The host gives script applications no file picker, and `clipboard` has no usable
  permission path, so **pasting is the only input channel** — a platform constraint, not a shortcut in the design.
  `seed.ics` and `conflict.ics` in this repository are synthetic test data and contain no real personal information.
- **Holiday data is built in and frozen per release.** Calendar modules for holidays / solar terms / this-day-in-history have
  **no network permission**, so public holidays **must be compiled in** (`net` is used only for Open-Meteo weather). The built-in
  data covers **2025 and 2026**, compiled from the State Council General Office notices "On the 20XX Holiday Arrangements":
  holiday spans and make-up workdays are written into the `HOLIDAYS` / `WORKDAYS` / `CN_SPANS` constants in `bundle/main.splash`.
  **2027 and later do not appear automatically** — a deliberate choice: an explicit "no data" beats a wrong guess that makes you miss work.
  International holidays include only **fixed-date** ones (New Year / Valentine's / Women's Day / April Fools' / Labor Day /
  Children's Day / Halloween / Christmas Eve / Christmas) and **exclude movable feasts** such as Easter and Thanksgiving (they need astronomical algorithms).
  International holidays are hints only and **do not mark days off** — workday rules differ by country, and a wrong marker is worse than none.
- **Solar-term data is computed, not copied.** It is also compiled in (no network permission), but it is not transcribed from a table:
  `SOLAR_TERMS` covers **144 solar terms across six years, 2025–2030**, computed once by a throwaway script in `docs/` with the
  **Meeus astronomical algorithm** (one term every 15° of apparent solar longitude) and frozen as constants.
  Why compute it: **the common "Shouxing formula" is off by a day for Yushui 2026** (verified). An off-by-one day looks identical to a
  correct value in the UI; only algorithm-versus-algorithm comparison catches it. Outside those six years the UI falls back to an
  approximation and **prefixes the value with "≈"** so you can see it was not computed.
- **"This day in history" is a selection, not a complete set.** It has **75 entries**, weighted toward science / technology /
  exploration / culture and deliberately avoiding political and controversial events. For a day with no entry, the UI says
  "nothing recorded for this day (a limited selection, not a complete set)" — the boundary appears in the UI rather than as a blank
  that looks like a bug.
- **Time capsules are not encrypted.** A capsule is one local record in `capsules.json`; before the unlock date the UI shows
  only "Sealed · unlock M/D". **It is not a security mechanism** — anyone with the same machine and permissions can open the
  JSON and read it, and the UI says so. Treat it as a ritual, not a safe.
- **Shared calendars have no live sync (a capability boundary, not a shortcut).** Real multi-user sync needs a backend, and the app
  sends **no user data** over the network (`net` covers one read-only weather GET, with no user data sent), so it is technically impossible.
  The **About** page offers the most honest version — **share-scope control**: mark which events you are willing to share, and
  the exported share package includes **only those**; private events never enter it. Exchange happens through your own channels,
  and the markers define the permission boundary. This text is **printed directly in the app UI**, not left to a README you might never reopen.
- **Recurrence (`RRULE`) uses two channels with different semantics, and they must be described separately:**
  - **Import channel (no expansion)**: an incoming `RRULE` uses only the first `DTSTART`, so a "weekly meeting" shows as a single row.
    The `RRULE`, together with `EXDATE` / `RDATE`, is **preserved and written back verbatim**; no fields are silently dropped.
  - **UI channel (expanded)**: events created with "tap a cell → Repeat → Save" really expand across `Daily / Weekly / Monthly / Yearly`
    and show event dots on the matching dates (a yearly event appears again the following year).
  - **The UI channel expands only "plain" rules.** The check is a lightweight match: compare the start date by year / month / week / day
    step. Any rule with modifiers (`INTERVAL` / `BYDAY` / `BYSETPOS` / `COUNT` / `UNTIL` …) **is not expanded** and keeps a single dot on
    `DTSTART` — for example, `FREQ=WEEKLY;INTERVAL=2` (every other week) and `FREQ=MONTHLY;BYDAY=-1FR` (last Friday of the month).
    This is deliberate: **better to mark too little than to mark wrongly** (labeling every-other-week as weekly, or a month-end Friday as
    "the same day number as the start date," is worse than no marker). The implementation is a whitelist, `rrule_plain()`, with
    regression coverage in `tools/rrule_guard.py`.
  - **Known edge cases**: `FREQ=YEARLY` starting on February 29 produces no occurrence in common years (per RFC 5545 an invalid date
    is skipped, not shifted to March 1); `FREQ=MONTHLY` starting on the 31st produces markers only in 31-day months. The UI gives no
    extra warning for either case.
- **User data stays on the device**; `manifest.json` requests `storage` (on-device storage) and `net` (one read-only Open-Meteo weather
  GET, with no user data sent) (see [PRIVACY.md](PRIVACY.md)).
- **Platform verification: Windows, macOS, and Linux have all been verified on real hosts; mobile remains unverified.**
  - **Windows** (the original developer's platform) and **macOS** (completed 2026-10-01) pass all eight static gates and all eight
    end-to-end flows, so `listing.json` declares `windows` + `macos`.
  - **Linux** (Ubuntu 24.04.5 LTS, completed 2026-10-04): `run_e2e.sh` 10/10 green, `run_conflict.sh` 17/21. **The four remaining
    reds are fixture limits, not app defects** — the assertions scan only in-viewport text (`/snap` returns only in-viewport widgets),
    while the targets are offscreen. The same bundle produced **exactly the same four reds** on v0.4.0, so Linux is not the cause.
    See `docs/regression-status-2026-10-04.md` for the full attribution.
  - ⚠️ **Linux reproduction requires `Xvfb :99 -screen 0 1400x1050x24`.** At the default 1400x1050 window size, the import panel is
    pushed out of the viewport and even the **Import** button is unreachable (a different symptom from P0-3; do not confuse them).
  - (Three "test-hardcoded assumptions" fixed while completing macOS: absolute month positioning, clearing the input field, and
    buttons falling out of the viewport — see comments in the corresponding scripts under `tools/`.)
  - **Mobile** (iOS / Android) hosts are not available, so these platforms are entirely unverified and make no compatibility claim.
- **No account and no sync**: no sign-in, no cross-device sync, no external calendar subscriptions.

## Permissions and privacy

**What the app itself does comes first; the host's own wording follows** — the reverse order reads like evasion:

The app requests `storage` (on-device storage), `net` (**one read-only GET to Open-Meteo weather, two hosts**),
`model` (two model calls, each only after you press a button: conflict rescheduling suggestions and AI scheduling parsing), and `mail` (reads meeting invitations and adds previews
only in the full OctoSense shell; never writes to the event store automatically):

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

Here is where each capability is used, what it sends, and when:

| Capability | Where it is used | What it sends | When |
| --- | --- | --- | --- |
| `storage` | Event store, weather cache, import snapshots, selected weather city | **Nothing** | On-device only, at all times |
| `net` | Weather on month cells (`sys.weather`, fetched per day, cached locally after one cold start); translating a typed city name to coordinates (`sys.geocodenum`) | Weather: coordinates and date; city change: **only the city name the user typed**. **No event fields in either case** | Weather on the first cold start; city change only when the user presses Apply; offline falls back to the last cache |
| `model` | "Ask the model for a plan" in conflict details; "Parse" in the AI scheduling panel | Reschedule: **only that conflict's titles/weights/duration/rule suggestion** (anonymous placeholder instead of real UID; never location, description, attendees, or attachments). AI scheduling: **your sentence after local redaction** (email/URL/long digit runs stripped, ≤200 chars) | Only after the user presses the corresponding button |
| `mail` | The **Mail** button in the import panel: reads meeting-invitation mail and adds it to the preview | **Available only in the full OctoSense shell**; reads subject / sender / date / time, not the body; **never writes to the event store automatically** | Only after the user presses **Mail**; `card-host` has no such service and degrades gracefully |

Four hard commitments, each with a matching code path and test:

1. **Event data never leaves the device.** None of the five paths — import, parse, conflict detection, rescheduling, and export —
   touches the network. The only automatic outbound request is weather, which sends coordinates and a date.
2. **The `net` allowlist has exactly two domains, both Open-Meteo**:
   `api.open-meteo.com` (weather) and `geocoding-api.open-meteo.com` (city name → coordinates).
   A third domain, `archive-api.open-meteo.com`, was once declared but has zero references in testing, so it was removed in v0.5.0.
   ⚠️ The manifest does **not** include `location` — the app does not request that permission and performs no automatic geolocation.
3. **`model` sends only when you press the button, and sends the minimum information about one conflict.**
   A returned time slot passes seven checks before the app writes it; a failed check falls back to the rule engine immediately.
4. **`mail` reads only mail-list metadata and works only in the full OctoSense shell.**
   It reads subject / sender / date / time, not bodies, attachments, or recipients; parsed preview events stay in memory and are
   never written to the event store automatically. When `card-host` registers no mail service, it degrades gracefully.
5. **The two actions v0.6.0 adds are on-device and send nothing over the network** (test-build content):
   - **Clipboard write**: it only writes when you press "↓ Export", and what it writes is exactly the ICS text already shown on
     the page — no extra data. The startup capability probe uses **deliberately invalid arguments** (one key too many), so it
     **never touches your real clipboard**.
   - **Open settings**: it only opens the host's settings page when you press "Configure model"; the probe likewise uses invalid
     arguments and never opens anything. When the host does not support it, **the button is not shown at all**.
   ⚠️ On the currently released host (rc.6) neither of these ever happens — the services do not exist, so the probe falls back.
   See sections 5 and 6 of [PRIVACY.md](PRIVACY.md).

### Why users pick a city instead of using geolocation

The first-round judges asked whether weather was hardcoded to Beijing. Answer: **since v0.5.1 users can pick a city,
but the app still does not geolocate automatically** — the host's capabilities decide this; it is not a shortcut.

The host's geolocation interface `sys.gps` **always reports "no location" on desktop hosts**:
by the host's own source comment, it is "Fed by the Android LocationListener through JNI"
(the `sys.gps` implementation in `splash.rs`), so **only Android has a location provider**;
macOS and Windows have none. Requesting `location` on desktop would only make the store show "use your location"
while never returning data.

So the app takes another route: **the city button at the top right of the month view → type a city name → resolve coordinates →
fetch weather for those coordinates**. The default remains Beijing, and the top-bar button shows the current city — no pretense of geolocation.

![City picker](docs/media/city-picker.png)

<sub>This is a crop of [`01b-city.png`](bundle/screenshots/01b-city.png) (city input area only;
the full-screen capture is linked). Store screenshots are 824×1702 tall; dropping one into the body would leave a screenful of whitespace.</sub>

The official documentation supports this trade-off: `ui-profile-l0.md` states
"a coordinate a card carries is a place the device is not" — a card-carried coordinate does not mean "where the device is," so labeling it honestly is the right move.

**This choice stands because it actually works** (`tools/verify_city.sh`, 12 assertions all passing):
typing "Shenzhen" writes `lat=22.54554 lon=114.0683` to disk, clears the 37-line weather cache, refills it from the new coordinates,
and produces zero host runtime errors.

See [PRIVACY.md](PRIVACY.md) for a capability-by-capability comparison.

**About the host's wording for `storage`:**

> Keeps its own data on this device, in a space only it can read.
> Never contacts the network.

⚠️ The `Never contacts the network.` line **describes only the `storage` capability**, not the whole app — this app does request
`net` and `model`. So "the app never contacts the network" is false; the three specific boundaries in the table above are what hold.

## Demo videos

[![OctoSense Calendar demo cover](docs/media/octosense-demo-cover.jpg)](docs/media/octosense-demo-3min.mp4)

Both versions are **real screen recordings from a live host** (`tools/record_demo.py` drives the remote-control bridge step by step),
not rendered mockups or post-produced composites: the UI state behind every caption was actually produced at that step.

| Version | Length | Purpose | File | Bilibili |
| --- | --- | --- | --- | --- |
| Full | 3 min 27 s | Defense / complete flow: import → conflict → reschedule suggestion → undo → lossless export | [`octosense-demo-3min.mp4`](docs/media/octosense-demo-3min.mp4) · 7.14 MiB | https://b23.tv/J2TaS04 |
| Short | 1 min 39 s | Quick overview / store page | [`octosense-demo-1min30.mp4`](docs/media/octosense-demo-1min30.mp4) · 3.66 MiB | https://b23.tv/oRMzDi5 |

Specs: 824 × 1842 (portrait, following the host window) · H.264 High + AAC · 24 fps · narration track.

> **Asset credit**: background music is Yiruma's *River Flows In You* (copyrighted; used only as bed music for this demo,
> not redistributed); the Chinese narration was generated live with macOS `say -v Tingting`.
> See [THIRD-PARTY.md](THIRD-PARTY.md) for the full third-party list.

> Click the cover or a filename to open the file on GitHub (the file page offers **Download raw file** at the top right;
> after `git clone`, open it with any player). The next section is the **segment-by-segment script** for the same flow;
> following it reproduces every step of the finished video.

## Demo script (2-3 minutes)

Follow this script; every step maps to a verifiable output:

| Time | Action | Say this |
| --- | --- | --- |
| 0:00 | Show the empty state | "It needs no network and no account. It starts empty, because data can only come from text you paste." |
| 0:15 | Import → paste `seed.ics` → parse | "Three events parsed. Notice it recognized three time formats: UTC, Shanghai time zone, and all-day." |
| 0:35 | Write → scroll the list | "Three date groups, weekdays, times, locations, and time zones all line up." |
| 0:55 | Import again → paste `conflict.ics` → write | "The new meeting collides with an existing deadline — **1 conflict found**, not a vague 'there is a conflict.'" |
| 1:20 | Press Details | "A 30-minute overlap. It treats the deadline as a hard commitment to keep, moves the meeting with an organizer, and gives a concrete new time." |
| 1:45 | Press Apply suggestion | "One click, conflicts at zero. If the change is wrong, you can undo it." |
| 2:00 | Press Undo → import again → export | "The export is complete ICS." (Point at `TZID=` and `VALUE=DATE` in the input) |
| 2:20 | Turn off the network (optional) | "The **core calendar** still works offline — weather needs one connection on first cold start, then uses the cache; nothing else reaches the network." |
| 2:30 | Close | "Re-import the exported text unchanged and get '0 added / 0 rescheduled / 4 skipped' — that is the proof that nothing was lost." |

## Repository layout

```
bundle/                 The application bundle submitted to the host
  main.splash           All UI and business logic (single file)
  manifest.json         Capability declarations and integrity stamp
  listing.json          Store metadata (description / category / screenshots / publisher)
  assets/icon.svg       App icon (archive-folder palette)
  screenshots/          Store screenshots (captured from a real host, not rendered mockups)
  octo-mascot-*.webp    Mascot assets (shipped in the bundle, not loaded from a CDN)
tools/                  Development and test tools (not part of the app runtime)
  _env.sh               Shared environment detection (python / card-host / port / proxy)
                        + static_gate static checks + boot_host/kill_host lifecycle
  run_all.sh            One-command full regression: static checks + eight serial flows (recommended entry point)
  run_e2e.sh            ① Basic flow test
  run_conflict.sh       ② Conflict · export · round-trip · undo test
  run_edge.sh           ③ Edge fields and round-trip idempotence test
  run_negative.sh       ④ Invalid input test (including "nonexistent date")
  run_festival.sh       ⑤ Holiday markers + festival-source switching test (with pixel color assertions)
  run_layout.sh         ⑥ Per-screen geometry scan (12 UI states · events side)
  run_new.sh            ⑦ Write from a cell / recurrence / selection highlight / round-trip test
  run_features.sh       ⑧ New-sections test (semantics + local-first + geometry scan)
  shots.sh              Reproducibly generate the store screenshots in bundle/screenshots/
  e2e.py                Remote-control bridge driver (input / click / read text / screenshot / sample color)
  newflow.py            Interaction driver for ⑦: tap cell → type title → cycle repeat → save → turn month
  featflow.py           Interaction driver for ⑧: six-section semantic assertions / --restore restart read-back / --scan geometry
  rrule_guard.py        Negative regression for ⑦: modified RRULEs must never be mis-marked (whitelist sentinel)
  shotnew.py            Put the UI in the "writing today's event" state for store screenshots
  layout_scan.py        Check /snap for zero-size / negative-coordinate / offscreen visible widgets
  zoom.py               Pure-stdlib PNG decoder: crop enlargement + pixel sampling (/snap carries no color)
  brace.py quotes.py deps.py toplevel.py   Static checks on main.splash
                                           (balanced braces / matched quotes / forward references / top-level definitions)
  paintfix.py           Gate for "draw backgrounds with RoundedView/CircleView/SolidView"
  btnfocus.py           Gate for "every ButtonFlat sets color_focus"
                        (omit it and a button "disappears" on one click — see Troubleshooting above)
  cellhover.py          Gate for "click-layer state colors must be translucent"
  fncalls.py            Gate for "functions called but never defined"
  fixtures/             Bad inputs for negative cases (non-ICS text / empty calendar / partial event / nonexistent date)
  drive.py dump_snap.py         Early drivers and snapshot parsers (kept for reference)
seed.ics                Baseline test data (3 events covering three time formats)
conflict.ics            Conflict test data (overlaps seed by 30 minutes)
edge.ics                Edge test data (RRULE / EXDATE / RDATE / escapes / folded lines)
.github/
  ISSUE_TEMPLATE/
    bug-report.yml      Problem report template (fields mirror what SUPPORT.md asks for)
    config.yml          Blank-issue switch plus three links (security / upstream / build)
  workflows/
    publish-app.yml     App Hub publishing workflow: on tag push, produces the
                        GitHub-attested app.bundle.pack.json (no publisher key needed)
review/                 Release review records (for App Hub maintainers; not app runtime)
  GATE.txt / GATE.json  The hub check admission output (PASSED, no findings)
  QUESTIONS.json        The 7 review questions from hub scan
  ANSWERS.md            The publisher's answers, each citing source locations
  README.md             What these files are (and are not)
PRIVACY.md              Privacy policy (listing's privacy_policy_url points here)
SUPPORT.md              Support and reporting channel (listing's publisher.support points
                        at this repository's issue list; this file is its text version)
SECURITY.md             Security policy (supported versions, how to report, redaction rules)
docs/                   Test records, research notes, and demo videos
  media/                Demo videos (full 3:27 / short 1:39) and cover image
```

The app itself **depends only on `bundle/`**: one `main.splash` plus static assets, with no third-party runtime dependencies.

## Troubleshooting

**Screenshots do not match the current action, or clicks seem to do nothing.** Check the proxy first:

```bash
env | grep -i proxy
```

If `http_proxy` is set, **requests to `127.0.0.1` also go through the proxy**, returning a 502 or a stale screenshot from
the previous frame — a highly misleading symptom. The test scripts already set `NO_PROXY=127.0.0.1,localhost` in `tools/_env.sh`
and use `curl --noproxy`; do the same when debugging by hand, and add a random parameter to the screenshot URL to defeat caching
(`/g?raw=1&t=$RANDOM`).

**`FATAL: host not ready`.** Check the tail of `.runtime/run.log`. Common causes are an occupied port (try `PORT=8199`) or a wrong
`--bundle` path.

**`octo check` reports `REFUSED: listing: …`.** `listing.json` has **hard limits**; exceeding one is not a warning but an
outright **rejection** (hit twice on 2026-10-01):

| Field | Limit |
| --- | --- |
| `keywords` | **≤ 10 items** |
| `screenshots` | **≤ 8 images** |

The errors read `listing has more than 10 keywords` and `listing has more than 8 screenshots`.
When adding a screenshot, do **not** just append to the array — either replace a less informative one, or keep the extra
in the repository as evidence without listing it. After the change, rerun `octo check bundle` and confirm the `listing:` `REFUSED`
has disappeared (the local hub also refuses the digest because of a tooling difference — a known behavior described in
"Run the admission check" above).

(On Windows, point `octo` at the `.exe` files explicitly: `OCTO_HUB=<…>/hub.exe OCTO_CARD_HOST=<…>/card-host.exe`,
or it reports `hub not found`.)

**UI text is clipped.** Host font widths differ substantially from browser widths (`font_code` ≈0.8 em,
`font_regular` ≈0.9 em, versus roughly 0.5 em in browsers), and every `Label` adds about 7px of horizontal overhead.
After changing copy or adding fields, rerun the test scripts to confirm.

**Chinese text (especially CJK) collapses into a few middle strokes, looking like a dot.** This is a host-layout pitfall,
**not a missing draw**:

When `Label{height: 19}` sits in a `flow: Down`, makepad takes **`max(explicit height, natural line box)`**.
Text at `font_size: 12` has a natural line box of about **26px** — so writing 19, 21, or 23 still occupies 26px.
A container sized from "what I wrote" therefore **overspends** and squashes later siblings;
the squashed text keeps only a middle strip of pixels.

Measured data (the "班" marker in a calendar cell):

| Cell height | Actual marker-row height | Result |
| --- | --- | --- |
| 34 px | 8–13 px | "班" reduced to a 2 px fragment |
| 46 px | 17 px | Still a fragment |
| **52 px** | **23 px** | **"班" renders whole and clear** |

Two lessons: ① budget **≈ 2.2 × font_size** for the line box when sizing **text**, and give the container enough room;
② diagnose this by dumping the layout tree and reading the **measured heights of sibling nodes** (`python tools/e2e.py dump`),
not the values you wrote. The pixel assertion in `tools/run_festival.sh` exists to prevent a regression.

### A button disappears after one click: every `ButtonFlat` needs `color_focus`

**Symptom**: press "Festival CN" once and the whole control turns white (as if it vanished), then reappears on hover;
the dark-background **Import** button turns white when pressed.

**Root cause** (confirmed by reading makepad's `widgets/src/button.rs`): a button's fill is a **four-state blend** —

```
fill = color.mix(color_focus, focus)
            .mix(color_hover, hover)
            .mix(color_down, down)
            .mix(color_disabled, disabled)
```

`Hit::FingerDown` calls `cx.set_key_focus(...)`, so a button **receives keyboard focus when pressed** (`focus = 1`).
If you set only `color` / `color_hover` / `color_down` and **omit `color_focus`**, the focus state falls back to the
theme default `theme.color_outset_focus` (light) — a light button looks "gone," a dark button looks "turned white." The same
applies to the border and text (`border_color_focus` / `draw_text.color_focus`).

**Fix**: set `color_focus` on every `ButtonFlat` to the same value as `color`, so gaining focus changes nothing visually.
All 16 buttons in the project have been fixed; new buttons must follow the same rule.

**Verification**: press the button → move the pointer away with `/m?k=move&x=&y=` → capture with `/g?raw=1` →
read the button's center pixel with `tools/zoom.py`. It must still equal `color`, not `#ffffff`.

## License and third-party assets

- The source code is released under the **Apache License 2.0**; see [LICENSE](LICENSE).
- The octopus mascot in the UI is `:octopus:` (U+1F419) from **Noto Animated Emoji**, used under **CC BY 4.0**;
  see [THIRD-PARTY.md](THIRD-PARTY.md) for attribution and the in-app About page.
- The app displays this asset only on the About page to credit its source. It makes **no commercial use of it and does not
  redistribute the asset library itself**.

---

## v0.5.3 changelog (gap-fill branch)

This release fills the missing capabilities in sections 04 / 05 / 07 of the official seven-part guide, while preserving ICS
round-trip integrity and a single write point.

- **04 App Card simulator**: the conflict-details area gains a "Card view" entry that simulates a desktop card, shows the
  "original meeting" and "conflicting booking" side by side, and offers one to three alternative time slots. Pressing any
  button calls the same `reschedule()` implementation.
- **05 Mail context**: `manifest.json` adds the `mail` capability; the import panel gains a **Mail** button that calls
  `host.request("mail.list")` to read meeting and invitation subjects, parses them into preview events added to `merged`, and
  **never writes to the event store automatically**. On hosts without a `mail` service (such as `card-host`) it degrades
  gracefully with "the mail service is only available in the full OctoSense shell."
- **07 Trigger timing**: conflicts are rescanned automatically after startup `load()`, after write confirmation
  `confirm_import()`, and after applying a suggestion `apply_advice()`. A new "auto-rescan conflicts after event changes"
  toggle persists to `aux.json`; when enabled, every event change (write / create / clear / undo) triggers a rescan and the
  status bar warns about newly detected conflicts.
- **Engineering constraints**: `reschedule()` remains the only write point; all-day events still skip automatic rescheduling;
  conflict details still quantify the overlap; undo still uses snapshots; all 13 static gates and eight end-to-end flows pass.

---

## v0.5.4 changelog (judge feedback: model explainability)

This release implements the 🟡 medium-depth recommendation for OMA from the *First-round analysis of four calendar teams*:
the model now takes "one step further" in conflict resolution — besides a suggested time slot, it explains the weighting
behind the keep decision. The write path and the seven gates are **unchanged**.

- **Model explanation text**: the `model.complete` schema adds a `keep_why` field (≤120 characters), and `AI_TASK` now asks
  the model to explain "① why the fixed event should be kept (based on commitment weight) and ② why the new slot is better."
  After a model plan passes the seven `ai_verify()` checks, the explanation appears in the conflict-details **Card view**
  (`card_ai_note`); **plans rejected by the gates never show their explanation** — a gated plan comes with a gated explanation.
- **Configurable mail-read count**: the import panel's Mail area gains a count field. Users set how many recent messages to
  read (default 20, valid range 1–200; out-of-range values fall back to the default with a notice).
- **Invariants**: `reschedule()` remains the only write point; the seven-gate logic is byte-for-byte unchanged
  (`test_ai_gates.py --sync` passes); the ICS round-trip still yields 0/0/N; `keep_why` is display-only and never affects a
  decision or a write.

---

## v0.5.7 changelog (review fixes, detail-panel interaction fixes, and e2e coverage for new features)

This release follows v0.5.5 (weekly report) and v0.5.6 (version history and undo, cancellation of automatic release). It fixes
all P0–P3 items from the v0.5.6 review report plus one detail-panel interaction defect reproduced by a real user.

- **Event-detail tabs "did nothing"** (reproduced in a human-visible window): two root causes — ① in day view the detail panel
  was squeezed to 88 visible pixels with all tab content offscreen (the calendar's "make room" rule skipped the detail / AI
  scheduling / weekly-report panels); ② makepad's `TextInput.set_visible` is a no-op, so the notes and minutes inputs always
  occupied space together. The fix centers the panel, makes the five tabs mutually exclusive, and defaults to **Notes**.
- **Auto-event rescheduling correctness**: 60-minute to-dos are no longer rescheduled as 30 minutes; **Event details** opens
  the first **active** event of the day (skipping canceled ones); canceling a blocking event now moves auto events into the
  freed slot.
- **P0–P3 review fixes**: weather re-evaluation storm defense, `HOST_ERROR_WHITELIST` regex, shellsafe self-reference detection,
  mail capability documentation sync, rebalance duration across days, long goal-card titles squeezing buttons, e2e injection
  budget scaling, and more (commit chain in [`docs/RELEASE-NOTES-v0.5.7.md`](docs/RELEASE-NOTES-v0.5.7.md)).
- **Test coverage**: e2e for the combined scenario of historical undo plus automatic release after cancellation (18 assertions,
  including a UI undo loop); the driver's "today" is aligned with the app process date so crossing midnight no longer causes
  a cascade failure.
- **Verification**: full serial regression on macOS **9/9 PASS** (see [`docs/REGRESSION-v0.5.7.md`](docs/REGRESSION-v0.5.7.md)).

---

## v0.5.8 changelog (AI-scheduling auto-gap fix and listing copy alignment)

This release fixes a correctness gap found in code review and aligns the store listing with the README. No new features and
no changes to capabilities or `network.hosts`.

- **AI-scheduling auto rescheduling gap**: the new-event branch of `apply_ai_schedule()` previously wrote only `dtstart` /
  `dtend` and called `mark_auto()` without setting `start_minutes` / `end_minutes` — the same shape as the `todo_schedule()`
  gap fixed in v0.5.7. The result: the real duration was lost on "cancel auto rescheduling" and defaulted to 30 minutes.
  Fix: write the minute fields explicitly in the new-event branch.
- **Listing copy alignment** (`bundle/listing.json`):
  - Added the headline from the v0.5.7 release notes;
  - Changed the weekly-report description from "text generated by `model.complete`" to "text assembled locally, with no model
    call and no automatic outbound request" (`generate_weekly_report()` is local assembly with zero model calls);
  - Changed the v0.5.6 line "no search / statistics / reports" to "no new search / statistics / report features; the local
    manual weekly-report entry remains" (the code entry still exists);
  - Changed the section description from "five sections" to "six sections," splitting "Trivia / event eggs" and "Time capsule"
    to match this document.
- **Release-doc backfill**: [`docs/RELEASE-NOTES-v0.5.6.md`](docs/RELEASE-NOTES-v0.5.6.md) now records measured values
  (commit `9506aba` / Release id `411252144` / zip sha256 / blake3 `1a61cbac…`);
  [`docs/RELEASE-NOTES-v0.5.5.md`](docs/RELEASE-NOTES-v0.5.5.md) is marked a prerelease draft (v0.5.5 was never released
  separately; its features landed in v0.5.6).
- **Invariants**: the single `reschedule()` write point, the seven-gate logic, and the 0/0/N ICS round-trip all hold.

---

## v0.5.9 changelog (two-platform test report fixes: version governance and test-harness root causes)

This release addresses the Linux and Windows 11 test reports for v0.5.8. Both reports confirmed **zero app-body defects**
(every failure landed in the test harness or the platform layer), and this release reduces the reported problems to three
dispositions. **No functional change to the app**, and no new capability or `network.hosts` entry.

- **About-page version drift (Windows report P1)**: a hardcoded 0.5.4 disagreed with the manifest's 0.5.8. `manifest.json`
  is now the single version source; the About page reads 0.5.9, and a new `tools/version_gate.py` static gate (13 → 14 gates)
  fails on any drift.
- **Geocoding domain kept on purpose (Windows report P3 rejected)**: the domain is reached through the host-provided
  `sys.geocodenum` only when the user presses the city button, so the absence of a grep hit in app source is expected
  (v0.5.1 removed it by mistake — a lesson). `listing.json` now documents the trigger path.
- **Test-harness root causes**:
  - T1 (P1) the "班" assertion in run_festival reads `.snap.json` snapshot text instead (new `BAN_SNAP`); pixel color checks
    are downgraded to WARN — this eliminates the deterministic Linux llvmpipe failure (the only FAIL in the v0.5.8 Linux report, 8/9);
  - T2 (P2) marker-dot assertions move from exact sequence matching to set matching (color kinds and counts), removing flaky
    reds from page-turn races;
  - T3 (P1) featflow section clicks gain a check plus retry, absorbing probabilistically lost synthetic clicks on Windows
    (a tool-side fix for the 20 cascading failures in run_features, with no app change);
  - T4 (P3) new `tools/mkdev_bundle.sh` strips signatures into a dev copy in one command; `boot_host` errors now suggest `OCTO_BUNDLE`.
- **Windows weather reserved-header (report P2)**: the toolchain source removed its custom User-Agent in v0.5.7 (2026-10-13);
  the issue is resolved after rebuilding card-host. Rebuild the host on the test machine and retest.
- **Verification**: all 14 static gates pass; **full regression 9/9 PASS** (serial on macOS: run_e2e 10/10 · run_conflict 21/21 with
  a 0/0/N round-trip · 18/18 new-feature assertions; zero app/prerequisite failures and zero host `[E]` lines).
- **Invariants**: the single `reschedule()` write point, the seven-gate logic, and the 0/0/N ICS round-trip all hold.

---

## v0.6.0 changelog (early adaptation of new host services · test build)

> ⚠️ **v0.6.0 is a test build / early-adaptation build.**
>
> v0.6.0 exists to adapt host services that upstream has **not shipped yet**.
> On the currently released host (desktop v0.1.0-rc.6) it **behaves exactly like
> v0.5.9** — no functional change at all, because every new capability falls back
> silently.
>
> **Stay on v0.5.9** unless you want to try it; v0.6.x may change at any time.
>
> The notice lives in four places, and `tools/version_gate.py` fails the build if
> they drift apart:
> 1. the About page banner inside the app (`bundle/main.splash`)
> 2. the store subtitle (`bundle/listing.json` → `subtitle`, prefix `【测试版】`)
> 3. the store description (`bundle/listing.json` → `description`)
> 4. the store release notes (`bundle/listing.json` → `release_notes`)

This release has one theme: **adapt the three host services upstream main added
after rc.6, before the host ships them.**

The released host is still **desktop v0.1.0-rc.6** (2026-10-11), while upstream
main (337 commits ahead) added three host services to script apps — **rc.6 has
none of them**:

| Service | Upstream location | Purpose |
| --- | --- | --- |
| `clipboard.write` | `crates/shell/src/app_clipboard.rs` | one-click copy of text |
| `settings.open` | `crates/shell/src/app_settings_link.rs` | jump to AI Providers settings |
| `window.fullscreen` | `crates/shell/src/app_fullscreen.rs` | window fullscreen |

⇒ The app adapts with a **"use it if present, fall back if not"** rule: on rc.6 the
behavior is identical to the old version, and a newer host gains the new
capabilities without needing another release.

### What users can see change

- **One-click ICS copy**: after pressing "↓ Export", if the host supports
  `clipboard.write`, the ICS text lands on the clipboard and the status bar says
  "已复制 N 个事件的 ICS 到剪贴板". The host requires a press inside the app's own
  window within the last 5 seconds (`ACTIVATION_SECONDS = 5.0`), and **exporting
  is itself a press**, so one click is enough.
- **The manual path always stays**: the text still lands in the input field first
  (visible in the middle of the page); one-click copy is only a bonus. If the host
  lacks the service, or the call is refused (press required / agent calls not
  allowed), the app falls back to the original "copy it and take it away" wording
  **and says why** — it never lets the user believe the copy succeeded.
- **A "configure model" entry when the model is unusable**: it appears in the AI
  rescheduling and AI scheduling panels only when the model is actually
  unavailable, and jumps straight to the host's AI Providers page. It is shown
  **only if the host was detected as supporting `settings.open`** — on rc.6 it
  never appears, instead of becoming a button that does nothing.

### Three hard rules (enforced by a new 15th static gate, `tools/host_compat_gate.py`)

1. **Never probe with `runtime.describe`** — the three services do **not** override
   `HostService::api_methods()` (empty vec by default), and `host_api::describe_name()`
   only consults the METHODS table and runtime features. Measured on the real host:
   `runtime.describe {method:"clipboard.write"}` → `supported=false`,
   `implemented=false`, `authorization="unavailable"`.
   ⇒ **The only reliable probe is "call it once and read the error"**: when the
   service family is not registered, the host answers immediately with
   `no service answers "<family>" on this device` — no hang, no timeout.
2. **Probe with deliberately invalid arguments** — otherwise the probe really
   takes effect:
   - `clipboard.write` is probed with `{text: "", probe: 1}` (one key too many, so
     argument validation rejects it).
     ⚠️⚠️ **Never pass an empty string or real text**: upstream's `clipboard.write`
     calls `cx.copy_to_clipboard(&text)` once validation passes, and the mobile
     host has **no press rule** (mobile lets it through unconditionally) ⇒ probing
     with an empty string would **erase the user's real clipboard**.
   - `settings.open` is probed with `{pane: "__probe__"}` (an unknown pane is
     rejected by `admit()` before the "open settings" branch is ever reached).
3. **Never declare `host_api` in the manifest** — rc.6 rejects it: measured
   `host_api requires host-api-v1`; adding `requires:["host-api-v1"]` then reports
   `app ... needs a host implementing app_policy.device_consent@1` (card-host has
   no such ABI).

The host's press rules (main): the desktop requires a press inside the app's own
window within the last 5 seconds, and **refuses agent-initiated calls**
(`may_prompt=false`). An in-app **button press satisfies this**; `clipboard.write`
and `settings.open` **do not consume** the press, so both work in the same click.

### Verification

| Check | Result |
| --- | --- |
| Static gates | **15/15 green** (14 existing + the new `host_compat_gate`) |
| `hub check bundle` | **PASSED**, no findings (2026-12-21) |
| `hub scan bundle` | 7 questions, answered in [`review/ANSWERS.md`](review/ANSWERS.md) |
| rc.6 fallback path | capability probe persisted `{"clipboard":2,"settings":2}`; export wording identical to v0.5.21 |
| About-page banner | confirmed rendered by reading the live view tree (3 lines at y=454/495/556) |
| App startup on card-host | 0 host `[E]` lines |

⚠️ The full end-to-end suite could not be re-run in this session: `tools/_env.sh`
looks for `card-host` only in sibling directories, while this machine keeps it under
the vendored `_toolchain/`. The `portability` gate forbids hardcoding that path, so
the correct fix is to pass `OCTO_CARD_HOST=…` — the suite was **not** re-run rather
than weakening a gate. The static gates and the live startup check above are what
was actually verified.

### Invariants

No capability or `network.hosts` additions (`storage` / `net` / `model` / `mail`
plus the same two Open-Meteo domains); the ICS round-trip still yields
"0 added / 0 rescheduled / N skipped"; calendar data stays on the device.

---

## v0.5.21 changelog (official-host verification and full fix chain)

This release has one theme: **upgrade "local regression is green" to "the app works on the official host."**
After the GOSIM second-round review of `a9d8649`, we ran the app end to end on the official **OctoSense 0.1.0-rc.6**
desktop host (a real 20M instruction budget, real `model.complete`, and real `mail.*` services) and fixed all
**nine classes of problems** found along the way. None of these defects is visible on the local `card-host`
(no instruction cap, no model, no mail service) — the same root cause behind the three points the judges deducted
(instruction budget / model schema / mail contract).

**Fix list (in discovery order, all reproduced and re-verified on rc.6)**:

1. **Instruction budget overrun (judging point ①)**: month refresh and post-import refresh exceeded the 20M pool, and event
   callbacks stopped silently. A "lookup short-circuit probe" identified the root cause as `cal_cells()` calling
   `ensure_month_cache()` on the first frame, which looked up both a per-day and a per-table entry. The two-layer fix:
   ① `month_cache_stub()` fills 42 empty cells during eval so the first frame draws placeholders, while the real build moves
   into `refresh_all()` (its own handler and its own pool); ② `month_cache_build()` indexes the three tables — days off and
   make-up workdays, festival names (with `festival_mode` priority and the `cn_holiday_shown` gate), and weather icons —
   **scanning each once per month** with zero lookups during per-day assembly. `[E]` across three boot eval epochs dropped from 3 to **0**.
2. **AI reschedule callback crash (missed under judging point ②)**: `ai_verify()` called `.to_f64()` on a number in the model
   output (rc.6's `parse_json` parses JSON integers as numbers), so "Ask the model for a plan" always crashed the callback.
   Fix: read the number directly. The scheduling schema's `pattern` field (unsupported in rc.6) had already been removed and stays removed.
3. **Crash on optional AI-scheduling fields**: the host-constructed `model.complete` result object **throws `property not found`
   on a missing key**, and the model really does omit optional fields (no reminder needed for "one hour" → no `reminder_minutes`).
   Fix: add `reminder_minutes` / `participants` / `location` to the schema `required` list so a missing field takes the clean
   `!r.is_ok` failure path instead of blowing up the callback; the prompt now includes location guidance.
4. **AI timeout**: `AI_TIMEOUT_SEC` 12s → 30s (Minimax rescheduling tasks measured 12–15s, so plans were misread as "no response").
5. **Mail contract (judging point ③)**: ① `mail.list` now first calls `mail.accounts` to get `r.data[0].id` (passing the account
   directly produced "There is no such account"); ② sender field renamed `from` → `sender`; ③ mail-list messages have no `date`
   field, so the app passes an empty string and falls back to parsing the subject.
6. **Mail-preview data safety**: `add_mail_preview()` previously pushed only mail events when `merged` was empty, while
   `confirm_import()` does `events = merged` (**full replacement**) — pressing **Write** wiped the event store down to that
   single item. Fix: copy the existing event store first, then append, matching ICS import merge semantics.
7. **Splash engine adaptation**: the regex engine does not support `\s` (only two occurrences in the codebase); `.exec()`
   capture groups are unavailable, so mail date/time parsing drops regex for `to_chars()` **code-point scanning** (the same
   primitive used by the ICS parser); `ok` is a reserved word and cannot be a variable name.
8. **Field completeness**: `reschedule()`'s reconstructed literal now writes all seven `d8*` fields (writepoint gate ④, no longer
   relying on `event_finish` to patch them later); `save_new()` adds `event_finish(ev)` (missing since v0.5.9, which made manual
   events invisible in month heat, dots, and "Recent events"); recurrence **original dates** are no longer counted twice by
   "exact + expanded."
9. **Engineering governance**: moved `ipart` / `pad2` definitions before `d8_*` (zero forward references during tree building);
   the About page and manifest share one version source (`version_gate` green); the `featflow.py` fixture accepts array-shaped tables;
   rc.6 logs now land in `.runtime/` (portability gate green); added `tools/run_e2e_rc6.sh` for official-host e2e.

**Verification results (all on real hosts)**:

| Host | Result |
| --- | --- |
| card-host full regression (`run_all.sh`, nine suites serial) | **9/9 PASS** (all 14 static gates green) |
| Official OctoSense 0.1.0-rc.6 desktop host e2e (`run_e2e_rc6.sh`) | **10/11**, `[E]` = **0** |
| rc.6 boot instruction budget (3 eval epochs including weather re-eval) | `[E]` = **0** |
| rc.6 AI scheduling (Minimax `model.complete`) | Draft → confirm → write all passing, including the formerly crashing case |
| rc.6 AI reschedule (conflict → ask the model) | Callback and seven gates work; gated plans build normally |
| rc.6 mail full chain (real Gmail account) | accounts → list → candidates → preview → write all passing |

> The single red in the rc.6 suite is "month turn did not stabilize": the official desktop host **redraws every frame** for cards
> with `animating=true`, so the fixture's "identical frame fingerprints for 0.3s" stability condition cannot hold in that
> environment (the same assertion passes on card-host). Month turning itself works — month, festival markers, weather icons,
> and make-up markers were all verified — so this is **not an app defect**.

**Invariants**: `reschedule()` remains the only write point, the seven-gate logic is byte-for-byte unchanged
(`test_ai_gates.py --sync` passes), the ICS round-trip still yields "0 added / 0 rescheduled / N skipped," all-day events still
skip automatic rescheduling, and the capability declarations (`storage` + two `net` domains + `model` + `mail`) have no additions.

---

## Competition information

**2026 GOSIM Agentic App Hackathon · Track: Applications**

| Item | Content |
| --- | --- |
| Team | **OMA** |
| Members | `mark-liuzh`, `ody-cai`、`AAAston` |
| App ID | `com.oma.octosense.calendar` |
| Version | `0.5.21` (**official-host verification and full fix chain**: instruction budget, AI contract, and mail contract fully resolved, with six additional classes fixed on the real host) |
| Form | OctoSense script application (Splash), a single `main.splash` plus static assets |
| Capabilities | `storage` + `net` (2 hosts: `api.open-meteo.com`, `geocoding-api.open-meteo.com`) + `model` + `mail` (**no** `location`) |
| Release baseline | GitHub Release [`v0.5.21`](https://github.com/mark-liuzh/OctoSense-Calendar-OMA/releases/tag/v0.5.21) (id `420521924`; tag = `v0.5.21` = `7267275`; 2026-10-22) · digest `17c9ac72…` |
| Admission check | **PASSED** — `hub check bundle --allow-unsigned --publisher-key OMA=46b11cc1…` → **PASSED**, no warnings (2026-10-22) |
| Verification | card-host full regression **9/9 PASS** (all 14 static gates green) · official OctoSense 0.1.0-rc.6 e2e **10/11** · host `[E]` **0** (including 3 boot eval epochs) · rc.6 AI scheduling / AI reschedule / mail full chain (real Gmail) all passing (2026-10-22) |
| Submitted issues | [#234 (v0.5.21)](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/234) · [#232 (v0.5.9)](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/232) · [#229 (v0.5.8)](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/229) · [#223 (v0.5.7)](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/223) · [#221 (v0.5.6)](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/221) · [#217 (v0.5.4)](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/217) · [#216 (v0.5.3)](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/216) · [#212 (v0.5.2)](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/212) · [#200 (v0.5.1)](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/200) · [#198 (v0.5.0)](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/198) · [#77 (v0.4.1)](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/77) · [#60 (v0.3.1)](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/60) · [#52 (v0.3.0)](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/52) |

### Current authoritative values: v0.6.2 (2026-12-28)

### Upstream host check (2026-12-28 — independent of the release version above)

> This section answers "did upstream ship a new host version, and do we need to adapt". It does **not** track this repository's own version number.

- **No new upstream release**: the latest desktop release and tag are still **desktop v0.1.0-rc.6** (2026-10-11).
- **Upstream main has moved**: the latest commit is `17e72c52` (2026-12-24), **384** commits ahead of rc.6.
- **Nothing to adapt anyway**: the three services we adapted (`clipboard.write` / `settings.open` / `window.fullscreen`) are **unchanged** in main — they still do not override `api_methods()` and still correspond to no `KNOWN_CAPABILITIES` entry. App Hub's `KNOWN_CAPABILITIES` is still the same 120 entries.
- Full evidence (including why `studio.image` and `chosen_files` do not apply) is in [AGENTS.md](AGENTS.md) under "上游宿主版本核查".

> ⚠️ **v0.6.x is a test build.**
>
> v0.6.x exists to adapt host services that upstream has **not shipped yet**. On the
> currently released host (desktop v0.1.0-rc.6) the new capabilities fall back silently;
> v0.6.2 additionally carries 9 security fixes, some of which change behaviour.
>
> **Stay on v0.5.9** unless you want to try it; v0.6.x may change at any time.
> The notice appears in four places (About page, store subtitle, store description,
> store release notes), and `tools/version_gate.py` fails the build if they drift apart.

> **Only this section** in this README holds current authoritative values. The digests and signatures in the other
> "historical record" sections are superseded and kept only for traceability; do not use them as a release baseline.

| Field | Value |
| --- | --- |
| Commit | `8b00d8400672558d677f51ca9440047b5e0c64df` (main, v0.6.2) |
| Tag | `v0.6.2` (pushed) |
| capabilities | `["storage", "net", "model", "mail"]` (**no** `location`) |
| network.hosts | `["api.open-meteo.com", "geocoding-api.open-meteo.com"]` |
| Verification | static gates **17/17** green (including the new `digest` and `security_fixes`) · official OctoSense 0.1.0-rc.6 e2e **10/11** (measured on v0.6.1) · host `[E]` **0** (2026-10-22) · each of v0.6.2's 9 security fixes has its own static check (`tools/test_security_fixes.py`, 21 PASS) · ⚠️ **this machine has no card-host, so v0.6.2 has not run the end-to-end flows** |
| Lossless round-trip | 0 added / 0 rescheduled / N skipped (still holds) |
| Bundle blake3 | `c707bf7bd987b4802e1667e98f883b608b09e840a323a3e5c210d50a3162e77e` (computed by `tools/digest_gate.py` with the upstream `digest_dir` semantics, cross-verified) |
| Publisher key id | none (v0.6.1 uses the GitHub-attested route; v0.5.21 and earlier used `OMA`) |
| Release | [`v0.6.2`](https://github.com/mark-liuzh/OctoSense-Calendar-OMA/releases/tag/v0.6.2) (**prerelease**, test build; 3 assets) |
| Release pack SHA256 | `fb47640f2849977e198adfa4f6f43c771abb01e92741da29a36832e5d9814429` (`app.bundle.pack.json` · 4,563,613 bytes; verified by download ✅, same as `release-receipt.json`) |
| Release asset verification | `hub publisher-unpack` → **PASSED, no findings**; `hub publisher-verify` → **PASSED**; the unpacked `main.splash` / `listing.json` are **byte-for-byte identical** to the repository's `bundle/` |
| Workflow run | [52293224169](https://github.com/mark-liuzh/OctoSense-Calendar-OMA/actions/runs/52293224169) (`success`) |
| Attested manifest | `octosense-app-manifest.json` (carries `integrity.github`: `tag` / `commit` / `repository` / `workflow`) plus `requires: ["publisher-github-v1"]` |
| Submitted issue | posted on [#234](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/234) (comment id `7899181176`; issue title and Version field updated to v0.6.1) |
| Publisher identity | **GitHub attestation (`publisher-github-v1` / ADR 0002)** — no publisher key since v0.6.1 |

**`hub check` has been run** (2026-12-28, with the official `hub` binary):

```
com.oma.octosense.calendar 0.6.2 — PASSED
  [warning] publisher-signature: unsigned: accountability rests on the hub alone
  grants: capabilities {"mail", "model", "net", "storage"},
          hosts {"api.open-meteo.com", "geocoding-api.open-meteo.com"},
          storage 16777216 bytes, agent none
```

Verification command:

```bash
hub check bundle --allow-unsigned --publisher-key OMA=46b11cc186e7a8ea8688c9d5a246caeaa27e6e0c8ba2986547d7511c0b872380
```

**Highlights of this release** (see the "v0.6.0 changelog" section below):

- **Early adaptation of three new host services** (`clipboard.write`, `settings.open`, `window.fullscreen`), each with a silent fallback when the host does not provide it.
- **One-click ICS copy**: the text still lands in the input field first (the manual path always works); the host copy is a bonus.
- **"Configure model" entry**: shown only when the host supports `settings.open` *and* the model is actually unavailable — never a dead button.
- **Three hard rules**, enforced by a new 15th static gate (`tools/host_compat_gate.py`): probe by calling and reading the error (never `runtime.describe`), probe with deliberately invalid arguments (so probing can never touch your clipboard), and never declare `host_api` in the manifest.
- **Invariants**: the single `reschedule()` write point, the seven-gate logic, the 0/0/N ICS round-trip, and the unchanged capability/network declarations all hold.

See [`docs/RELEASE-NOTES-v0.6.1.md`](docs/RELEASE-NOTES-v0.6.1.md) (v0.6.0 release notes) and the "v0.6.0 changelog" section below.

### v0.5.21 (historical record, **superseded**)

v0.5.8 (commit `a544150b`, App Hub [#229](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/229)):
AI-scheduling auto-gap fix and listing copy alignment. Digest `9a1f6a41…`, Release id `412195625`, and
`octosense-calendar-0.5.8-bundle.zip` are all superseded and kept only for traceability.
See [`docs/RELEASE-NOTES-v0.5.7.md`](docs/RELEASE-NOTES-v0.5.7.md) and the "v0.5.8 changelog" section above.

### v0.5.7 (historical record, **superseded**)

v0.5.7 (commit `e83d4a3`, App Hub [#223](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/223)):
review fixes, detail-panel interaction fixes, and e2e coverage for new features. Digest `cb0bb395…`, Release id `411899329`,
and `octosense-calendar-0.5.7-bundle.zip` are all superseded and kept only for traceability.
See [`docs/RELEASE-NOTES-v0.5.7.md`](docs/RELEASE-NOTES-v0.5.7.md) · [`docs/REGRESSION-v0.5.7.md`](docs/REGRESSION-v0.5.7.md).

### v0.5.4 (historical record, **superseded**)

v0.5.4 (commit `d1230d0`, App Hub [#217](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/217)):
model explainability (`keep_why`) and a configurable mail-read count. Digest `cc817864…`, Release id `410209599`,
and `octosense-calendar-0.5.4-bundle.zip` are all superseded and kept only for traceability.
See [`docs/REALHOST-CHECKLIST-v0.5.4.md`](docs/REALHOST-CHECKLIST-v0.5.4.md).

### v0.5.3 (historical record, **superseded**)

v0.5.3 (commit `3d1b20e`, App Hub [#216](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/216)):
filled the official guide's section 04 (App Card simulator), 05 (Mail context), and 07 (automatic rescan on triggers).
Bundle blake3 `605ecdc0d5bb7b0f…` · Release id 410056868.

### v0.5.2 (historical record, **superseded**)

| Field | Value |
| --- | --- |
| Commit | `57573c1` (branch `main`) |
| Tag | `v0.5.2` |
| capabilities | `["storage", "net", "model"]` |
| Bundle blake3 | `767ca5cf7cf06a63c552a771c78426f9aad02d1b4b5b2c1ce80a08ed308f1f19` |
| Release | [`v0.5.2`](https://github.com/mark-liuzh/OctoSense-Calendar-OMA/releases/tag/v0.5.2) (id 409535893) |
| Zip sha256 | `0432bb12d946f3fe1001c148fdb8ed707f8689f02a6eb7a018dd18ae2c5b4f86` |
| Submitted issue | [#212](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/212) |

**Highlights of this release**:

- **Unknown properties are no longer dropped**. Properties this app does not use — `VALARM` / `ATTENDEE` / `CATEGORIES` /
  `GEO` / `X-*` and others — are **kept verbatim on import** and **written back unchanged on export**, and the import panel
  reports which types came in. Container properties (`BEGIN:VALARM`…`END:VALARM`) keep their wrappers, so the export remains
  **valid ICS** and other calendar software can read it.
- **Rescheduling now increments `SEQUENCE` and refreshes the timestamp**. Previously the sequence passed through unchanged,
  so any standard calendar client would treat a reschedule as "never modified" under RFC 5545 §3.8.7.4 and **silently discard**
  the user's change.
- **All-day events no longer produce a "doomed" suggestion**. Previously the app suggested "move to 09:00–21:00 that day";
  pressing Accept returned silently with no UI response, like a broken button.
- **Holiday data narrowed to 2025 and 2026**. The earlier 2027–2055 data came from a generator that **failed its own check**
  (it contained impossible dates such as "Mid-Autumn 2042-08-30"), so it was removed entirely — explicit no-data beats a wrong
  guess that makes someone miss work.
- **Test infrastructure makes regression results trustworthy again**. In two cross-platform test reports, "a dozen reds" all
  traced back to one root cause amplified into a string of false FAILs, with no way to tell real app failures from harness noise.
  This release makes driver steps abort on a prerequisite failure and splits the summary into "app/assertion failures (valid
  conclusion)" and "prerequisite/fixture failures (no app conclusion)."

⚠️ **Limitations still present in this release** (see "Known limitations" above):
weather and city selection fail on Windows — that is **a host network-layer defect, not an app bug**.
The fix belongs to the platform repository and the app cannot work around it.

See [`docs/RELEASE-NOTES-v0.5.2.md`](docs/RELEASE-NOTES-v0.5.2.md) ·
regression record [`docs/regression-status-2026-10-11.md`](docs/regression-status-2026-10-11.md).

### v0.5.1 (historical record, **superseded**)

> ⚠️ Every digest and signature in this section is **superseded**; see "Current authoritative values" above.

| Field | Value |
| --- | --- |
| Commit | `d47e64d` (tag = `main`) |
| Tag | `v0.5.1` |
| Bundle blake3 | `2d87d36d80d7e1886ff83f3bd9e2047d6352f15db5067bc835bb5ebf4ba352c0` |
| Signature (Ed25519) | `12146f93c520a587c162467ab201e6e310bbdac8ccc390855aae77aab8f0cd1d` |
| Release | [`v0.5.1`](https://github.com/mark-liuzh/OctoSense-Calendar-OMA/releases/tag/v0.5.1) (id 409003607) |
| Zip | 2,648,361 bytes · sha256 `63eeb48b…` |

### v0.5.0 (historical record, **superseded**)

> ⚠️ Every digest and signature in this section is **superseded**; see "Current authoritative values" above.

| Field | Value |
| --- | --- |
| Commit | `7e6fd1ac5bda1493d43f4cb52ce734dfc219d46b` (branch `v0.5.0-dev`, fast-forward merged into `main`) |
| Tag | `v0.5.0` |
| Bundle blake3 | `05c9de8b2fdd7b39420ce9ae6a5d0d14b39c21d19f779434360d3d308fef3215` |
| Signature (Ed25519) | `b64125073e2d5af670dc42ef614a3ff5…` |
| Publisher key id | `OMA` (the same key used since v0.4.1) |
| capabilities | `["storage", "net", "model"]` |
| network.hosts | `["api.open-meteo.com"]` |
| Release | [`v0.5.0`](https://github.com/mark-liuzh/OctoSense-Calendar-OMA/releases/tag/v0.5.0) (id 408621775) |
| Zip | `octosense-calendar-0.5.0.zip` · 2,135,365 bytes (22 files) |
| Zip sha256 | `e860406848bae6b2b6b61419442244a08181a1f860c51369ccf5a9735d535548` |

**Five-point consistency check** (v0.4.1 needed three reworks over a digest mismatch, so each point was verified):
① repository `v0.5.0:bundle/manifest.json` ② workspace `bundle/`
③ the unpacked zip downloaded from the GitHub Release ④ `hub check` on that unpacked copy → **PASSED**
⑤ local and remote zip sha256 match. The digests and signatures in ①②③ are identical.

**The `model.complete` success path has been verified on a real host since v0.5.21** (2026-10-21, official OctoSense
0.1.0-rc.6 desktop host + Minimax `MiniMax-M3.1-Flash`): AI scheduling — "natural-language input → draft →
confirm → write to the event store" — passes end to end; AI reschedule — "ask the model → seven gates → gated plan builds
normally" — passes end to end. The parts that could only be checked locally (the seven-gate logic) remain as a permanent gate
(`tools/test_ai_gates.py`, 38 cases; `--sync` compares 13 rejection reasons verbatim with `ai_verify` so the fixture cannot
drift into a false green).

### v0.4.1 (historical record, **superseded**)

> ⚠️ The digest `eb64816c…` in this section is **superseded**; see "Current authoritative values" above.
> This section preserves the rework record: the digest in the manifest once disagreed with the actual bundle bytes,
> and only "computing each point and running `hub check` on the unpacked copy" found it.
> See [`docs/RELEASE-NOTES-v0.4.1.md`](docs/RELEASE-NOTES-v0.4.1.md) for the point-by-point conclusion.

**Revision chain**:

| Version | Commit | bundle_blake3 | Signature | Notes |
| --- | --- | --- | --- | --- |
| Original issue #77 description | `5621ab9…` | `71f671f5…` | `07ce03fd…` | Submitted 2026-10-04, expired |
| First correction comment (deleted) | `f4e59973…` | `cfcf3b9e…` | `59d4b56a…` | **Ghost value** — never matched the actual git HEAD bundle |
| Second correction (18:35) | `c0d4964…` | `25283a80…` | `12b8d226…` | Expired after `listing.json` screenshots changed at 20:48 |
| **v0.4.1 authoritative at the time** (2026-10-06 20:48, **superseded by v0.5.1**) | **`a0c9594…`** | **`eb64816c…`** | **`a1eff36a…`** | Matched the actual git HEAD bundle blake3 at the time; local hub check **PASSED** |

**Why the earlier values were wrong**: `cfcf3b9e…` was a "ghost value" that mark-liuzh put into the manifest by hand in commit
`8100baf`; it never matched real bundle bytes. `25283a80…` was valid at the 18:35 second re-release, but the 20:11 commit
`73d1854` changed the store screenshot list in `listing.json` from seven images to six narrative images plus one easter egg
(hitting the eight-screenshot cap and dropping 08/09/11 as redundant), which changed the bundle bytes and required a re-sign to
`eb64816c…`. The release baseline therefore moved to `a0c9594`.

**v0.4.1 authoritative values at the time** (digest `eb64816c…`, since superseded by v0.5.1):

| Field | Value |
| --- | --- |
| Commit | `a0c9594752830d583f9cd532f5e79f43b313a51e` |
| Tag | `v0.4.1` + `v0.4.1-r3` (same commit) |
| Bundle blake3 | `eb64816c9b9407395fadd33712d2625be53baba030b0ae301d32ca45a69f073a` |
| Signature (Ed25519) | `a1eff36a89102a336a5aa8fec565901a96739859eed0af8e08f9686c0da1af6bd5df1449a5d542274e36259a97c7f79a9304a81b3e8d35d71cd844a7b5a4370f` |
| Publisher key id | `OMA` |
| Release | [`v0.4.1-r3`](https://github.com/mark-liuzh/OctoSense-Calendar-OMA/releases/tag/v0.4.1-r3) (id 404703213) |
| Zip size | 2,129,680 bytes |
| Zip sha256 | `7849c9bfd42c0535af86410bca0bb3da8bb6439e86a80832d3d4168d0e3a7d13` |

**Route A completed (third re-release, 2026-10-06 20:48)**:

1. ✅ Deleted old GitHub Release 402947280 (old zip 2,563,449 bytes / digest `cfcf3b9e…`)
2. ✅ Deleted the second re-release, Release 404586535 (old zip 2,129,679 bytes / digest `25283a80…`)
3. ✅ Force-updated tag `v0.4.1` to `a0c9594`; created `v0.4.1-r3` pointing at the same commit (GitHub Releases cannot reuse an existing tag)
4. ✅ Created GitHub Release 404703213 and uploaded the r3 zip (2,129,680 bytes + sha256, verified against the download)
5. ✅ The zip in Release 404703213 is the authoritative v0.4.1 artifact (2,129,680 bytes + sha256, verified against the download)
6. ✅ Updated issue #77's digest / signature / commit to r3
7. ✅ Added the third-re-release comment to issue #77 (id [`6016799102`](https://github.com/OctoSense-org/OctoSense-App-Hub/issues/77#issuecomment-6016799102)), recording `25283a80…` → `eb64816c…`

**Download and verification**:

- GitHub Release (r3, the authoritative v0.4.1 artifact): https://github.com/mark-liuzh/OctoSense-Calendar-OMA/releases/tag/v0.4.1-r3
- Git commit: https://github.com/mark-liuzh/OctoSense-Calendar-OMA/commit/a0c9594752830d583f9cd532f5e79f43b313a51e
- SHA256 check: `7849c9bfd42c0535af86410bca0bb3da8bb6439e86a80832d3d4168d0e3a7d13` ✅ (verified against the download on 2026-10-06)

**Hub check status**:

```sh
hub check bundle --allow-unsigned --publisher-key OMA=46b11cc186e7a8ea8688c9d5a246caeaa27e6e0c8ba2986547d7511c0b872380
```

→ **PASSED**.

For the full comparison and historical context, see the "⚠️ Admission check" section of
[`docs/RELEASE-NOTES-v0.4.1.md`](docs/RELEASE-NOTES-v0.4.1.md).

## Acknowledgements

Thanks to everyone who supported this project. This list is manually maintained by the project maintainers and covers both code and non-code contributions; it is not derived from Git commit statistics.

| Contributor | Contribution Type | Details                             | Profile / Link                  | Notes                                                          |
| :---------- | :---------------- | :---------------------------------- | :------------------------------ | :------------------------------------------------------------ |
| ody-cai     | Code | Core feature development, bug fixes | <https://github.com/ody-cai>    | — |
| mark-liuzh  | Documentation | Core feature development, bug fixes | <https://github.com/mark-liuzh> | — |
| AAAston     | Maintenance | README, usage guide, and tutorials  | <https://github.com/AAAston>    | Submitted updates under the ody-cai account during the project |

Note: AAAston is a special case — updates were committed through the ody-cai account during the project.

