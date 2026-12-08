"""Asset specifications and sensor thresholds for the industrial telemetry simulator."""

from pydantic import BaseModel, ConfigDict, Field

SENSORS: tuple[str, ...] = (
    "temperature",
    "vibration",
    "pressure",
    "rpm",
    "motor_current",
)


class SensorThresholds(BaseModel):
    """Nominal operating value, normal half-band, and WARNING/CRITICAL limits."""

    model_config = ConfigDict(frozen=True)

    unit: str = Field(min_length=1)
    nominal: float
    normal_band: float = Field(gt=0.0)
    warning_threshold: float
    critical_threshold: float
    higher_is_worse: bool = True
    min_physical: float
    max_physical: float


class AssetSpec(BaseModel):
    """Immutable specification of a simulated industrial machine."""

    model_config = ConfigDict(frozen=True)

    machine_id: str = Field(min_length=1)
    machine_type: str = Field(min_length=1)
    sensors: dict[str, SensorThresholds]


ASSETS: dict[str, AssetSpec] = {
    "CNC-001": AssetSpec(
        machine_id="CNC-001",
        machine_type="CNC machine",
        sensors={
            "temperature": SensorThresholds(
                unit="C",
                nominal=44.0,
                normal_band=2.5,
                warning_threshold=58.0,
                critical_threshold=72.0,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=180.0,
            ),
            "vibration": SensorThresholds(
                unit="mm/s",
                nominal=1.4,
                normal_band=0.25,
                warning_threshold=3.2,
                critical_threshold=5.5,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=40.0,
            ),
            "pressure": SensorThresholds(
                unit="bar",
                nominal=6.2,
                normal_band=0.35,
                warning_threshold=4.8,
                critical_threshold=3.5,
                higher_is_worse=False,
                min_physical=0.0,
                max_physical=20.0,
            ),
            "rpm": SensorThresholds(
                unit="rpm",
                nominal=12000.0,
                normal_band=250.0,
                warning_threshold=14200.0,
                critical_threshold=16000.0,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=30000.0,
            ),
            "motor_current": SensorThresholds(
                unit="A",
                nominal=18.0,
                normal_band=1.0,
                warning_threshold=24.0,
                critical_threshold=30.0,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=120.0,
            ),
        },
    ),
    "CNC-002": AssetSpec(
        machine_id="CNC-002",
        machine_type="CNC machine",
        sensors={
            "temperature": SensorThresholds(
                unit="C",
                nominal=46.5,
                normal_band=2.8,
                warning_threshold=60.0,
                critical_threshold=75.0,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=180.0,
            ),
            "vibration": SensorThresholds(
                unit="mm/s",
                nominal=1.6,
                normal_band=0.30,
                warning_threshold=3.6,
                critical_threshold=6.0,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=40.0,
            ),
            "pressure": SensorThresholds(
                unit="bar",
                nominal=6.0,
                normal_band=0.30,
                warning_threshold=4.6,
                critical_threshold=3.3,
                higher_is_worse=False,
                min_physical=0.0,
                max_physical=20.0,
            ),
            "rpm": SensorThresholds(
                unit="rpm",
                nominal=10000.0,
                normal_band=220.0,
                warning_threshold=12000.0,
                critical_threshold=13800.0,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=30000.0,
            ),
            "motor_current": SensorThresholds(
                unit="A",
                nominal=21.0,
                normal_band=1.2,
                warning_threshold=28.0,
                critical_threshold=35.0,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=120.0,
            ),
        },
    ),
    "PRESS-001": AssetSpec(
        machine_id="PRESS-001",
        machine_type="hydraulic press",
        sensors={
            "temperature": SensorThresholds(
                unit="C",
                nominal=52.0,
                normal_band=3.0,
                warning_threshold=68.0,
                critical_threshold=84.0,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=200.0,
            ),
            "vibration": SensorThresholds(
                unit="mm/s",
                nominal=2.5,
                normal_band=0.40,
                warning_threshold=5.2,
                critical_threshold=8.5,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=50.0,
            ),
            "pressure": SensorThresholds(
                unit="bar",
                nominal=180.0,
                normal_band=6.0,
                warning_threshold=135.0,
                critical_threshold=95.0,
                higher_is_worse=False,
                min_physical=0.0,
                max_physical=400.0,
            ),
            "rpm": SensorThresholds(
                unit="rpm",
                nominal=1450.0,
                normal_band=35.0,
                warning_threshold=1720.0,
                critical_threshold=1950.0,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=6000.0,
            ),
            "motor_current": SensorThresholds(
                unit="A",
                nominal=65.0,
                normal_band=3.0,
                warning_threshold=86.0,
                critical_threshold=108.0,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=300.0,
            ),
        },
    ),
    "PUMP-001": AssetSpec(
        machine_id="PUMP-001",
        machine_type="centrifugal pump",
        sensors={
            "temperature": SensorThresholds(
                unit="C",
                nominal=48.0,
                normal_band=2.4,
                warning_threshold=63.0,
                critical_threshold=78.0,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=180.0,
            ),
            "vibration": SensorThresholds(
                unit="mm/s",
                nominal=1.9,
                normal_band=0.30,
                warning_threshold=4.2,
                critical_threshold=7.0,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=40.0,
            ),
            "pressure": SensorThresholds(
                unit="bar",
                nominal=28.0,
                normal_band=1.2,
                warning_threshold=20.0,
                critical_threshold=14.0,
                higher_is_worse=False,
                min_physical=0.0,
                max_physical=100.0,
            ),
            "rpm": SensorThresholds(
                unit="rpm",
                nominal=2950.0,
                normal_band=60.0,
                warning_threshold=3450.0,
                critical_threshold=3900.0,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=10000.0,
            ),
            "motor_current": SensorThresholds(
                unit="A",
                nominal=42.0,
                normal_band=2.0,
                warning_threshold=56.0,
                critical_threshold=70.0,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=250.0,
            ),
        },
    ),
    "MOTOR-001": AssetSpec(
        machine_id="MOTOR-001",
        machine_type="induction motor",
        sensors={
            "temperature": SensorThresholds(
                unit="C",
                nominal=55.0,
                normal_band=2.8,
                warning_threshold=72.0,
                critical_threshold=90.0,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=220.0,
            ),
            "vibration": SensorThresholds(
                unit="mm/s",
                nominal=1.7,
                normal_band=0.28,
                warning_threshold=3.8,
                critical_threshold=6.4,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=40.0,
            ),
            "pressure": SensorThresholds(
                unit="bar",
                nominal=4.5,
                normal_band=0.25,
                warning_threshold=3.3,
                critical_threshold=2.2,
                higher_is_worse=False,
                min_physical=0.0,
                max_physical=20.0,
            ),
            "rpm": SensorThresholds(
                unit="rpm",
                nominal=1480.0,
                normal_band=30.0,
                warning_threshold=1740.0,
                critical_threshold=1980.0,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=6000.0,
            ),
            "motor_current": SensorThresholds(
                unit="A",
                nominal=50.0,
                normal_band=2.5,
                warning_threshold=68.0,
                critical_threshold=86.0,
                higher_is_worse=True,
                min_physical=0.0,
                max_physical=250.0,
            ),
        },
    ),
}
