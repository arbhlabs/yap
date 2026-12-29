# Review checklist and listening pass

Run this before saying a new mapping is done. Offline tests first, then ears on the real device, then say what you did not test.

## A. Automated checks

- [ ] `f(0) == 0` inside the deadzone for both the gesture and the rate control.
- [ ] `|f(input)| <= bound` for every input up to full tilt (stick), or full travel (knob), with sign preserved and monotonicity kept.
- [ ] Edge is not a cliff: full-scale sine through the effect at the bound keeps at least half the dry energy.
- [ ] Make-up at rest is exactly 0 dB; at the bound it equals the spec (+4 dB low-pass / +2 dB high-pass) within tolerance; the curve is smooth (no step).
- [ ] Knob and mouse path still reach the end stop with the same curve and 0 dB make-up.
- [ ] Stack: sources at 0.4 and 0.7 produce 0.7, not 1.1.
- [ ] Release: after input returns to rest, the parameter returns to dry within about 60 ms and stays; no stuck value.
- [ ] Hysteresis: inputs hovering either side of the diagonal do not flip a held axis lock; a resting thumb does not move a latch.
- [ ] Fader / encoder: unity loudness at the unity mark, deterministic at every position, exact stop at rest.

## B. Tests in the harness (for HARP//MXR itself)

- [ ] Pure functions in `GamepadTests`: deadzone, bound, sign, monotonic, make-up curve.
- [ ] DSP level in `DspTests`: rendered tone at the edge with and without make-up gives the expected dB; the bounded edge keeps far more level than the knob end stop; the knob path is unchanged.
- [ ] Role stability (Part II rule 15): for every connect/disconnect sequence of 1 or 2 pads, a pad in use keeps its role; one pad alone is always the mixer; a lone remote pad is the mixer too.

## C. Tests for buttons, screens and multiple controllers (Part II)

- [ ] **No fall-through:** for every button × every data state (0..8 cues, loading, none) on the screen, only its labelled action or nothing fires. B (a cue button) never sends Escape/Return for any cue count.
- [ ] **Back never exits on a non-Back button:** press every non-Back button in every state; the screen stays open. Back closes one level (sheet before screen).
- [ ] **Overlay owns the press:** with the visualizer/screensaver/sheet up, every button only dismisses (or acts inside the sheet); no action fires behind it; the dismiss key is neutral.
- [ ] **One meaning per screen:** the on-screen glyphs equal the real mapping (`A/B/X/Y/arrows` = cues 1..8), and sheet/sound mode keeps the sheet keys.
- [ ] **Input parity:** the same press through each path (local pad, remote pad, phone, keyboard) gives the same action and screen state; 1 controller and 2 controllers give the same result.
- [ ] **No dead end:** a single controller always gets the full primary role; media buttons reach the app (Spotify) and not the TV's CEC keys.
- [ ] **Context kept:** switching device/sheet/reconnect keeps selection, focus, sheet and playback position.
- [ ] **Feedback matches:** only real controls are shown (a cue pad only for a real cue); a press that cannot act says why or the control is not shown.
- [ ] Server tests: `remote/test_pad.py`, `remote/test_remote.py`, `gamepad/test_pad_local.py`; headless pad test on the Server.

## D. Listening pass on the real device (not replaceable by tests)

- [ ] Push every stick, trigger and paddle to its extreme in every direction. Is the result something you would play in a set?
- [ ] Circle sweep: push the stick to the rim in 8 directions and a few radii between. Level stays within about ±2 dB over the middle, the edge stays a record with bass intact, and no direction leaves a click, a drop-out or a stuck parameter after release.
- [ ] Does any gesture change the volume without that being the point of the gesture?
- [ ] Does a release return the song to where it was, with no tail cut?
- [ ] Two gestures that share a send: the louder one wins, nothing sums into a drop or a clip.
- [ ] Same feel across controllers for the same role (Xbox pad, remote pad, MIDI axes: same curves, same bounds)?
- [ ] Does the on-screen indicator show the same thing the ears hear?
- [ ] Is the knob / mouse still the full-range tool for the person who wants the end stop?

## E. On the real screen and real pads (not replaceable by tests)

- [ ] Press the actual buttons on each controller in the actual app: the screen stays open; the cue jumps; the visualizer dismisses on the first press and the second press acts.
- [ ] Connect the second controller while the first is in use: the first keeps doing what it was doing.
- [ ] Unplug the controller in use: the remaining one is still the full controller.
- [ ] Try the wrong-controller case (other pad, phone): the same press gives the same action.

## F. Sign-off

- [ ] I say what I did **not** test (for example: "not heard on the TV", "only one controller model", "not tested on a HiDPI screen", "buttons not pressed by hand on the TV").
- [ ] If a number changed, the numbers table here was updated and the make-up was re-measured.
- [ ] For a navigation bug: the root cause (which fall-through, which key leaked) is in the record, not just the symptom.
