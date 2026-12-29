# Worked examples

Three mappings from HARP//MXR, with the code shape and what a test asserts. C# syntax; port it to your language. The pure functions take processed stick input in −1..1 and return a bounded parameter.

## 1. Bounded stick filter with make-up gain

**Failure it prevents:** a full stick push mutes the song (unbounded filter) or drops its level (no make-up).

```csharp
public const double StickFilterMax = 0.72;                            // stick reaches 72 % of knob travel
public const double StickFilterLowPassMakeupDb = 4.0, StickFilterHighPassMakeupDb = 2.0;

// Sign-preserving expo curve with a second deadzone and a bound. maxDepth = StickFilterMax here.
public static double FilterCurve(double processed, double deadzone, double expo, double maxDepth = 1.0)
{
    if (processed == 0) return 0;
    double raw = StickDeadzone + Math.Abs(processed) * (1 - StickDeadzone);  // deadzone already rescaled in Stick()
    if (raw <= deadzone) return 0;
    double x = Math.Min(1, (raw - deadzone) / (1 - deadzone));              // rescale after deadzone: no jump
    double e = Math.Clamp(expo, 0, 1);
    return Math.Sign(processed) * Math.Clamp(maxDepth, 0, 1) * (e * x * x * x + (1 - e) * x);
}

// Loudness hold: 0 dB at rest, +4 dB at the low-pass bound, +2 dB at the high-pass bound, soft curve.
public static double FilterMakeupDb(double stickFilter)
{
    if (!double.IsFinite(stickFilter) || stickFilter == 0) return 0;
    double t = Math.Clamp(Math.Abs(stickFilter) / StickFilterMax, 0, 1);
    double a = t * t * (3 - 2 * t);                                          // smoothstep
    return stickFilter < 0 ? StickFilterLowPassMakeupDb * a : StickFilterHighPassMakeupDb * a;
}
```

Call site: the pad passes `StickFilterMax` as `maxDepth`; the make-up is folded into the deck's filter step as a linear gain `10^(dB/20)` glided at the filter's 10 ms step. Make-up is applied **only while the stick's spring pushes the filter** — the knob path and automatic sweeps never get it.

Numbers: deadzone `0.22`, expo `0.6`, smoothing `60 ms` → LP edge ≈ 650 Hz, HP edge ≈ 1.2 kHz.

What the tests assert:

- `|FilterCurve(v)| <= 0.72` for every `v` in −1..1; sign preserved; monotonic.
- `FilterCurve` is exactly 0 inside the deadzone.
- `FilterMakeupDb(0) == 0`; `FilterMakeupDb(-0.72) ≈ 4.0`; `FilterMakeupDb(+0.72) ≈ 2.0`; monotonic in between.
- A full-scale sine through the low-pass edge with make-up is within a couple of dB of dry; without the bound (knob end stop, 180 Hz) it is far quieter — the edge is a strong tonal extreme, not a cliff.

## 2. A knob is not a stick — full range stays full range

**Failure it prevents:** the stick bound is copied onto the knob (or the knob range is used for the stick), so the knob cannot reach the sound people expect from a knob.

```csharp
// HARP//MXR keeps the knob and the stick on separate paths that meet at the same parameter.
int knob = panel.Filter.Precise;        // knob / mouse: -100..100, full travel to the end stop (180 Hz .. 8 kHz)
double stickSpring = FilterCurve(padAxis, deadzone: 0.22, expo: 0.6, maxDepth: 0.72); // bounded offset -0.72..0.72
double target = Clamp(knob / 100.0 + stickSpring, -1, 1);  // knob may still reach the walls; stick only nudges
double makeUpDb = FilterMakeupDb(stickSpring);             // 0 dB unless the spring is pushing
```

In HARP//MXR the knob sets a latched fine value and the stick's bounded spring adds an offset on top of it; the knob can still reach the full end stop on its own. A knob at 100 % is the near-kill (180 Hz); a stick at its rim is ≈ 650 Hz. A MIDI CC is wired to the knob path, not the stick path: it has a printed ring and a mechanical stop, so it is never bounded and never made up.

What the tests assert:

- With the stick at rest, the knob at full travel reaches the end stop (180 Hz low-pass / 8 kHz high-pass); the knob path gets zero make-up at every position.
- With the knob at centre, the stick at the rim stops at the bounded edge (`0.72`), never the end stop.

## 3. A fader or encoder holds unity loudness at every position

**Failure it prevents:** a level control whose curve adds gain at some positions and removes it at others, so the song gets louder or quieter just by moving the fader.

An absolute fader (crossfader, deck trim, master) maps position to gain directly, with unity at its unity mark and no hidden make-up. An encoder is a rate control: speed grows with deflection squared, and it stops exactly at rest.

```csharp
// Absolute fader: gain in linear amplitude, unity (1.0) exactly at the marked position.
public static double FaderGain(double position, double min, double max)
    => min * Math.Pow(max / min, position);              // exponential taper, 1.0 at the unity mark

// Encoder / rate control: moves a value over time; exact zero at rest, remainder cleared on release.
public static double RateStep(double deflection, double maxStep, double dt)
{
    if (deflection == 0) return 0;                        // exact stop: no creep from a resting thumb
    double speed = deflection * deflection * maxStep;     // outer half is a sweep, small moves gentle
    return Math.Clamp(deflection, -1, 1) * speed * dt;
}
```

What the tests assert:

- `FaderGain(unityPosition, ...) == 1.0` within 1e-9; monotonic; endpoints equal `min` and `max`.
- At every position the fader gain is exactly what the taper says — no extra boost from any make-up path.
- `RateStep(0, ...) == 0`; `RateStep` is monotonic and bounded by `maxStep * dt`; sign preserved.
- After the control is released, the value stops (does not drift between frames).

---

All three follow the same law: the edge is a musical extreme at the same loudness, and only the fader changes level on purpose.
