---
name: intuitivity
description: HARP's law for controls a person drives without looking — gamepad sticks and triggers, paddles, motion gestures, jog wheels, touch strips, encoders, MIDI knobs mapped to sound, FX, filter, volume or any "amount", AND buttons, navigation, app screens and multiple controllers. Use when you map a controller or gesture to audio; when a stick pushed to its edge makes the music quieter, thinner or nearly silent; when a filter dulls the song; when an effect feels wrong at the limits; when a button does an unexpected thing, exits a screen or closes an app; when a screen's glyphs and real buttons disagree; when a visualizer/overlay eats or leaks a press; when 1 controller and 2 controllers behave differently; when roles swap on plug/unplug; or when the user says "it doesn't feel right", "make it intuitive", "the stick mutes the music", "the knob doesn't reach", "it kicked me back to the home screen", "I shouldn't have to think about which controller", or "like Apple, it just works". Trigger even for a single mapping inside HARP//MXR, HARP TV, HARP Remote, HARP Connect, a plugin or any gamepad- or MIDI-driven tool.
license: MIT (see LICENSE in the repository)
version: 1.0.0
---

# Intuitivity: the law for controls that just work

Two halves, one bar: **the instrument rewards the gesture people really make, and the screen does what the person already expects — no thinking about modes, data or which controller is in hand.**

- **Part I (continuous controls):** every stick, trigger or gesture is safe and musical at its edge. The edge is a strong musical extreme, never a cliff: loudness belongs to the fader, and expression changes tone, space or rhythm at the same level.
- **Part II (buttons, screens, controllers):** one button has one meaning on a screen, never falls through to another action, never exits the app by accident, and every controller is a peer — 1 or 2 connected, Xbox or GameSir or phone or keyboard, the result is the same.

Read this page before mapping anything. Numbers for the shipped HARP//MXR mixer are below; long examples, the full numbers table, the navigation rules and the review checklist live in the files linked at the end.

## Why sticks are not knobs

A knob has a printed scale and a hard stop the fingers can feel. A stick, trigger or gesture has neither for the hand, so people go to the rim — that is where the controller stops. If the rim means "the song almost dies", the player learns to hover in fear and never uses the full travel. The instrument must reward the gesture people really make: **push it all the way and it still sounds like the record, only more so.**

## Part I — Rules for continuous controls

Each rule names the failure it prevents. Numbers are starting points proven in HARP//MXR; sweep and listen when your DSP differs.

1. **Bound the stick before the cliff.**
   *Prevents:* a rim push that mutes the music.
   Map full stick travel to the musical range, not the DSP's full range. A low-pass on a stick should top out with the bass and mids still present and only the top gone (HARP//MXR: stick bound **0.72** ≈ LP 650 Hz / HP 1.2 kHz; at the edge at least half the song's energy must still come through). Test by sweeping and listening, not only by reading the cutoff number.

