⚠️ Note: This patch is 100% vibecoded ⚠️

# JoJo's Bizarre Adventure - QOL improvements patch

A quality-of-life patch for **JoJo's Bizarre Adventure on the Dreamcast**
(T1206N). It is only about **Heritage for the Future** (HFTF), the second game
on the disc; JoJo's Venture is left as it is. The patch boots straight into
HFTF, adds VGA support, lowers input lag, unlocks all characters, makes button
mapping flexible (extra buttons, USB keyboard) and reachable from the
character select screen, and removes menu friction. Tested in the Deecy
emulator and partly on a real PAL Dreamcast (ODE, RGB to a CRT).

Current version: **v26**

## Changes

### Boot and menus
- The disc boots straight into **Heritage for the Future**: no CAPCOM logo, no
  game choice. The VMU auto-load still runs. HFTF's own intro still plays;
  START skips it.
- The HFTF mode menu is **ARCADE, VERSUS, TRAINING, OPTION, MEMORY CARD**.
  OPTION and MEMORY CARD return to HFTF. ALESSY mode and EXIT are removed.
- **All characters are unlocked**, as with a 100% save (the hidden page on the
  character select screen).

### OPTION
- Values that differ from the default are shown in **red** (AUDIO excluded).
- The **MODE SELECT** question (NORMAL / AUTO) after character select is never
  asked: ARCADE and VERSUS always play NORMAL. The EASY MODE row that controls
  it is hidden, and the cursor skips it.
- VIBRATION is removed (from OPTION and from the pause menu).

### Pause menu
- ATTACK LIST is removed.
- SCREEN ADJUST is replaced by **CHARACTER SELECT** (back to character select,
  in ARCADE, VERSUS and TRAINING).

### Button config
- CHOUHATSU is renamed **TAUNT**.
- **Extra buttons**: **C, Z and D** on a pad, **L, R and D** on an arcade
  stick. They start unassigned and are assigned in BUTTON CONFIG. If the
  action you give a button was on another button, the two swap. This is meant
  for USB adapters that send these buttons (for example L1 / R1 / Select of a
  modern pad).
- To clear a row, hold **RIGHT** for about 1 second.
- On the **character select** screen, hold **START** for 1 second to open
  BUTTON CONFIG (a line on the screen says so). Press START to go back.
- The left analog stick works as the d-pad (the d-pad wins when both are
  used).
- The game does not save on its own: use MEMORY CARD → SAVE to keep your
  settings.

### Character select
- The colour follows the **action** assigned to the button you press, not the
  physical button: L = colour 1, M = 2, H = 3, STAND = 4, TAUNT = the old
  START colour, L+M+H = like L.
- **START no longer confirms**: only L, M, H, STAND or TAUNT pick a character,
  so holding START for BUTTON CONFIG is safe.

### VERSUS
- The handicap screen is skipped; both players get the neutral handicap.

### USB keyboard (hitbox style)
A keyboard can be used as a controller, like a hitbox. It needs a Dreamcast
keyboard, or a USB keyboard on an adapter that presents itself to the console
as a Dreamcast keyboard. It works on either port, for one or both players, and
you can swap between a pad and a keyboard at any time. **Untested on real
hardware**: the emulator used cannot attach a keyboard, so this part was only
tested in an SH-4 simulator.
- Default layout:

  | Action | Key | Action | Key |
  |---|---|---|---|
  | L.ATTACK | U | STAND | J |
  | M.ATTACK | I | TAUNT | K |
  | H.ATTACK | O | L+M+H | L |
  | UP | W | DOWN | S |
  | LEFT | A | RIGHT | D |

  The arrow keys also work as directions as long as they are not assigned.
- Opposite directions are cleaned up (SOCD): LEFT+RIGHT = neutral, UP+DOWN =
  UP.
- **Enter** and **Esc** cannot be assigned. In OPTION, MEMORY CARD and the
  TRAINING MENU, Enter confirms and Esc leaves. In the fight Enter pauses and
  selects in the pause menu. Elsewhere Enter is START.
