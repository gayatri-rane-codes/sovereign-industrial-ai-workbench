"""Simulator capability and configuration status helpers."""

from dataclasses import dataclass

from app.simulator.assets import ASSETS
from app.simulator.scenarios import SCENARIOS


@dataclass(frozen=True)
class SimulatorStatus:
    """Summary metadata describing the deterministic simulator."""

    engine: str
    deterministic: bool
    asset_count: int
    assets: list[str]
    scenarios: list[str]


def get_simulator_status() -> SimulatorStatus:
    """Return current static capability metadata for the simulator."""
    return SimulatorStatus(
        engine="hash-sha256-pure-python",
        deterministic=True,
        asset_count=len(ASSETS),
        assets=sorted(ASSETS.keys()),
        scenarios=[mode.value for mode in SCENARIOS.keys()],
    )
