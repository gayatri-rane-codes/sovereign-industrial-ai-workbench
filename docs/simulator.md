# Industrial Telemetry Simulator

## Assets and Sensor Thresholds

Tracked assets and sensors (`temperature` in `C`, `vibration` in `mm/s`, `pressure` in `bar`, `rpm`, `motor_current` in `A`):

| Machine ID | Type | Sensor | Nominal | Normal Band (+/-) | WARNING | CRITICAL | Direction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CNC-001 | CNC machine | temperature | 44.0 C | 2.5 | 58.0 C | 72.0 C | higher_is_worse |
| CNC-001 | CNC machine | vibration | 1.4 mm/s | 0.25 | 3.2 mm/s | 5.5 mm/s | higher_is_worse |
| CNC-001 | CNC machine | pressure | 6.2 bar | 0.35 | 4.8 bar | 3.5 bar | lower_is_worse |
| CNC-001 | CNC machine | rpm | 12000.0 rpm | 250.0 | 14200.0 rpm | 16000.0 rpm | higher_is_worse |
| CNC-001 | CNC machine | motor_current | 18.0 A | 1.0 | 24.0 A | 30.0 A | higher_is_worse |
| CNC-002 | CNC machine | temperature | 46.5 C | 2.8 | 60.0 C | 75.0 C | higher_is_worse |
| CNC-002 | CNC machine | vibration | 1.6 mm/s | 0.30 | 3.6 mm/s | 6.0 mm/s | higher_is_worse |
| CNC-002 | CNC machine | pressure | 6.0 bar | 0.30 | 4.6 bar | 3.3 bar | lower_is_worse |
| CNC-002 | CNC machine | rpm | 10000.0 rpm | 220.0 | 12000.0 rpm | 13800.0 rpm | higher_is_worse |
| CNC-002 | CNC machine | motor_current | 21.0 A | 1.2 | 28.0 A | 35.0 A | higher_is_worse |
| PRESS-001 | hydraulic press | temperature | 52.0 C | 3.0 | 68.0 C | 84.0 C | higher_is_worse |
| PRESS-001 | hydraulic press | vibration | 2.5 mm/s | 0.40 | 5.2 mm/s | 8.5 mm/s | higher_is_worse |
| PRESS-001 | hydraulic press | pressure | 180.0 bar | 6.0 | 135.0 bar | 95.0 bar | lower_is_worse |
| PRESS-001 | hydraulic press | rpm | 1450.0 rpm | 35.0 | 1720.0 rpm | 1950.0 rpm | higher_is_worse |
| PRESS-001 | hydraulic press | motor_current | 65.0 A | 3.0 | 86.0 A | 108.0 A | higher_is_worse |
| PUMP-001 | centrifugal pump | temperature | 48.0 C | 2.4 | 63.0 C | 78.0 C | higher_is_worse |
| PUMP-001 | centrifugal pump | vibration | 1.9 mm/s | 0.30 | 4.2 mm/s | 7.0 mm/s | higher_is_worse |
| PUMP-001 | centrifugal pump | pressure | 28.0 bar | 1.2 | 20.0 bar | 14.0 bar | lower_is_worse |
| PUMP-001 | centrifugal pump | rpm | 2950.0 rpm | 60.0 | 3450.0 rpm | 3900.0 rpm | higher_is_worse |
| PUMP-001 | centrifugal pump | motor_current | 42.0 A | 2.0 | 56.0 A | 70.0 A | higher_is_worse |
| MOTOR-001 | induction motor | temperature | 55.0 C | 2.8 | 72.0 C | 90.0 C | higher_is_worse |
| MOTOR-001 | induction motor | vibration | 1.7 mm/s | 0.28 | 3.8 mm/s | 6.4 mm/s | higher_is_worse |
| MOTOR-001 | induction motor | pressure | 4.5 bar | 0.25 | 3.3 bar | 2.2 bar | lower_is_worse |
| MOTOR-001 | induction motor | rpm | 1480.0 rpm | 30.0 | 1740.0 rpm | 1980.0 rpm | higher_is_worse |
| MOTOR-001 | induction motor | motor_current | 50.0 A | 2.5 | 68.0 A | 86.0 A | higher_is_worse |

## Scenario Signatures

Fault ramps begin at `scenario_start_tick` and reach full ramp over `ramp_ticks = 20` ticks (`p = min(max((tick - scenario_start_tick) / 20, 0), 1)`):

- `NORMAL`: Affected sensors: none. Ramp shape: none over ticks. Final multiple of nominal: `1.0x` across all sensors.
- `OVERHEATING`: Affected sensors: `temperature` (primary) and `motor_current` (secondary). Ramp shape: `temperature` ramps quadratically (`p^2`) over ticks while `motor_current` rises linearly (`p`). Final multiple of nominal: `temperature = 1.75x`, `motor_current = 1.12x` (other sensors `1.0x`).
- `HIGH_VIBRATION`: Affected sensors: `vibration`. Ramp shape: linear (`p`) over ticks. Final multiple of nominal: `vibration = 4.20x` (other sensors `1.0x`).
- `LOW_PRESSURE`: Affected sensors: `pressure`. Ramp shape: quadratic drop (`1 - (1 - 0.35) * p^2`) over ticks. Final multiple of nominal: `pressure = 0.35x` (other sensors `1.0x`).
- `MOTOR_OVERCURRENT`: Affected sensors: `motor_current` (primary) and `rpm` (secondary). Ramp shape: `motor_current` ramps linearly (`p`) and `rpm` dips linearly (`p`) over ticks. Final multiple of nominal: `motor_current = 1.80x`, `rpm = 0.94x` (other sensors `1.0x`).
- `COMBINED_OVERHEATING_VIBRATION`: Affected sensors: `temperature` and `vibration` only. Ramp shape: `temperature` ramps quadratically (`p^2`) and `vibration` ramps linearly (`p`) over ticks. Final multiple of nominal: `temperature = 1.75x`, `vibration = 4.20x` (other sensors `1.0x`).
