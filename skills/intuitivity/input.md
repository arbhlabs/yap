# Part II in practice: buttons, screens, overlays, multiple controllers

Companion to SKILL.md Part II. Every example comes from a real failure on HARP TV / HARP//MXR (2026-12-27) and the test that now guards it.

## 1. A cue button that only cues

**Failure it prevents:** B is hot cue 2 on the Spotify cue strip; with no cue at index 1 (new track, cues still analysing) or the idle visualizer up, it fell through to Escape and `HarpConnect.back()` closed Spotify to the HARP TV home screen.

**Shape** (server-side input router, `harp_remote.py` `Session.pad_spotify`):

```python
def pad_spotify(self, button):
    if visualizer_up():                       # overlay owns the press
        return self._pad_key(DISMISS_KEY)     # neutral key: shell turns it into dismiss only
    mode = screen_info()[1] or "main"         # main | sheet | sound (from connect.ini ui=...)
    if button in CUE_BUTTONS:
        if mode == "main":
            ok = cue_seek(CUE_BUTTONS[button])   # cue or NOTHING; never a key
            return reply(accepted=bool(ok))
        return key_or_nothing(SPOTIFY_KEYS.get(button))   # sheets stay navigable
    if button == "view":  return self._pad_key("esc")     # dedicated Back/Close
    if button == "menu":  return spotify_cmd({"do": "toggle"})
    if button in ("lb", "rb") and mode == "main":
        return spotify_cmd({"do": "previous" if button == "lb" else "next"})
    if button in ("lt", "rt"):
        vol = spotify_volume()
        return spotify_cmd({"do": "volume", "value": clamp(vol + (-10 if button == "lt" else 10), 0, 100)})
    return nothing()
```

**HARP TV Spotify pad contract**

| Button | Main screen | Sheet / equalizer sheet open | Visualizer up |
|---|---|---|---|
| A, B, X, Y, ↑, ↓, ←, → | hot cue 1..8; no cue = nothing | Enter, Esc, `/` (search), arrows | dismiss only |
| View (⧉) | Back one level / close screen from root | Esc | dismiss only |
| Menu | Spotify play/pause | Spotify play/pause | dismiss only |
| LB / RB | Spotify previous / next track | nothing | dismiss only |
| LT / RT | Spotify volume −10 / +10 | Spotify volume −10 / +10 | dismiss only |

**The shell side must agree:** the screen's cue pads show A, B, X, Y, ↑, ↓, ←, → (`HarpConnect.qml`). If the labels change, the router changes with them.

**Tests that guard it** (`remote/test_pad.py`):

- For each cue button × cue present: only `cue_seek(index)` fires, no key, no Spotify command.
- For each cue button × cue absent: accepted False, **no key sent at all** (especially B never sends Escape), no command.
- For n = 0..8 cues: B sends no key for any n; accepted True only when n > 1.
- Overlay up: every button sends exactly one neutral `F12` and nothing else (no seek, no Escape, no command).
- Sheet mode: A/B/arrows send Enter/Esc/arrows, no cue seek; RB is a no-op.
- TV shell (`front = "tv"`): A still sends Return; the shell table is unchanged.

## 2. The overlay owns the first press

**Failure it prevents:** the visualizer covers the TV, but focus is on the screen behind; a key from the pad (Escape) closes the screen behind the overlay.

**Two layers, both required:**

1. Server sends a key with **no meaning** on the TV (`DISMISS_KEY = "f12"`) whenever the visualizer's `/cfg active` is 1. If the TV guard is missing, nothing happens (safe). If the visualizer has focus, its `Keys.onPressed` dismisses on any key.
2. Shell guard at the screen layer, in front of every other key handler:

```qml
// HarpTV.qml (root)
readonly property bool visShowing: visualizer.active
function visDismiss() { if (visualizer.active) visualizer.dismiss() }

// HarpConnect.qml Keys.onPressed, first line after reading e.key:
if (host && host.visShowing) { host.visDismiss(); e.accepted = true; return }
```

**Test:** with the visualizer active, send every button; assert only dismiss + nothing behind it. On the real TV, check that the visualizer is up (curl `:8840/cfg` → `active:1`), press B once → visualizer disappears, Spotify screen still open; press B again with cue 2 → playback jumps to it.

## 3. One meaning per screen: keep state in one file

The TV writes `/run/harp-tv-input/connect.ini` (heartbeat every 4 s, immediately on change):

```ini
open=1
svc=spotify
ui=main        ; main | sheet | sound
ts=1798343469255
```

`ui` changes immediately when a sheet or the equalizer sheet opens/closes (`onSheetChanged`, `onSoundOpenChanged` → `reportScreen()`), so the router never guesses from the row number or from what button was pressed. Stale or missing file = not open.

## 4. One controller or two: role stability (HARP//MXR)

**Failure it prevents:** `FxPadSolo=true` made the Xbox pad the FX pad when alone; the forwarded GameSir (remote slot 4) forced the GameSir = FX pad and the Xbox = mixer when both were on. So plugging/unplugging the GameSir changed what the pad in the player's hand did, and one pad alone could be FX-only with no mixer role.

**The rule:** one pad alone is always controller 1 (mixer). Two pads = the forwarded GameSir is the FX pad (its motion sensor drives FX) and the other pad is the mixer. An in-use mixer keeps its role when the other pad arrives or leaves. When only the GameSir is left, it becomes the mixer. `FxPadSolo` default off; off on the Server.

**Pure role test (C#):**

```csharp
// one pad alone -> mixer (any brand)
connected[1] = true;                     Poll();  // Mixer == 1, FxPad == -1
// second pad (GameSir remote) arrives -> remote FX, existing mixer unchanged
connected[R] = true;                     Poll();  // FxPad == R, Mixer == 1
// remote leaves -> the Xbox is STILL the mixer (same role with 1 or 2 controllers)
connected[R] = false;                    Poll();  // Mixer == 1, FxPad == -1
// only the GameSir left -> it becomes the full controller 1
connected[R] = true; connected[1] = false; Poll();  // Mixer == R, FxPad == -1
```

Run it for every connect/disconnect order. Also assert `FxPadSolo=true` still gives the documented legacy behavior when a setup asks for it.

## 5. Multi-controller input parity on the TV

Two controllers reach `/v1/pad` by two paths:

- **Xbox pad paired to the Server**: `pad_local.py` reads every `/dev/input/js*` whose name contains Xbox/GameSir, keeps one `Pad` state per fd, and sends named presses (`a`, `b`, ..., `lt`, `rt`, dpad names). Two local pads never cancel each other.
- **GameSir G7 Pro on the PC**: `Tools/harp-gamepad/harp_gamepad.py` reads only the GameSir (XInput VID 0x3537) and posts the same button names. While HARP//MXR is in front it streams raw state (`{"state":[...]}`) instead of keys.

Both paths end in the same `Session.handle /v1/pad`, so the same button is the same action. Parity check: replay a button sequence through a local pad and through the bridge; assert identical server actions (keys/commands/cue seeks) and response bodies. While the mixer is in front `pad_local` skips (MXR reads the Server's local pad through SDL itself); do not also forward it to the remote-pad socket, or MXR sees the same pad twice.

## 6. Verification that is not just unit tests

1. Run the logic tests for both input paths and the role sequences.
2. Run the headless pad test on the Server: `python3 remote/pad_headless_test.py` (private headless labwc + QML window + private harp_remote on :8899; never the TV).
3. Deploy, restart the service, then press the real pad and read the logs (`pad_local.log`, `journalctl -u harp-remote`) for the expected key/action — not an exit.
4. Watch the real screen. If you could not, say so and name the exact press to try.