2. **A knob is not a stick.**
   *Prevents:* a knob that cannot reach the sound people expect from a knob.
   Knobs, faders, mouse drags and automation keep the full end stop (HARP//MXR: 180 Hz – 8 kHz) because the hand sees the scale and can stop anywhere. Never apply the stick bound to a knob. Never apply the knob range to a stick. Kill switches stay on buttons, where the gesture is a clear yes/no.

3. **Hold the level.**
   *Prevents:* a sweep that changes volume instead of tone.
   Any effect that removes energy gets a make-up gain that follows the same curve, so the sweep changes tone, not loudness (HARP//MXR: **+4 dB** at the low-pass bound, **+2 dB** at the high-pass bound, soft curve; low-pass loses more energy than high-pass). Effects that *add* (reverb, echo, space) stay additive and never fade the dry signal to zero on a stick. A rhythmic effect (gate, stutter) may dip because the dip is the rhythm, but the floor stays danceable (duty cycle never below **25%**). Level across the middle of a sweep stays within about **±2 dB**.

4. **Geometry before channels.**
   *Prevents:* pushing up for the filter and nudging the crossfader sideways.
   Direction picks the target, distance picks the amount. Use a radial deadzone and an axis lock (HARP//MXR: deadzone **0.15** stick, **0.08** trigger, **0.20** FX pad; dominant axis wins by **×1.25**). In a two-axis XY blend the angle morphs between effects and the radius is the depth, so circling the rim is one smooth musical gesture, not two knobs.

5. **Curve for the hand, not the data.**
   *Prevents:* a control that is jumpy in the middle and dead near the rim.
   Small moves gentle, outer half a sweep. Absolute controls use an expo curve (HARP//MXR **0.6**) and light smoothing (**60 ms**); rate controls (things that move a value over time) grow their speed with deflection squared. Always rescale after the deadzone so nothing jumps when the input leaves the centre.

6. **Hysteresis on every switch between states.**
   *Prevents:* axis lock and modes flickering near the diagonal.
   Once an axis or mode wins, it keeps winning until the other side is clearly ahead (HARP//MXR: **×1.25** dominance before the lock changes). A latch (tap-to-toggle) moves only on a clear deliberate gesture, never from a resting thumb.

7. **Stack with max, never sum.**
   *Prevents:* a second finger turning into a volume drop or a clipped mix.
   When several gestures, buttons or MIDI sources drive the same send or amount, take the largest per deck (HARP//MXR: `Math.Max`). The strongest intent wins and the sound stays predictable.

8. **The release is part of the gesture.**
   *Prevents:* half-on effects and cut-off tails after the hand leaves.
   A spring control glides back to the dry song in about **60 ms** and rings out naturally; a sticky control stops exactly at rest (no creep). After release nothing stays stuck, no parameter is left where the thumb was, and nothing clicks.

9. **Two speeds for two jobs.**
   *Prevents:* one feel for both momentary expression and set-and-leave controls.
   Momentary expression (filter sweep, FX amount, bend, riser) is absolute and springs back. Things you set and leave (crossfader, EQ, fine filter, tempo) are rate controls: speed = deflection² × max, and stop exactly at zero.

10. **Every extreme must have a reason.**
    *Prevents:* shipping an edge nobody checked.
    Push every control to its rim in every direction and say aloud what the player hears. If an edge makes the music quieter or thinner by accident, it is a bug. If it does it on purpose (filter, gate, brake, freeze), the player must hear it as an effect they chose, and the way back must be fast and obvious. Faders and encoders hold unity loudness at every position; only the fader is allowed to change level.

## Part II — Rules for buttons, screens and controllers

The first ten rules keep a continuous control safe at its edge. These keep a **press** and a **device** safe: a button must never do a second job, and the number of controllers must never be something the person thinks about. The bar is Apple's Human Interface Guidelines: the interface works the way people already expect.

### Apple's rules this comes from (HIG, read 2026-12-27)

- **Consistency:** "Once you establish a behavior or appearance for an element, apply it throughout your design. Consistency helps people learn more quickly, and gives them confidence that new interactions will work the way they expect." ([Design principles](https://developer.apple.com/design/human-interface-guidelines/design-principles))
- **Forgiveness:** "Help people recover from mistakes... Build forgiveness into your design, and make it easy. Recovering from the unexpected shouldn't cost people their time or work." ([Design principles](https://developer.apple.com/design/human-interface-guidelines/design-principles))
- **Feedback:** "Provide clear feedback. Give people clear signals about what's happening as you use your app. Show when controls are available, indicate when content changes..." ([Design principles](https://developer.apple.com/design/human-interface-guidelines/design-principles), [Feedback](https://developer.apple.com/design/human-interface-guidelines/feedback))
- **Controller UI expectations:** "Map controller buttons to expected UI behavior... A activates a control; B cancels an action or returns to the previous screen; Left/right thumbstick moves selection; Directional pad moves selection; Menu opens game settings or pauses gameplay." ([Game controls](https://developer.apple.com/design/human-interface-guidelines/game-controls))
- **Multiple controllers:** "Support multiple connected controllers. If there are multiple controllers connected, use labels and glyphs that match the one that the player is actively using." and "Automatically detect whether a controller is paired. Instead of having players manually set up a physical game controller..." ([Game controls](https://developer.apple.com/design/human-interface-guidelines/game-controls))
- **Back and Home (tvOS):** "In almost all cases, open the parent of the current screen when people press the Back button. At the top level of an app or game, the parent is the Apple TV Home Screen... people press and hold the Back button to go to the Home Screen from any location." And: "Prefer using standard gestures to perform standard actions... Redefining or repurposing standard remote behaviors can cause confusion." ([Remotes](https://developer.apple.com/design/human-interface-guidelines/remotes))
- **Focus is the user's:** "Avoid changing focus without people's interaction." tvOS users rely on directional input from a remote or game controller to reach every onscreen element. ([Focus and selection](https://developer.apple.com/design/human-interface-guidelines/focus-and-selection))
- **Two controllers as one (optional aid):** Apple TV's Buddy Controller combines two controllers to play as one player, with one primary controller at a time. ([Apple Support](https://support.apple.com/guide/tv/use-a-game-controller-atvbc9f8f810/tvos))
- **Preserve context:** "Help people feel at home as your design adapts across platforms and configurations. Keep content and controls in consistent, predictable positions." ([Design principles](https://developer.apple.com/design/human-interface-guidelines/design-principles))

### Rules

11. **One control, one meaning on a screen.**
    *Prevents:* a button that is a hot cue when data exists and "back" (or anything else) when it does not — the 2026-12-27 HARP TV bug where B was hot cue 2 and, with no cue loaded yet or an overlay up, fell through to Escape and closed Spotify instead of staying in HARP TV.
    A screen labels what its buttons do; that label is a promise. On HARP Connect's Spotify screen the cue pads show **A, B, X, Y, ↑, ↓, ←, →**, so those buttons are cues 1..8 and nothing else. **No fall-through:** if the action is not available (no cue at that index yet, cues still being analysed, overlay up, wrong mode), the press does **nothing** (or gives a short reason). It must never fall through to another action. "No cue at index 1" is not "Escape".
    Test: for every data state (0..8 cues, loading, none) press every button; assert the only possible outcomes are its own action or nothing.

12. **Exit and Back are deliberate, never the working button.**
    *Prevents:* one press closing the app/screen or tearing down what the user is doing. (Apple: Back returns to the parent; leaving from anywhere is press-and-hold; redefining standard buttons causes confusion.)
    Back moves one level within the app; leaving the app/screen from its root is a separate, visible, deliberate control (a dedicated Back/View button, the on-screen Close/back chevron, the phone). When a screen assigns a conventional button to a direct action (B = hot cue 2 because the pad says B), **move Back to the dedicated Back/View button** and keep a visible way out. The cue/action button must never also be Back. Destructive actions (sign-out) take a second confirmation.
    Test: in every state, press every non-Back button; assert the screen stays open. Press Back; assert exactly one level (sheet closes before the screen).

13. **The overlay eats the first press, and only that press.**
    *Prevents:* a press over the idle visualizer / screensaver / dialog reaching the screen behind it, or the overlay staying up while the press closes the app.
    A modal overlay owns every input while it is visible: the first press dismisses it (or acts inside the sheet) and does **nothing behind it**, whatever widget happens to have focus. Enforce this at the shell's overlay layer, not only in the helper that sends keys (focus can be lost). The next press goes to the screen. Use a neutral key (no meaning on the TV) for remote dismissal so a missing guard is harmless.
    Test: with the overlay active, send every button; assert only dismiss happens and no underlying action fires.

14. **Same action on every input, and the same with 1 or 2 controllers.**
    *Prevents:* the Xbox pad, the G7 Pro, the phone or a keyboard doing different things; two controllers connected changing what a press does.
    Every input source is a peer: a press has the same meaning, speed and result whichever device sent it. The number of connected devices is never a mode the person must think about. The device used last owns shared state (last input wins); simultaneous sources combine with **max, never sum** (rule 7). Automatic detection only — no pairing/selection modes.
    Test: replay the same press sequence through each controller path (local `/dev/input/js*` pad, forwarded remote pad, phone, keyboard); assert identical server actions and screen state, with one controller and with two. Add a second pad mid-sequence: the first pad's result must not change.

15. **Adding or removing a device never changes the role of the one in your hands.**
    *Prevents:* unplugging the second controller turning the controller in your hand from mixer into FX pad — 2026-12-27 HARP//MXR: the Xbox pad alone was the FX pad (FxPadSolo), with the GameSir remote it was the mixer.
    Hot-plugging is invisible to the controller already in use: it keeps its role, focus and state. **One controller alone is always the full controller** (no FX-pad-only dead end). A second device adds a second role; it never re-defines the first. When only one is left, it becomes the full controller. Roles live in the app (device identity / last input), not in the controller or a pairing mode.
    Test: for every connect/disconnect sequence of 1 or 2 pads, assert the first pad's role is unchanged and a lone pad always gets the primary role.

16. **Preserve context across screens and devices.**
    *Prevents:* switching pad ↔ phone, closing a sheet, or reconnecting a pad losing where you were.
    Selection, focus, sheet, queue position and playback position stay as they were. A reconnect restores the same role; a different device continues the same task (rule 15).

17. **Feedback must match the press.**
    *Prevents:* a button that looks available doing nothing (people press harder, then think it froze), or a control changing something with no visible result.
    Only show controls that exist (a cue pad only for a real cue). A press that cannot act shows why or the control is not shown. A press that works gives immediate visual/haptic feedback (and the screen state updates within one frame). Passive status is calm; warnings that can lose work interrupt.

### The 2026-12-27 HARP TV / Spotify case (what these rules fixed)

- **Bug:** on the HARP Connect Spotify screen, hot cues were on A, B, X, Y and the D-pad, but the code fell through to the old action when no cue existed at that index (or an overlay was up): `B -> Escape -> back() -> hide() -> HARP TV home`. B was mapped as cue 2 on screen, so it was both a cue and an exit; with a fresh track (0-1 cues) or the idle visualizer on, B left the app. Both controllers (Xbox on the Server and the G7 Pro on the PC bridge) did the same thing because they share `/v1/pad`.
- **Fix (rules 11-14):** on the Spotify main screen the cue buttons are cues only, absence = no-op, never a key; Back/close is **View**; the idle visualizer consumes any press (shell guard + neutral `f12` dismissal); Menu = Spotify play/pause, LB/RB = previous/next, LT/RT = Spotify volume ±10; sheets keep arrow/Enter/Escape (`connect.ini ui=main|sheet|sound`), so the buttons never change meaning inside the app.
- **Fix (rule 15, HARP//MXR 1.5.9):** one pad alone is always the mixer (Xbox, GameSir remote or anything else); with two pads the forwarded GameSir (gyro) is the FX pad and the Xbox is the mixer; unplugging either never turns the remaining pad into FX-only; FxPadSolo is off on the Server.
- **Verification:** logic tests for every cue count, overlay, sheet and both front paths; headless pad test on the Server; live pad log + `/v1/pad` responses; roles tested for every connect/disconnect sequence. TV screen clicks by hand are the part a script cannot prove — say so.

## HARP//MXR reference numbers (source of truth: code)

| Thing | Value |
|---|---|
| Stick filter bound (full push) | ±0.72 of knob range → LP ≈ 650 Hz, HP ≈ 1.2 kHz |
| Knob / mouse filter end stop | full range, 180 Hz – 8 kHz |
| Stick filter make-up | +4 dB at low-pass edge, +2 dB at high-pass edge, soft curve, only while the stick spring is active |
| Stick filter deadzone / expo / smoothing | 0.22 / 0.6 / 60 ms |
| Radial deadzone: stick / trigger / FX pad | 0.15 / 0.08 / 0.20 (smoothstep on FX radius) |
| Axis lock dominance | ×1.25 |
| FX stack rule | max per deck, never sum |
| Rate controls (crossfader, EQ, fine filter) | speed = deflection² × max, exact stop at rest |
| Filter glide | 10 ms step |
| Controller roles (1 pad) | always controller 1 (mixer), any brand |
| Controller roles (2 pads) | forwarded GameSir G7 Pro = FX pad (motion FX); Xbox / other local pad = mixer |
| Unplugging a pad | remaining pad keeps its role; a lone FX pad becomes the mixer |
| FxPadSolo (config) | off on the HARP Server (1 and 2 controllers behave the same) |

Full table with where each value lives: [numbers.md](numbers.md). Navigation tests and the review pass: [input.md](input.md) and [checklist.md](checklist.md).

## When not to apply

- **On/off and step controls** — play/pause, cue pads, mode buttons, kill switches, preset select. A button press is a yes or a no, not an edge. (Part II still applies: that yes/no must mean one thing.)
- **Menu navigation, cursor movement, text entry** — there is no musical edge to keep; Part II's rules apply here.
- **A printed-scale absolute control the user explicitly wants full-range on a stick** (for example a performance kill-fader on the stick) — allowed, but say it is deliberate, keep a fast way back, and never mix it into the same curve as the bounded controls.
- **Latency or link problems** — if the sound feels wrong because frames arrive late, fix the link; no curve will hide it.
- **Haptics and rumble** — separate concern.

## Workflow

1. **Classify** the input: stick or gesture (bounded, spring or expression) vs knob/fader/encoder (full range) vs button (on/off) vs multi-device state. The classification decides which rules apply.
2. **Pick the target and the geometry**: which deck/parameter, which axis or direction, deadzone, axis lock; for a button, what the screen says it does and what Back/Exit is.
3. **Set the bound and the make-up**: start from the numbers above, then sweep the real song and check the edge is still a record and the middle stays within ±2 dB.
4. **Check the pure functions** with unit tests before touching audio: deadzone zero inside, bound at full tilt, sign preserved, monotonic, make-up 0 at rest and rising smoothly to its cap, hysteresis holds on noise. For navigation: assert the no-fall-through table for every button × every data state; the back-never-exits table; the overlay-dismiss table; the same-action-per-controller table; the role-stability table.
5. **Run the release and stack checks**, then **say what you did not test** (offline tests do not replace ears on real speakers or eyes on the real TV).

## Test protocol

Unit checks any agent can write for a new mapping:

1. `f(0) == 0` everywhere inside the deadzone (both easing and rate controls).
2. `|f(input)| <= bound` for every input up to full tilt; sign preserved; monotonic non-decreasing.
3. **Edge is not a cliff**: at the bound, a full-scale sine through the effect keeps at least half its energy relative to dry; the make-up at the bound equals the spec (+4 dB / +2 dB) within tolerance; make-up is 0 at rest and rises smoothly.
4. **Knob unaffected**: the knob path still reaches the end stop with the curve unchanged.
5. **Hysteresis**: feeding inputs that hover either side of the diagonal does not flip a held axis lock; a resting thumb does not move a latch.
6. **Stack**: two sources at 0.4 and 0.7 give 0.7, not 1.1.
7. **Release**: after the input returns to rest, the parameter returns to dry within about one glide and stays there.
8. **No fall-through**: for every button × every data state on the screen, only its labelled action or nothing fires; Back never exits on a non-Back button.
9. **Overlay**: every button while the overlay is up only dismisses it; no action behind it.
10. **Parity**: the same press through each controller path produces the same server action and screen state; 1 controller and 2 controllers give the same result.
11. **Role stability**: for every connect/disconnect sequence, an in-use controller keeps its role and a lone controller always gets the primary role.

The runnable version of this, plus a listening pass for the real device, is in [checklist.md](checklist.md). Worked input examples and tests: [input.md](input.md).

## Worked examples (short)

- **Bounded stick filter with make-up** — a stick's low-pass maps 0..1 → 0..0.72 of the knob's range; make-up gain follows the same spring, +4 dB at the edge. Push to the rim: the song stays recognisable, the top rolls off, the level does not drop. The knob still reaches 180 Hz. Full code: [examples.md](examples.md#1-bounded-stick-filter-with-make-up-gain).
- **A knob must still reach full range** — the same filter on a knob or MIDI CC is never bounded and never gets make-up; a knob at 100 % reaches the end stop. Full code: [examples.md](examples.md#2-a-knob-is-not-a-stick--full-range-stays-full-range).
- **A fader or encoder holds unity loudness at every position** — absolute position, smoothstep or deflection² rate, unity gain wherever it rests. Full code: [examples.md](examples.md#3-a-fader-or-encoder-holds-unity-loudness-at-every-position).
- **Cue button that only cues** — B is cue 2 per the pad glyph; no cue → nothing; Back is View; visualizer swallows the first press. Full pattern: [input.md](input.md#1-a-cue-button-that-only-cues).

## Failure gallery (what not to do)

- **Unbounded stick map**: stick → full DSP range, so the rim is near-silence and the player learns to hover.
- **Dropping level at the edge**: filter sweep with no make-up gain; the louder your expression, the quieter the music.
- **Stick and knob sharing one curve**: either the stick cannot leave the cliff or the knob cannot reach the end stop. Two paths, two curves.
- **No hysteresis on axis lock**: the lock flips near 45° and a push up for the filter jitters the crossfader.
- **Summing stacked gestures**: two fingers on one send add to 1.5 and clip, or add to a hole and mute.
- **Make-up left on the knob**: the knob's end stop gets +4 dB and clips; make-up follows the stick's spring only.
- **Rate creep at rest**: a sticky controller drifting because a resting thumb value is not exactly zero.
- **Spring with no glide**: snapping to dry clicks and cuts the tail; 60 ms glide sounds musical.
- **Fall-through button**: B is hot cue 2 when cues exist and Back when they do not; on a fresh track or over an overlay, one press exits the app (2026-12-27, HARP TV Spotify). Never let a missing action turn into a different action.
- **Overlay key leak**: the idle visualizer is up but a key still reaches the screen behind it and closes it. The overlay must own the first press at its own layer.
- **Role swap on hot-plug**: one controller alone is FX pad, two controllers make it mixer; plugging in a second pad changes what the pad in your hand does (2026-12-27, HARP//MXR).
- **FX-pad-only dead end**: the only connected pad is stuck in an FX role with no mixer role, so you can't mix with the one controller you picked up.
- **One input path only**: the phone works but the controller's media buttons go to TV CEC instead of Spotify; different inputs must reach the same action.

## References

- [numbers.md](numbers.md) — the full HARP//MXR numbers table with code locations and invariants, plus controller-role rules.
- [examples.md](examples.md) — three worked examples with code and what a test asserts.
- [input.md](input.md) — Part II in practice: HARP TV Spotify pad table, cue-button/no-fall-through tests, overlay rule, multi-controller role tests.
- [checklist.md](checklist.md) — the full review checklist and the listening pass before shipping a mapping.

*Built from the HARP//MXR mixer and HARP TV, where these numbers and rules ship. MIT licensed — use them, change the numbers for your DSP, keep the law.*
