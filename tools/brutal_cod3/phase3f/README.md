# Phase 3F private integration checkpoint

This directory contains the authored source and the generation and launch scripts for the corrected Phase 3F private build. The experiment is disabled by default. The existing phase3a-control.txt sequence commands enable and disable it. The safety stop returns the selected corpse to stock.

Stage these four source files in work/phase3f beside the existing private work/phase3e6 capture sources and original build objects. From that workspace run python -B work/phase3f/prepare.py, then run its generated compile.cmd from the existing CMake build directory. The private runner needs the existing campaign harness, locally staged archives, and the host geometry payload. It verifies the input hashes and restores the private archive on exit. Generated recompiler sources, executables, game assets, and captures stay private.
