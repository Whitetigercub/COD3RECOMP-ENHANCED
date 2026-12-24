# <img src="cod3recomplogo3.png" alt="COD3RECOMP-ENHANCED logo" width="600">

## CALL OF DUTY 3, ENHANCED FOR PC

**A campaign-focused Call of Duty 3 experience with improved controls, extra options, and BRUTAL COD3.**

The game itself is **NOT INCLUDED**. You need your own Xbox 360 copy of Call of Duty 3.

This project builds on [CoD3Recomp](https://github.com/hovg-N8/CoD3Recomp), with additional improvements and features maintained in this fork.

## What's included

### BRUTAL COD3

**Make the battlefield nastier.** BRUTAL COD3 adds enemy dismemberment and character blood decals to the campaign.

Dismemberment can remove enemy heads, arms, and legs. Character blood decals add visible bullet wounds to supported enemies.

Currently supported campaign missions:

| Mission | Dismemberment |
| --- | --- |
| Chambois | Yes |
| Laison | Yes |
| Black Bess | Yes |
| The Mace | Yes |
| The Falaise Road | Yes |
| The Forest | Yes |
| Crossroads | Yes |

Dismemberment and Character Blood Decals are separate options under **F11 → Gameplay → Blood & Gore**. Both are off by default.

**Current limitations:** Dismemberment is currently available for a specific group of German soldiers on the seven missions listed above. Other enemy types and missions are not supported yet. Only one dismembered corpse is supported at a time.

### Blood & Gore customization

Choose how bloody the campaign gets through **F11 → Gameplay → Blood & Gore**.

| Preset | What to expect |
| --- | --- |
| Minimal | Less blood and shorter-lasting stains |
| Normal | A balanced amount of blood |
| Enhanced | More blood, denser effects, longer-lasting stains |
| Brutal | Maximum blood and long-lasting stains |

You can also customize bloodstain appearance and choose between Classic and Experimental Directional blood spray. Manual settings are available if you want to tune things yourself.

### Gameplay improvements

**More control over movement:** Choose Normal, Fast, or Faster campaign walking speed.

**Improved sprint stamina:** An optional setting lets you sprint for longer and recover stamina faster.

**Less camera flinch:** Reduce camera movement caused by taking damage without changing normal camera behavior.

**M1 Garand partial reload:** Reload when you still have rounds left, instead of always replacing the full clip.

### Controls and menus

Mouse support lets you point at and select menu options directly. Keyboard and mouse prompts are included, and several broken menu actions have been fixed.

Other fixes include the Forest bomb-fuse interaction when using Direct Mouse Aim, the Restart Checkpoint confirmation, and a proper Quit Game confirmation from the main menu. Press Enter first if you're still on the initial PRESS ENTER screen.

### Make Soldiers More Jolly

Optional Santa hats for supported soldiers in single-player and multiplayer. Toggle them through F11. Off by default.

*Increases festive spirit. Does not improve morale.*

## Multiplayer and co-op

This fork also includes the upstream project's experimental two-player campaign co-op and multiplayer improvements. These features come from CoD3Recomp, not original additions by this fork. Local co-op has been tested, but online play between separate PCs and the full campaign co-op experience have not been fully verified.

## Known issues

The menu sensitivity sliders may continue changing after a single click. This is still being worked on.

BRUTAL COD3 support is limited to the missions and enemy type listed above. More compatibility and additional gore features are planned, but are not available yet.

## What's next

A single-player Wave Defense mode is planned. The goal is to fight through increasingly difficult waves of enemies using the campaign's existing world and combat systems.

Further BRUTAL COD3 updates may expand enemy and mission support and add more dismemberment and blood effects.

## Credits

This project builds on the work of [FrankHUN88453/CoD3Recomp](https://github.com/FrankHUN88453/CoD3Recomp) and [hovg-N8/CoD3Recomp](https://github.com/hovg-N8/CoD3Recomp). They created the original recompilation project and upstream improvements. Those contributions remain theirs.

COD3RECOMP-ENHANCED is maintained separately with its own campaign-focused changes.

The project was developed with assistance from Codex and playtested by the maintainer. Original game assets are not included. You must provide your own game files.

---

**This is an experimental project, not a finished or bug-free release.** The aim is to make Call of Duty 3 more enjoyable on PC while keeping players informed about what works and what still needs work.

For development history and technical documentation, see [docs/README-FORMAL-BACKUP.md](docs/README-FORMAL-BACKUP.md).
