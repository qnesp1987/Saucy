---- MODULE GateBeforeTournament ----
\* One waiting tick of GoldSaucerGateRunner.TickWaiting.
\* Saucy/Core/GoldSaucerGateRunner.cs chooses a GATE or the Open Tournament.
\* The clock is an offset, in seconds, into one tournament slot. That matches
\* absolute time because TriadOpenTournament.FirstSlotSeconds and the tournament
\* slot length are both multiples of GoldSaucerGateTimeline.SlotSeconds, so a
\* tournament slot always starts on a GATE slot boundary.

EXTENDS Integers

CONSTANTS SlotSeconds, EntryCloseMargin, WalkBack, SignUpOpen, Entries, Cycle

VARIABLE now

Bool == {TRUE, FALSE}

elapsed(t) == t % SlotSeconds
gateSlot(t) == t - elapsed(t)
signUpLeft(t) == SignUpOpen - t

\* seconds - slot < EntrySeconds - EntryCloseMarginSeconds, plus the flags
\* TickWaiting folds into isGateOpen.
enterable(t, entry, handled, supported, liveMatches) ==
    /\ ~handled
    /\ supported
    /\ liveMatches
    /\ elapsed(t) < entry - EntryCloseMargin

\* isGateFirst in TickWaiting, including the elapsed term the source writes.
codeFirst(t, entry, handled, supported, liveMatches) ==
    /\ enterable(t, entry, handled, supported, liveMatches)
    /\ signUpLeft(t) > (entry - elapsed(t)) + WalkBack

\* The same rule with the elapsed term cancelled: sign-up must still be open
\* when this slot's posted entry window has been over for WalkBack seconds.
promiseFirst(t, entry, handled, supported, liveMatches) ==
    /\ enterable(t, entry, handled, supported, liveMatches)
    /\ SignUpOpen > gateSlot(t) + entry + WalkBack

\* SecondsToTournament() = 0. tournamentsOnly skips the JoinOpenTournaments
\* setting; otherwise both that setting and "not already played" are required.
tournamentDue(t, tournamentsOnly, joinOpen, alreadyPlayed) ==
    /\ tournamentsOnly \/ joinOpen
    /\ signUpLeft(t) > 0
    /\ ~alreadyPlayed

\* Source order: stop, then tournament when it is due and the GATE is not first,
\* then the GATE when it is still enterable, otherwise stay between events.
choice(t, entry, stop, handled, supported, liveMatches, tournamentsOnly, joinOpen, alreadyPlayed) ==
    IF stop THEN "stopped"
    ELSE IF tournamentDue(t, tournamentsOnly, joinOpen, alreadyPlayed)
            /\ ~codeFirst(t, entry, handled, supported, liveMatches)
         THEN "tournament"
    ELSE IF enterable(t, entry, handled, supported, liveMatches)
         THEN "gate"
    ELSE "waiting"

expected(t, entry, stop, handled, supported, liveMatches, tournamentsOnly, joinOpen, alreadyPlayed) ==
    IF stop THEN "stopped"
    ELSE IF tournamentDue(t, tournamentsOnly, joinOpen, alreadyPlayed)
            /\ ~promiseFirst(t, entry, handled, supported, liveMatches)
         THEN "tournament"
    ELSE IF enterable(t, entry, handled, supported, liveMatches)
         THEN "gate"
    ELSE "waiting"

FlagsMatch(t) ==
    \A entry \in Entries :
        \A stop \in Bool :
            \A handled \in Bool :
                \A supported \in Bool :
                    \A liveMatches \in Bool :
                        \A tournamentsOnly \in Bool :
                            \A joinOpen \in Bool :
                                \A alreadyPlayed \in Bool :
                                    /\ codeFirst(t, entry, handled, supported, liveMatches)
                                       <=> promiseFirst(t, entry, handled, supported, liveMatches)
                                    /\ choice(t, entry, stop, handled, supported, liveMatches,
                                              tournamentsOnly, joinOpen, alreadyPlayed)
                                       = expected(t, entry, stop, handled, supported, liveMatches,
                                                  tournamentsOnly, joinOpen, alreadyPlayed)

Init == now = 0
Tick == now < Cycle - 1 /\ now' = now + 1
Rest == now = Cycle - 1 /\ UNCHANGED now
Next == Tick \/ Rest
Spec == Init /\ [][Next]_now

FormulaAndChoice == FlagsMatch(now)
====
