from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any
import numpy as np

@dataclass
class Zone:
    x: int
    y: int
    casualty_count: int = 0        # 0-50
    fire_spread: float = 0.0       # 0.0-1.0
    infrastructure_damage: float = 0.0  # 0.0-1.0
    resources_deployed: List[str] = field(default_factory=list)
    is_evacuated: bool = False
    has_icp: bool = False

class Grid:
    def __init__(self, rng: np.random.Generator):
        self.rng = rng
        self.zones: List[List[Zone]] = [
            [Zone(x=j, y=i) for j in range(10)] for i in range(10)
        ]

    def spread_fire(self):
        # 1. Stochastic fire spreading
        # For each zone with fire_spread > 0.3, adjacent zones get 15% chance
        new_spreads = np.zeros((10, 10))
        for i in range(10):
            for j in range(10):
                zone = self.zones[i][j]
                if zone.fire_spread > 0.3:
                    # check adjacent
                    for di, dj in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                        ni, nj = i + di, j + dj
                        if 0 <= ni < 10 and 0 <= nj < 10:
                            if self.rng.random() < 0.15:
                                new_spreads[ni][nj] += 0.2
        
        for i in range(10):
            for j in range(10):
                zone = self.zones[i][j]
                zone.fire_spread = min(1.0, zone.fire_spread + new_spreads[i][j])
                
                # 2. Fire increases 0.05/step if burning
                if zone.fire_spread > 0.0:
                    zone.fire_spread = min(1.0, zone.fire_spread + 0.05)
                
                # 3. Fire suppressed if 2+ fire trucks deployed
                if zone.resources_deployed.count("fire_truck") >= 2:
                    zone.fire_spread = max(0.0, zone.fire_spread - 0.1)

    def update_casualties(self):
        for i in range(10):
            for j in range(10):
                zone = self.zones[i][j]
                
                if zone.is_evacuated:
                    pass # casualties stop increasing
                else:
                    if zone.fire_spread > 0.5:
                        zone.casualty_count += int(self.rng.integers(1, 4)) # randint(1, 3) inclusive
                
                # Paramedics
                if "paramedic" in zone.resources_deployed:
                    zone.casualty_count = max(0, zone.casualty_count - 2)
                
                zone.casualty_count = min(50, zone.casualty_count)

    def get_fog_of_war(self):
        visible = np.zeros((10, 10), dtype=bool)
        for i in range(10):
            for j in range(10):
                zone = self.zones[i][j]
                if len(zone.resources_deployed) > 0:
                    # Manhattan distance <= 2
                    for ni in range(max(0, i-2), min(10, i+3)):
                        for nj in range(max(0, j-2), min(10, j+3)):
                            if abs(ni - i) + abs(nj - j) <= 2:
                                visible[ni][nj] = True
        return visible.astype(int).tolist()

    def to_observation(self, fog_enabled: bool) -> List[List[Dict[str, Any]]]:
        obs = []
        visible = self.get_fog_of_war()
        for i in range(10):
            row = []
            for j in range(10):
                zone = self.zones[i][j]
                data = asdict(zone)
                if fog_enabled and not visible[i][j]:
                    # Obfuscate if fog of war is enabled and invisible
                    data['casualty_count'] = -1
                    data['fire_spread'] = -1.0
                    data['infrastructure_damage'] = -1.0
                row.append(data)
            obs.append(row)
        return obs
