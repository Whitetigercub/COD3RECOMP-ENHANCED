# Phase 3G.5 checkpoint feasibility

The tests use the stock Laison and Falaise archives and the preserved
Phase 3G executable. The renderer is unchanged and the experiment is off.

## Native asset comparison

All 26 inspected Panzergrenadier mesh resources in each alternative
match Chambois on vertex declarations, primitive topology, bone-palette
entries and referenced material names, in addition to the prior geometry
and ordered rig signatures. This is static archive evidence. The checks
do not establish identical resolved materials, shader inputs, native
death ownership or host draw attribution. The existing Chambois mission
gate still applies.

## Observation procedure

Use observe.py on the QA branch with a stock game directory and the
preserved Phase 3G executable. Each capture starts in its own session
folder. Use the native pause menu and save confirmation, then quit.
For a cold replay, use --continue-from with the saved session's private
saves directory, --pad '5:start 8:a 30:down 33:a 39:a', and a new session
directory. Continue mode omits the spmap command. Check the mission and
player entry position, then compare the census by actor target name,
complete asset slots and weapon attachment. An options file is not a
campaign checkpoint and a fresh mission start is not a cold resume.

The first capture on each map reached the save and storage menus without
writing a campaign container. The retry completed the storage flow and
tested the save confirmation with separate inputs.

## Visual conditions

Laison has an open road but the first river-bank actors remain distant.
Smoke, explosions and occasional capture artifacts affect inspection.
Falaise's night convoy and scripted advance make the initial approach
darker and more restrictive. Neither opening provides a clean
close-range target and matched control by itself.

## Outcome

Both maps reached the save dialog on two fresh runs. Neither produced
COD3_SaveSPV1.0 in the isolated save directory. Only options-sp.bin was
present. There was no campaign container to carry into a cold process,
so no checkpoint persistence or across-reload outfit claim is made.
This is a failure of the tested opening route and save procedure.
It does not establish that later checkpoints cannot be saved.

Laison still reproduced the named river-bank roles in fresh runs, but
body, head, gear and helmet combinations varied. Falaise again had the
darker convoy approach and did not provide a verified persisted checkpoint.
The integration planning gate remains closed for both. The next useful
test is to reach an independently confirmed later native checkpoint
before repeating the save and cold-Continue comparison.