- **BUTTON CONFIG** for a keyboard player has 10 rows (the 6 actions and UP,
  DOWN, LEFT, RIGHT):
  - UP / DOWN move the cursor.
  - **Enter**: the row blinks KEY?. Press the key you want. If another row had
    that key, the two rows swap. Esc or Backspace cancels the wait.
  - **Backspace** clears the row.
  - **Esc** leaves the screen.
- The key layouts are saved on the VMU together with the game's system file
  (MEMORY CARD → SAVE) and loaded with it. Saves without them still load, with
  the default layout.

### Video and input lag
- **VGA**: the disc is marked as VGA compatible, and on VGA the game renders
  240 lines that the video hardware doubles (like on a TV) instead of 480. RGB
  / composite are unchanged.
- **1 frame less input lag**: each picture starts rendering as soon as the game
  has finished it, instead of waiting for the next vertical blank. Heavy frames
  fall back to the original timing.
- Sharp text: the text layer (PRESS START BUTTON, HUD messages) and the menu
  font are drawn without linear filtering.

## How to apply

You need your own dump of the disc as a GDI (`disc.gdi`, `track01.bin`,
`track02.raw`, `track03.bin`). **track01.bin** and **track03.bin** change. The
other files stay as they are.

The original tracks must match:

| File | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| `track01.bin` | 1232448 | `4A25D207` | `14fa302e1e293b6843efff282228ec84` | `df0b2d70f0851d9c025a690b8420b9d4559ca04e` |
| `track03.bin` | 1185760800 | `D147A55E` | `2bf40ecf5f0ac9a90fe97d09d0071798` | `23c31f10e3be528476b9a1778cb467a502a5f506` |

1. Make a copy of the whole game folder. Keep the original untouched.
2. Apply `patch/JoJo's Bizarre Adventure (track01) - QOL v26.bps` to
   `track01.bin` and `patch/JoJo's Bizarre Adventure (track03) - QOL v26.bps`
   to `track03.bin` in the copy, using one of:
   - [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/) (in a browser),
   - [Floating IPS (Flips)](https://github.com/Alcaro/Flips),
   - the script in this repository (Python 3, no extra packages):
     `python tools/bps.py apply "<original track>" "<patch.bps>" "<output track>"`
3. Save the results under their original names so `disc.gdi` still finds them.
   Load the .gdi in an emulator or put the folder on an ODE.

The patched tracks should be:

| File | CRC32 | MD5 | SHA-1 |
|---|---|---|---|
| `track01.bin` | `A97B5F89` | `0fd179b4e1cc1fda3631b108256bb8ea` | `00eed9fdbb297276b444de7f3ad2e033124655a8` |
| `track03.bin` | `3DCDEE63` | `5785b5412836b96fd01fd01756fefefa` | `318621081527c5e51c2d717d477756263b4a6da7` |

BPS checks the CRC32 of the input, so a wrong or modified track is refused
instead of being patched incorrectly.

## Bugs and feedback

Please open an [issue](../../issues) if something does not work as described.
Say whether you played on real hardware (which ODE, video cable, PAL or NTSC
console) or in an emulator (which one and which version), and what you did
right before the problem.

## Source

- `src/make_vN.py`: the patch builder for each version, with the changed
  addresses in the docstrings; later versions import earlier ones, and
  `src/jpatch.py` is the common framework (code caves, checked patches, disc
  writing). Rebuild the release with
  `python src/make_v26.py "<folder with the original disc.gdi and tracks>" "<output folder>"`.
  The output is byte-identical to the released patches. The builder first
  copies the original executables from track03 into `src/files/`.
- `src/re/`: dead-code search and cross-reference check (the builders use
  `jrefs.py` to make sure the code caves are unreferenced).
- `src/sim_v*.py`: SH-4 simulation tests of the keyboard code. They need RAM
  dumps from emulator save states, which are not included.
- `src/audit_*.py`: checks that no version overwrites an earlier one and that
  no PC-relative load sits in a branch delay slot.
- `tools/`: SH-4 assembler and simulator, and the BPS tool.

No game data is included in this repository.

## Disclaimer

This is an unofficial fan patch. It is not affiliated with or endorsed by
Capcom or Sega. JoJo's Bizarre Adventure is a trademark of its owners.
