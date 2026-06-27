# Self-Balancing Robot — Full Build Plan

The ambitious end-goal this repo's MCP tooling serves: a two-wheeled, inverted-pendulum
self-balancing robot, designed and manufactured with an AI-in-the-loop workflow
(**ideation → design → manufacturing → firmware → tuning**). Hardware on hand: **N20 gear
motors**, **MPU-6050 IMU**.

This is the product plan; `plan-and-progress.md` tracks the MCP-tooling test that feeds it.

---

## 1. System overview

A two-wheel balancer is an inverted pendulum: the IMU senses tilt, a control loop drives the
wheels to keep the center of mass above the axle. Three coupled control objectives:
**balance** (stay upright), **velocity/position** (don't drift), and **yaw** (steering).

```
MPU-6050 ──I²C──► MCU ──PWM/DIR──► motor driver ──► N20 motors ──► wheels
   ▲ tilt/gyro      │ control loop                         │
   └──────── encoders (optional, wheel odometry) ◄─────────┘
```

## 2. Bill of materials (target)

| Subsystem | Part | Notes |
|---|---|---|
| Actuation | 2× **N20 gear motor** (have) | pick ratio for torque vs speed; ~100–300 RPM range. Encoder versions strongly preferred for velocity control |
| Sensing | **MPU-6050** (have) | 6-axis; tilt via accel+gyro fusion |
| MCU | **ESP32** (recommended) | dual-core, fast I²C, BT/WiFi telemetry for AI-assisted tuning; Arduino-class alt: ATmega/RP2040 |
| Motor driver | **TB6612FNG** (rec) or DRV8833 | dual H-bridge, handles N20 stall current with margin |
| Power | **2S LiPo (7.4 V)** + 5V/3.3V regulators | size for runtime; add a buck for logic |
| Wheels | 3D-printed hub + TPU tire, or off-the-shelf to fit N20 3 mm D-shaft | grip matters for balance |
| Frame | 3D-printed chassis, ≥2 decks on standoffs | mass high & narrow improves controllability |
| Misc | power switch, fuse, JST/Dupont, M2/M3 hardware, encoders if not integrated | |

## 3. Mechanical design (FreeCAD MCP — Phase A of this repo)

Design parametric, printable parts; iterate visually via `get_view`; export STL → slice.
- **Motor mount brackets** — clamp N20 (body ≈12×10×24 mm, 3 mm D-shaft), 2× M1.6 face holes
  + chassis tabs. *(This is the repo's first test artifact.)*
- **Chassis decks** — bottom deck (motors + driver + battery low for low CoM), top deck (MCU +
  IMU); standoff holes; cable pass-throughs.
- **IMU mount** — rigid, vibration-damped, axis aligned to robot frame (critical for clean tilt).
- **Wheel hubs** — D-shaft bore + set-screw; TPU tire or press-fit O-ring for grip.
- **Battery cradle** — placed low/central.
- Print guidance: PETG/PLA, 3–4 perimeters on brackets, design for FDM (avoid steep overhangs).
- Export STEP for assembly checks; STL for slicing. Validate fit virtually before printing.

## 4. Electronics design (KiCad MCP — Phase B of this repo)

Capture schematic (AI guides pinouts/decoupling), then validate via MCP (ERC/BOM/DRC/gerbers).
- **Schematic**: ESP32 + MPU-6050 (I²C, with pull-ups + decoupling) + TB6612FNG (PWMA/AIN,
  PWMB/BIN) + 2S power tree (battery → buck 5V → 3.3V) + motor connectors + encoder headers +
  programming/USB-UART + status LED + switch/fuse.
- **PCB**: 2-layer, motor-driver power traces sized for stall current, ground pour, keep IMU
  away from switching noise; mounting holes matched to the 3D-printed deck.
- **Outputs**: ERC clean → BOM → gerbers/drill for fab. (Authoring via IPC API = experimental;
  expect to draw the schematic in the GUI and lean on MCP for validation + manufacturing files.)

## 5. Firmware & control

- **Sensor fusion**: complementary filter (start simple) or Mahony/Kalman → tilt angle from
  accel (low-freq) + gyro (high-freq). Calibrate gyro bias; low-pass the accel.
- **Control law**: cascaded PID —
  - inner **angle PID** (setpoint ≈ balance angle) → motor torque;
  - outer **velocity/position PID** (from encoders) nudges the angle setpoint to stop drift;
  - separate **yaw** channel for steering (differential PWM).
- **Loop**: fixed timestep (e.g. 200–500 Hz) on a timer ISR; PWM motor output with deadband
  compensation for N20 static friction; safety cutoff if |tilt| > ~45°.
- **Telemetry/tuning**: stream angle/PID terms over WiFi/serial; AI assists PID tuning by
  analyzing step responses (overshoot/settling) and proposing gain changes.
- Stack: Arduino-ESP32 or ESP-IDF; libraries for MPU-6050 (DMP optional) + encoder counting.

## 6. Manufacturing & assembly

1. Slice STLs (SuperSlicer) → print chassis/brackets/wheels; iterate fit.
2. Fab PCB from gerbers (or hand-wire a prototype on perfboard first).
3. Assemble: motors→brackets→bottom deck; driver+battery low; MCU+IMU on top deck; wire harness.
4. Bring-up: power tree → I²C scan (find MPU-6050) → motor direction test → encoder counts.

## 7. Bring-up & tuning sequence

1. Verify IMU tilt reading (tilt by hand, watch angle).
2. Open-loop motor + direction sanity.
3. Close inner angle loop; tune P→D→I on a soft surface, robot held.
4. Add velocity/position outer loop to kill drift.
5. Add yaw/steering; optional remote (BT/WiFi).
6. AI-assisted iteration: log responses → propose gain/mechanical changes → reprint/retune.

## 8. AI-workflow milestones (ties back to this repo)

- **Ideation**: requirements, geometry/CoM trade-offs, component selection (chat).
- **Design**: FreeCAD MCP for mechanics, KiCad MCP for electronics, both AI-driven + validated.
- **Manufacturing**: STL→slice→print; gerbers→fab.
- **Firmware/tuning**: AI assists control design + closed-loop PID tuning from telemetry.

## 9. Risks

- IMU noise/vibration → bad tilt; mount rigidly, filter, isolate from motors.
- N20 backlash/friction & no encoders → drift; prefer encoder motors, add deadband comp.
- Center of mass too low/wide → sluggish or unstable; tune geometry.
- Power sag under stall → brownouts; size battery/regulators with margin.
- KiCad authoring immaturity → plan to draw schematic in GUI, automate validation/outputs.
