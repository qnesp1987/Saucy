---
name: verify-gate-before-tournament
description: >-
  Prove that a waiting GATE runner goes to an open GATE instead of the Open
  Tournament when sign-up still outlasts that GATE's entry window by ten
  minutes. Use when editing GoldSaucerGateRunner.TickWaiting, SecondsToTournament,
  TriadOpenTournament sign-up timing, or GoldSaucerGateTimeline entry lengths.
---

# GATE before the Open Tournament

A waiting runner goes to an open GATE instead of the Open Tournament when tournament sign-up stays open until that GATE's posted entry window has been over for ten minutes. The harm is a missed GATE: sign-up stays open for about 28 minutes, and the old tick always left for the tournament the moment sign-up was due.

## Coverage

Checked against commit `349c8836e8930626924489b435db7d7a9a21d159`. Move this commit forward only after the pin and the model both describe the code at the new commit.

| Code | What the check uses |
| --- | --- |
| `GoldSaucerGateRunner.TickWaiting` | Stop, then tournament, then GATE. One tick, in that order. |
| `EntryCloseMarginSeconds`, `GateBeforeTournamentSeconds` | 30 seconds, and 600 seconds of play plus the walk back. |
| `GoldSaucerGateRunner.SecondsToTournament` | Due only when sign-up is open and this slot has not been played. `tournamentsOnly` does not consult `JoinOpenTournaments`. |
| `TriadOpenTournament.SecondsToSignUpEnd` | Sign-up ends `SignUpMarginSeconds` before `SignUpSeconds`. |
| `GoldSaucerGateTimeline.SlotSeconds` and `Predict` entry lengths | 1200 second slots. Entry lasts 480, 120, or 600 seconds. |

## Run

From the repository root:

```sh
python3 .cursor/skills/verify-gate-before-tournament/pin.py
```

Exit 0 means those lines still match the model. Then read `GateBeforeTournament.tla` with `/statechart`. The config and the plain-English view sit beside the spec. A pass is `FormulaAndChoice` holding for every second of one tournament slot.

The recorded check used TLA+ tools 1.8.0 (TLC 2026.12.16). It visits 7200 states, one per second, and finishes in a few seconds. That count is past the chart budget, so a pass writes a report and no picture.

## What a failure means

The pin exits because a covered line changed. That is drift until you re-read the tick. Treat it as the player-facing bug when the message says the `!isGateFirst` guard or the ten-minute comparison is gone: a due tournament can skip a GATE again. Do not edit the model to make a removed guard pass.

`/statechart` exits because `FormulaAndChoice` broke while the pin still matches. That is a bug in the tick the model transcribes. The counterexample is one second in the tournament slot, one entry length, and the flags in the invariant. Say it as: stop or not, GATE enterable or not, tournament due or not, and whether the tick leaves for the GATE, the tournament, or neither. Do not weaken `FormulaAndChoice`. Replay that second against `TickWaiting` before calling the model wrong. If the source does not take that branch, the model has drifted; fix the model and leave the source.

## Scope

The check is one 7200 second tournament slot, which is every offset the schedules can produce. At each second it tries every entry length the timeline can roll (120, 480, and 600 seconds) and every combination of:

- `StopAfterCurrent`
- this GATE slot already handled
- `IsSupported`
- the live GATE absent or the same type
- `tournamentsOnly`
- `JoinOpenTournaments`
- this tournament slot already played

`codeFirst` is the source comparison, elapsed included. `promiseFirst` is the cancelled form: sign-up is still open `WalkBack` seconds after the slot's entry window. They must agree, and the tick must follow the promise.

Left out: travel, joining, play, the bell, and between-GATE activities. A tick that stays waiting can still do those later. Also left out: which `Predict` kind a real slot rolls, because every entry length is tried at every second, and the per-character tournament memory, which is only the boolean "already played".

## Keeping it true

After an intended change to the covered lines, update the pin snippets and the constants in `GateBeforeTournament.cfg` so they quote the new source, rerun the pin and `/statechart`, and only then replace the commit above. A pass at an older commit says nothing about the edited tick.
