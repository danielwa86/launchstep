# LaunchStep

Current version: **v1.0.4** ([Changelog](CHANGELOG.md) · [Releases](https://github.com/danielwa86/launchstep/releases))

Standalone XOX-style step sequencer firmware for the **Novation Launchpad Pro Mk1**, modelled on the Launchpad Pro Mk3's sequencer. Drives external hardware and DAWs/Loopy Pro over **USB** and **DIN MIDI** simultaneously.

Built on [Novation's open firmware framework](https://github.com/dvhdr/launchpad-pro) ([docs/UPSTREAM-README.md](docs/UPSTREAM-README.md)).

## Features

- **4 polyphonic tracks × 4 chainable patterns × 32 steps:** up to 6 notes per step (12 active voices/track with oldest-voice stealing and cross-track channel coordination), each note with independent **velocity**, **micro-timing nudge** (−2…+3 ticks), and **probability** (1/16…16/16).
- **Polymeter & groove:** per-track step rate (1/32 to 1/2, including triplets), per-pattern length (1–32 steps), per-track gate (25/50/75/100%) and MIDI channel (1–16), plus global swing (0–6, up to 66.7% triplet feel).
- **Mk3-style note lanes:** the step grid shows and edits one note lane at a time; hit a drum pad to play live and switch lanes (hold **Shift** to select silently). Defaults to GM drums (36/38/42/46) on channel 10.
- **Rock-solid MIDI clock & sync:** zero-drift Bresenham internal clock (40–240 BPM) with continuous idle `0xF8` clock while stopped (`SEQ_SEND_IDLE_CLOCK` in [config.h](src/seq/config.h)). Automatically slaves per-port to any steady incoming `0xF8` stream (ignoring duplicate clocks on other ports), honours `START`/`STOP`/`CONTINUE`/Song Position Pointer, supports bar-quantized start while slaved, and pauses cleanly if external clock drops out.
- **Performance tools:** beat-repeat **fills** (1/32, 1/16, 1/8, 1/4) that always exit cleanly on beat "1", immediate-cut **Mute** & **Solo**, pattern **Copy/Paste**, **Capture** recording (with 1-pass auto-disarm and live-hit flam suppression), and **Delete** lane clear.
- **4 live modes** (engine, sync, fills, and side buttons stay active in every mode):
  - **Session:** 32-step grid + 4×4 drum pads + 4×4 velocity selector (fixed or red dynamic mode) + hold-step editing + hold-track settings overlay.
  - **Note:** 8×8 chromatic (4ths) or scale-locked (16 scales) instrument with root/transpose/octave/channel settings (**Shift+Note**) and paced polyphonic aftertouch.
  - **Device:** 8 velocity-gliding column faders (CC 20–27, ch 16, bidirectional).
  - **User:** 64 assignable pads (notes 11–88, ch 16) with 128-colour Launchpad palette LED feedback.
- **CRC-protected flash save:** **Setup** saves all patterns and settings to the 1 KB onboard user flash (with CRC-16/CCITT integrity verification and backward compatibility for earlier saves).

## Surface Maps

Regenerate with `python tools/make_graphics.py`:

![Session — step sequencer](docs/img/view-1-session.svg)
![Session — hold-step editing](docs/img/view-2-hold-step.svg)
![Session — track settings overlay](docs/img/view-3-track-settings.svg)
![Note mode — playing surface](docs/img/view-4-note.svg)
![Note mode — settings page](docs/img/view-5-note-settings.svg)
![Device mode — CC faders](docs/img/view-6-device.svg)
![User mode — assignable pads](docs/img/view-7-user.svg)

## Control Reference

### Global Side Buttons (Active in All Modes)

| Button | Action |
| --- | --- |
| **Play** (91) | Internal: Start/Stop (`0xFA`/`0xFC`). Slaved + stopped: arm bar-quantized start (white; press again to cancel). Slaved + playing: stop immediately. LED: green = internal, amber = slaved, dim = stopped. |
| **Tempo − / +** (92 / 93) | BPM ±5 (40–240; ignored while slaved). |
| **Q** (94) | Capture quantize: 8th (blue) → 16th (white) → 32nd (amber). |
| **Session / Note / Device / User** (95–98) | Tap = switch mode; hold ≥ 0.3 s = momentary peek. **Shift+Note** = Note settings page. Plain **Note** tap in Note mode toggles aftertouch. **User** doubles as metronome (white on "1", pink on 2–4). |
| **Shift** (80) | Hold for silent drum-pad lane select, plus chords (**Shift+Note**, **Shift+Double**, **Shift+Setup**). |
| **Swing + / −** (70 / 60) | Global swing 0–6 (up to 66.7% triplet feel). |
| **Delete** (50) | Hold ~0.6 s to clear the shown note lane from the viewed pattern (red → green). |
| **Bank ▲ / ▼** (40 / 30) | Session: drum bank ±16 (per track). Note: octave ±1 (−2…+4). While step(s) held: nudge ±1 tick (−2…+3). |
| **Double** (20) | **Shift+Double** = copy viewed pattern; **Double** = paste into viewed pattern (cyan when full). |
| **Record Arm** (10) | Toggle capture (red = armed). Records incoming/played notes into the playing pattern and auto-disarms after 1 full pass. |
| **Track 1–4** (1–4) | Tap = select track; hold ≥ 0.2 s = Track Settings overlay. |
| **Mute 1–4** (5–8) | Toggle track mute (dark = muted); immediately silences sounding notes. |
| **Solo 1–4** (right 1–4) | Toggle track solo (yellow); immediately silences non-soloed tracks (mute wins). |
| **Fill** (right 5–8) | Beat repeat (1/32, 1/16, 1/8, 1/4 bottom-up). Tap latches until next bar "1"; hold continues across bars. |
| **Setup** | Save to flash while **stopped**: green = saved, amber = >1 KB overflow (excess patterns dropped), red = blocked while playing. **Shift+Setup** (0.6 s) = total reset (flash untouched). |

### Session Grid & Overlays

- **Step rows (rows 8–5, steps 1–32):** Tap toggles the shown note lane (fixed velocity, or hit velocity in dynamic mode). Playhead = white; nudged steps get a white lift; steps past loop length stay dark but editable.
- **Hold step(s) ≥ 0.2 s:** Lower-right velocity pads set velocity in place (adds note if absent); lower-left drum pads become 1/16…16/16 probability scale; **Bank ▲/▼** nudges −2…+3 ticks. Releasing without editing does nothing (safe for peeking).
- **Drum pads (lower-left 4×4):** 16 chromatic notes from C1 (bank-shiftable per track). Track colour = shown lane, dim track colour = used in track, blue = Cs, dim cyan = unused.
- **Velocity selector (lower-right 4×4):** 16 levels (7…127). Tap selected level again to toggle **dynamic mode** (red grid — uses actual pad velocity + streams polyphonic aftertouch on drum pads).
- **Track settings overlay (hold Track 1–4 ≥ 0.2 s):**
  - **Rows 8–5:** Pattern length (tap = last step, white).
  - **Row 4 left (1–4):** Patterns — tap = view/edit (blue tint), hold ≥ 0.3 s = toggle chain (green = chained, red = out, white = playing).
  - **Row 4 right (5–8):** Gate length (25 / 50 / 75 / 100%).
  - **Rows 3–2:** MIDI channel 1–16.
  - **Row 1:** Step rate (1/32, 1/16T, 1/16, 1/8T, 1/8, 1/4T, 1/4, 1/2).

### Note, Device & User Grids

- **Note settings (Shift+Note):** Row 8 = transpose ±12 (pads 1–2) & chromatic/scale toggle (pad 8, orange); rows 7–6 = piano root selector & scale viewer; rows 5–4 = 16 scales (Natural Minor, Major, Dorian, Phrygian, Mixolydian, Melodic Minor, Harmonic Minor, BeBop Dorian, Blues, Minor Pentatonic, Hungarian Minor, Ukrainian Dorian, Marva, Todi, Whole Tone, Hirajoshi); rows 2–1 = Note MIDI channel 1–16.
- **Device mode:** 8 column faders sending CC 20–27 on channel 16 (velocity sets glide speed; incoming CC 20–27 updates display).
- **User mode:** 64 pads sending notes 11–88 on channel 16; incoming ch 16 note-on velocity selects colour from the 128-colour Launchpad palette (0 / note-off = off).

## MIDI Routing

- **Out:** Sequenced notes, live notes, paced polyphonic aftertouch, and internal clock/transport go to both **USB ("Standalone" port)** and **DIN MIDI**. Channel 16 control traffic (Device faders / User pads) is **USB-only** by default (`SEQ_CTRL_SEND_DIN` in [config.h](src/seq/config.h)) to keep DIN bandwidth clear for hardware timing.
- **In:** Realtime clock/transport/SPP locks onto the first steady input port. Channel notes feed Capture when armed; channel 16 is reserved for Device/User feedback and never captured.

## Flashing

1. Unplug the Launchpad Pro, hold **Setup**, and plug USB back in to enter the bootloader.
2. Send `launchstep.syx` (from [Releases](https://github.com/danielwa86/launchstep/releases) or `build/launchstep.syx`) to the bootloader MIDI port:
   - **Windows:** [MIDI-OX](http://www.midiox.com/) (low SysEx delay)
   - **macOS:** [SysEx Librarian](https://www.snoize.com/SysExLibrarian/)
   - **Linux:** `amidi -p <port> -s build/launchstep.syx`
3. The unit scrolls "upgrading..." and reboots into LaunchStep.

The bootloader is write-protected — flashing cannot brick the unit. To restore Novation's factory firmware, flash [resources/Launchpad Pro-1.0.154.syx](resources/Launchpad%20Pro-1.0.154.syx).

## Building from Source

**Windows (PowerShell, no `make`/Docker required — requires Python 3):**
```powershell
powershell -ExecutionPolicy Bypass -File .\setup-toolchain.ps1
powershell -ExecutionPolicy Bypass -File .\build.ps1
```
`setup-toolchain.ps1` downloads portable xPack ARM GCC into `.\toolchain`. Output: `build\launchstep.syx`.

**Linux / macOS (requires `arm-none-eabi-gcc`, `make`, `python3`):**
```bash
make
```
Output: `build/launchstep.syx`.

## Hardware & Loopy Pro Tips

- **Sync:** Enable MIDI Clock Out to the Launchpad in your DAW/Loopy Pro; LaunchStep slaves automatically (amber Play LED). Disable MIDI Thru/echo back to the Launchpad to avoid re-capturing your own notes while recording.
- **Loopy Pro MIDI clips:** Route a clip's MIDI out to LaunchStep, arm **Record Arm**, start playback, and let one pass play — pads with captured notes light up on the drum pads, ready to edit and record back.

## Known Limitations

- **Flash capacity (~300 placed notes):** The Mk1 provides only 1 KB of user flash. Denser projects drop whole excess patterns on save (Setup flashes **amber** to warn; live memory is unaffected). A SysEx dump/restore utility is planned on the roadmap.
- **Save while stopped:** Setup refuses to save during playback (flashes **red**) because STM32 flash writes stall the CPU for ~50 ms and would break MIDI clock sync.
- **DIN MIDI (31.25 kbaud):** Heavy 4-track × 6-note simultaneous chords still approach DIN wire limits; USB is unaffected.

## Code Tour

| File | Role |
| --- | --- |
| [src/app.c](src/app.c) | HAL callbacks, boot readiness, TIM4 IRQ lock wiring |
| [src/seq/irq.h](src/seq/irq.h) | Cortex-M3 NVIC `TIM4_IRQn` critical-section helpers |
| [src/seq/config.h](src/seq/config.h) | Tunables: tracks, voices, clock, DIN/USB routing, pacing |
| [src/seq/layout.h](src/seq/layout.h) | Pad-index math and physical button map |
| [src/seq/clock.c](src/seq/clock.c) | Bresenham 24 PPQN internal clock + per-port external sync |
| [src/seq/engine.c](src/seq/engine.c) | Pattern model, 12-voice scheduler, polymeter, nudge, fills, capture |
| [src/seq/ui.c](src/seq/ui.c) | Modes, shadow-buffered sliced LED renderer, paced AT/faders, input |
| [src/seq/store.c](src/seq/store.c) | Sparse CRC-16/CCITT flash persistence (`LSQA`, backward-compatible) |

## License

BSD 3-Clause — see [LICENSE](LICENSE). Built on Focusrite/Novation's open firmware framework (`lib/launchpad_pro.a` and factory restore image `resources/Launchpad Pro-1.0.154.syx` are upstream Focusrite/Novation binaries). LaunchStep is an independent community project and is not affiliated with or endorsed by Focusrite or Novation.
