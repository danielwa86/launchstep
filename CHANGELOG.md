# Changelog

All notable changes to **LaunchStep** are documented here. Pre-built `.syx` firmware images are available on the [Releases](https://github.com/danielwa86/launchstep/releases) page.

## v1.0.4

Major stability, MIDI timing, and outboard hardware sequencing hardening release:

### MIDI Clock & Outboard Sync
- **Zero-drift internal clock:** Replaced microsecond division with an exact Bresenham 24 PPQN accumulator (0 ppm mathematical drift across 40–240 BPM, no tempo-ramp bursts).
- **Continuous idle clock:** Keeps transmitting `0xF8` while stopped when internally clocked (configurable via `SEQ_SEND_IDLE_CLOCK` in `src/seq/config.h`) and preserves unbroken clock phase when pressing Play so synced outboard delays/LFOs stay locked.
- **Per-port external sync lock:** Locks onto the first steady incoming `0xF8` port, ignoring duplicate clocks on other ports (eliminates 2×/3× clock doubling and single-echo self-slaving loops).
- **Clean transport & dropout handling:** Sends `MIDISTOP` (`0xFC`) before Note-Offs on stop; pauses cleanly with Note-Offs on external clock loss instead of running away on internal BPM; fixes `MIDICONTINUE` skipping step 0 after boot/stop; preserves bar phase and cancels active fills on `SPP` + `CONTINUE`.

### Sequencing & Hardware Polyphony
- **Interrupt safety:** Masked `TIM4` around main-loop surface/MIDI/aftertouch/init callbacks so the 1 kHz timer ISR can never race with live input or corrupt USB/DIN MIDI TX buffers.
- **12 active voices per track:** Doubled voice slots (6 → 12) with oldest-voice stealing and cross-track/live-pad `(channel, note)` coordination so overlapping chords and shared Channel 10 tracks never choke each other.
- **DIN MIDI bandwidth protection:** Paced polyphonic aftertouch (15 ms / Δ≥3 deadband, immediate 0 release), staggered Device faders (1 column / 3 ms), and routed Channel 16 Device/User control traffic USB-only by default (`SEQ_CTRL_SEND_DIN` in `config.h`).
- **Groove, fills & capture:** Rounded swing to classic 0–66.7% triplet feel; fixed early-nudged beat-1 notes dropping after fills; Mute & Solo cut sounding notes immediately; added 6-note chord live-capture flam suppression, on-grid nudge reset, and reliable 1-pass capture auto-disarm under external `START` + `0xF8`.

### Flash Persistence & UI / LEDs
- **CRC-16/CCITT flash integrity (`LSQA`):** Verifies payload length and CRC-16 before applying any saved state (backward-compatible with v2–v9 saves). Setup refuses to save while playing (red LED) to avoid 50 ms live sync stalls, and flashes amber if >1 KB overflow drops excess patterns.
- **Eliminated LED matrix flicker/shimmer:** Assigned the HAL's 6-bit BCM LED interrupts (`TIM3` + SPI2 DMA) exclusive NVIC priority 0 above `TIM4` and I/O ISRs so `app_timer_event()` and MIDI/USB traffic can no longer stretch 1.7–12 µs BCM bit-planes, and removed remaining pure bit-0 (`value = 1`) dim LED states.
- **UI & LED fixes:** Fixed Note Scale-mode root highlights when transposed; eliminated phantom last-step white flash on Play and 1-tick-early metronome flash; added duplicate Note-mode pad refcounting, multi-button Fill/Track/Step hold fixes, Shift-release abort for Shift+Setup reset, and complete `total_reset()`.
- **RAM & Flash safety:** Moved the 128-colour palette to Flash and packed User mode state (net −252 B RAM, 2.4 KB stack margin); tightened linker & `hextosyx.py` bounds to protect the 1 KB user flash page.

### Repository & Build
- Added complete buildable repository (`include/`, `lib/`, `stm32_flash.ld`, `build.ps1`, `setup-toolchain.ps1`, `Makefile`, `tools/`, `resources/`, `LICENSE`, `.gitignore`, GitHub Actions CI).
- Unified `Makefile` onto `build/launchstep.syx` and `tools/hextosyx.py` (no C++ submodule needed), regenerated fixed SVG surface maps, and streamlined `README.md`.

---

## v1.0.3

- Initial public release of LaunchStep standalone 4-track × 4-pattern × 32-step sequencer firmware for Novation Launchpad Pro Mk1 with Session, Note, Device, and User modes.
