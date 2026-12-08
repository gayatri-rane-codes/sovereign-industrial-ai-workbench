"""Industrial asset definitions and nominal operating envelopes."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MetricEnvelope:
    """Nominal operating bounds and engineering units for a single metric."""

    unit: str
    nominal: float
    min_value: float
    max_value: float
    critical_high: float
    critical_low: float | None = None


@dataclass(frozen=True)
class AssetSpec:
    """Immutable specification of a simulated industrial asset."""

    asset_id: str
    name: str
    asset_type: str
    line: str
    metrics: dict[str, MetricEnvelope]


ASSETS: dict[str, AssetSpec] = {
    "TURB-01": AssetSpec(
        asset_id="TURB-01",
        name="Primary Steam Turbine 01",
        asset_type="steam_turbine",
        line="LINE-A",
        metrics={
            "temperature_c": MetricEnvelope("C", 485.0, 420.0, 520.0, 565.0, 380.0),
            "vibration_mm_s": MetricEnvelope("mm/s", 2.1, 0.5, 4.5, 7.5, 0.0),
            "rpm": MetricEnvelope("rpm", 3600.0, 3450.0, 3700.0, 3900.0, 3100.0),
            "bearing_oil_temp_c": MetricEnvelope("C", 58.0, 45.0, 70.0, 88.0, 35.0),
        },
    ),
    "PUMP-02": AssetSpec(
        asset_id="PUMP-02",
        name="Feedwater Centrifugal Pump 02",
        asset_type="centrifugal_pump",
        line="LINE-A",
        metrics={
            "flow_rate_m3_h": MetricEnvelope("m3/h", 240.0, 180.0, 290.0, 340.0, 110.0),
            "discharge_pressure_bar": MetricEnvelope("bar", 42.0, 35.0, 48.0, 56.0, 24.0),
            "motor_current_a": MetricEnvelope("A", 118.0, 90.0, 140.0, 175.0, 60.0),
            "vibration_mm_s": MetricEnvelope("mm/s", 1.8, 0.4, 3.8, 6.8, 0.0),
        },
    ),
    "COMP-03": AssetSpec(
        asset_id="COMP-03",
        name="Plant Air Reciprocating Compressor 03",
        asset_type="air_compressor",
        line="LINE-B",
        metrics={
            "discharge_pressure_bar": MetricEnvelope("bar", 8.2, 7.0, 9.2, 10.8, 5.5),
            "discharge_temp_c": MetricEnvelope("C", 132.0, 105.0, 155.0, 185.0, 80.0),
            "motor_current_a": MetricEnvelope("A", 94.0, 75.0, 112.0, 142.0, 50.0),
            "vibration_mm_s": MetricEnvelope("mm/s", 2.6, 0.8, 4.8, 8.0, 0.0),
        },
    ),
    "CHLR-04": AssetSpec(
        asset_id="CHLR-04",
        name="Process Chiller Unit 04",
        asset_type="industrial_chiller",
        line="LINE-B",
        metrics={
            "supply_temp_c": MetricEnvelope("C", 7.2, 5.0, 10.0, 15.5, 2.0),
            "return_temp_c": MetricEnvelope("C", 12.4, 9.5, 15.5, 21.0, 5.0),
            "compressor_current_a": MetricEnvelope("A", 82.0, 62.0, 102.0, 130.0, 40.0),
            "condenser_pressure_bar": MetricEnvelope("bar", 14.5, 11.5, 17.5, 22.0, 8.0),
        },
    ),
}
