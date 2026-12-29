# HARP//MXR numbers (source of truth: code)

These are the shipped values in HARP//MXR 1.5.7+. Treat them as defaults to start from, not constants to copy into a different DSP without measuring. Where a value lives is given as repo-relative code, not an absolute path.

## Stick filter (the law's main case)

| Thing | Value | Where |
|---|---|---|
| Stick filter bound (full push) | `StickFilterMax = 0.72` → LP ≈ 650 Hz, HP ≈ 1.2 kHz | `Platform/Gamepad.cs` |
| Knob / mouse / MIDI CC end stop | full range, 180 Hz – 8 kHz (never bounded, never made up) | `Audio/DeckDsp.cs`, `MainForm.Pad.cs` |
| Stick filter deadzone | `0.22` (applies on top of the 0.15 radial stick deadzone) | `Settings/AppConfig.cs` (`FilterDeadzone`) |
| Stick filter expo | `0.6`, curve `e·x³ + (1−e)·x`, sign preserved | `Settings/AppConfig.cs` (`FilterExpo`), `Gamepad.FilterCurve` |
| Stick filter smoothing | `60 ms` | `Settings/AppConfig.cs` (`FilterSmoothMs`) |
| Filter glide step | `10 ms` (make-up glides at the same step) | `Audio/DeckDsp.cs` |
| Make-up gain | `+4.0 dB` at the low-pass bound, `+2.0 dB` at the high-pass bound, smoothstep on `|v|/0.72` | `Platform/Gamepad.cs` (`FilterMakeupDb`) |
| Make-up scope | only while the stick spring pushes the filter; knob, mouse and Auto Mix sweeps stay 0 dB | `MainForm.Pad.cs` (`ApplyFilter`), `DeckPanel.FilterMakeupDb`, `DeckParameters.FilterMakeupDb` |

Curve shape (pure, testable):

```
FilterCurve(processed, deadzone, expo, maxDepth = 1.0)
  raw = StickDeadzone + |processed| · (1 − StickDeadzone)
  if raw <= deadzone: 0
  x   = min(1, (raw − deadzone) / (1 − deadzone))
  out = sign(processed) · clamp(maxDepth, 0, 1) · (e·x³ + (1−e)·x)

FilterMakeupDb(stickFilter)
  t = clamp(|stickFilter| / 0.72, 0, 1)
  a = t² · (3 − 2t)
  out = sign < 0 ? 4.0 · a : 2.0 · a
```

Invariants to keep if you change a number:

- The stick bound is strictly below the knob end stop (`StickFilterMax < 1`).
- Make-up is 0 at rest and reaches its cap exactly at the bound.
- Changing the bound or the filter slope means re-measuring the make-up dB at the new edge.

## Geometry and sticks

| Thing | Value | Where |
|---|---|---|
| Radial stick deadzone | `0.15`, with rescale so output leaves centre at 0 | `Platform/Gamepad.cs` (`Stick`) |
| Trigger deadzone | `0.08` | `Platform/Gamepad.cs` (`Trigger`) |
| FX pad deadzone | `0.20`, smoothstep on radius | `Audio/FxCurves.cs` (`Amount`, `SideBlend`) |
| Axis lock dominance | `×1.25` — the leading axis must stay ahead by this factor before the lock moves | `Platform/Gamepad.cs` (`AxisLocked`) |
| XY blend | angle morphs between effects, radius is depth | `Audio/FxCurves.cs` |

## Stacking and release

| Thing | Value | Where |
|---|---|---|
| FX stack rule | `Math.Max` per deck, never sum | `MainForm.Pad.cs` (`ProcessAxes`) |
| Spring return | glide to dry in about `60 ms`, then stop | `Platform/Gamepad.cs` (`AxisDriver`) |
| Rate controls (crossfader, EQ, fine filter) | speed = deflection² × max; exact 0 at rest; remainder cleared on release | `Platform/Gamepad.cs` (`AxisDriver`), `Platform/PadLogic.cs` (`FilterLatch.Creep`) |
| Latch | moves only on a clear deliberate gesture (rate creep), never from a resting thumb | `Platform/PadLogic.cs` (`FilterLatch`) |

## Level targets

| Check | Target |
|---|---|
| Level change over the middle of a sweep | within about ±2 dB |
| Energy at the stick filter edge | at least half the song's energy still present |
| Gate / stutter floor | duty cycle never below 25% |
| Fader / trim unity | exact unity at the marked position, no hidden make-up |

## Part II — buttons, screens and controllers (HARP TV / HARP//MXR 1.5.9)

| Rule | Value / property | Where |
|---|---|---|
| Control meaning (Spotify main) | A, B, X, Y, ↑, ↓, ←, → = hot cues 1..8; no cue = no-op, never Escape/Return | `remote/harp_remote.py` (`SPOTIFY_KEYS`, `Session.pad_spotify`) |
| Back / Close | View button = Escape (one level); sheets keep arrow/Enter/Escape via `ui=sheet\|sound` | `remote/harp_remote.py`, `tv/HarpConnect.qml` (`reportScreen`) |
| Overlay dismiss | neutral key `f12` while the visualizer is active; shell guard `host.visShowing` consumes every key | `remote/harp_remote.py` (`DISMISS_KEY`), `tv/HarpConnect.qml`, `tv/HarpTV.qml` |
| Media buttons (Spotify main) | Menu = play/pause; LB/RB = previous/next track; LT/RT = volume ±10 | `remote/harp_remote.py` (`spotify_cmd`, `spotify_volume`) |
| Controller roles | 1 pad alone = mixer (any brand); 2 pads = forwarded GameSir = FX pad, other pad = mixer; lone pad left behind = mixer | `windows/src/MixDock/Platform/Gamepad.cs` (`Poll`), 1.5.9 |
| FxPadSolo | default off; HARP Server off (1 and 2 controllers behave the same) | `config.json`, `AppConfig.cs` |
| Role stability test | every connect/disconnect sequence: in-use mixer unchanged; remote alone = mixer | `windows/tests/MixDock.GamepadTests/StickFxChecks.cs` (`RemotePadRoles`) |
