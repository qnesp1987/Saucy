#!/usr/bin/env python3
"""Fail when the GATE-before-tournament model no longer matches the source."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUNNER = ROOT / "Saucy/Core/GoldSaucerGateRunner.cs"
TOURNAMENT = ROOT / "Saucy/Core/GoldSaucerGateRunner.Tournament.cs"
TIMELINE = ROOT / "Saucy/Core/GoldSaucerGateTimeline.cs"
SIGNUP = ROOT / "Saucy/TripleTriad/Automation/TriadOpenTournament.cs"
CFG = Path(__file__).with_name("GateBeforeTournament.cfg")

DECISION = """
        var isGateOpen = slot != handledSlot && IsSupported(open.Type) &&
                         (liveGate == Module.GateType.None || liveGate == open.Type) &&
                         seconds - slot < open.EntrySeconds - EntryCloseMarginSeconds;
        // Sign-up stays open about 28 minutes, so an open GATE no longer gets skipped for the tournament.
        var isGateFirst = isGateOpen && TriadOpenTournament.SecondsToSignUpEnd(seconds) > slot + open.EntrySeconds - seconds + GateBeforeTournamentSeconds;
        if (SecondsToTournament() == 0 && !isGateFirst)
"""

SECONDS_TO_TOURNAMENT = """
        return !tournamentsOnly && !C.GoldSaucerGates.JoinOpenTournaments ? long.MaxValue
            : TriadOpenTournament.IsSignUpOpen(seconds) && !HasPlayedTournament(TriadOpenTournament.GetSlot(seconds)) ? 0
            : TriadOpenTournament.SecondsToNextSlot(seconds);
"""

ENTRY = """
        var entry = kind switch
        {
            2 => 480,
            3 or 4 => 120,
            _ => 600
        };
"""


def const_int(text: str, name: str) -> int:
    match = re.search(rf"\b{name}\s*=\s*(-?\d+)", text)
    if match is None:
        raise SystemExit(f"missing constant {name}")
    return int(match.group(1))


def need(text: str, snippet: str, why: str) -> None:
    if snippet not in text:
        raise SystemExit(why)


def main() -> None:
    runner = RUNNER.read_text()
    tournament = TOURNAMENT.read_text()
    timeline = TIMELINE.read_text()
    signup = SIGNUP.read_text()
    cfg = CFG.read_text()

    need(
        runner,
        DECISION,
        "TickWaiting no longer keeps an open GATE ahead of the tournament. "
        "The check `&& !isGateFirst` or the isGateFirst comparison changed, "
        "so a due tournament can skip a GATE the ten-minute rule still allows.",
    )
    need(
        tournament,
        SECONDS_TO_TOURNAMENT,
        "SecondsToTournament() changed. A due tournament is no longer "
        "'sign-up is open and this slot has not been played'.",
    )
    need(
        timeline,
        ENTRY,
        "GoldSaucerGateTimeline.Predict entry lengths are no longer 480, 120, and 600.",
    )
    need(
        signup,
        "public static long SecondsToSignUpEnd(long now) => GetSlot(now) + SignUpSeconds - SignUpMarginSeconds - now;",
        "SecondsToSignUpEnd no longer ends SignUpMarginSeconds before SignUpSeconds.",
    )

    margin = const_int(runner, "EntryCloseMarginSeconds")
    walk = const_int(runner, "GateBeforeTournamentSeconds")
    gate_slot = const_int(timeline, "SlotSeconds")
    first = const_int(signup, "FirstSlotSeconds")
    tour_slot = const_int(signup, "SlotSeconds")
    sign_up = const_int(signup, "SignUpSeconds")
    sign_margin = const_int(signup, "SignUpMarginSeconds")
    open_for = sign_up - sign_margin

    if first % gate_slot != 0 or tour_slot % gate_slot != 0:
        raise SystemExit(
            "A tournament slot no longer starts on a GATE slot boundary, "
            "so the one-hour clock in the model does not match the game."
        )
    if margin != 30 or walk != 600 or gate_slot != 1200 or open_for != 1680 or tour_slot != 7200:
        raise SystemExit(
            "Timing constants drifted from the model "
            f"(margin={margin}, walk={walk}, gate_slot={gate_slot}, "
            f"sign-up open={open_for}, tournament slot={tour_slot})."
        )

    for name, value in {
        "SlotSeconds": gate_slot,
        "EntryCloseMargin": margin,
        "WalkBack": walk,
        "SignUpOpen": open_for,
        "Cycle": tour_slot,
    }.items():
        if not re.search(rf"{name}\s*=\s*{value}\b", cfg):
            raise SystemExit(f"GateBeforeTournament.cfg {name} is not {value}.")
    if not re.search(r"Entries\s*=\s*\{120,\s*480,\s*600\}", cfg):
        raise SystemExit("GateBeforeTournament.cfg Entries is not {120, 480, 600}.")

    print("pin ok: TickWaiting still matches GateBeforeTournament at the recorded commit")


if __name__ == "__main__":
    main()
