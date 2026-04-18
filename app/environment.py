import yaml
import copy
import numpy as np
from datetime import datetime, timezone
import uuid
from pathlib import Path
from .grid import Grid
from .reward import DisasterOpsGrader, calculate_step_reward
from .actions import ActionType, ACTION_COSTS

class DisasterOpsEnv:
    def __init__(self, task_id: str, seed: int = 42):
        self.task_id = task_id
        self.seed = seed
        self.rng = np.random.default_rng(seed)
        self.episode_id = str(uuid.uuid4())
        
        # Load config
        config_path = Path(f"tasks/{task_id}.yaml")
        if not config_path.exists():
            raise ValueError(f"Task config not found: {config_path}")
        with open(config_path, "r") as f:
            self.config = yaml.safe_load(f)
            
        self.max_steps = self.config.get("max_steps", 50)
        self.base_budget = self.config.get("budget", 1000)
        self.base_resources = self.config.get("resources", {})
        self.fog_of_war_enabled = self.config.get("fog_of_war", False)
        
        self.grid = None
        self.budget = 0.0
        self.resources = {}
        self.step_count = 0
        self.done = False
        self.logs = []
        self.grader = None

    def _log_event(self, event_type: str, data: dict):
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "episode_id": self.episode_id,
            "event": event_type,
            "step": self.step_count,
            "data": data
        }
        self.logs.append(log_entry)

    def reset(self) -> dict:
        self.rng = np.random.default_rng(self.seed)
        self.grid = Grid(rng=self.rng)
        self.budget = float(self.base_budget)
        self.resources = copy.deepcopy(self.base_resources)
        self.step_count = 0
        self.done = False
        
        initial_fires = self.config.get("initial_fires", 2)
        initial_casualties = self.config.get("initial_casualties", 2)
        
        fire_locations = set()
        while len(fire_locations) < initial_fires:
            fire_locations.add((int(self.rng.integers(0, 10)), int(self.rng.integers(0, 10))))
        for i, j in fire_locations:
            self.grid.zones[i][j].fire_spread = 0.6
            
        cas_locations = set()
        while len(cas_locations) < initial_casualties:
            cas_locations.add((int(self.rng.integers(0, 10)), int(self.rng.integers(0, 10))))
        for i, j in cas_locations:
            self.grid.zones[i][j].casualty_count = 8
            
        self.grader = DisasterOpsGrader(initial_casualty_zones=initial_casualties, max_steps=self.max_steps)
        self.grader.total_fire_zones_encountered = initial_fires
        
        obs = self._get_observation()
        self._log_event("START", {"task": self.task_id, "seed": self.seed})
        return obs

    def _get_observation(self) -> dict:
        obs = {
            "grid": self.grid.to_observation(self.fog_of_war_enabled),
            "resources": self.resources,
            "budget": self.budget,
            "step": self.step_count
        }
        if self.fog_of_war_enabled:
            obs["fog_of_war"] = self.grid.get_fog_of_war()
        return obs

    def step(self, action: dict) -> tuple[dict, float, bool, dict]:
        if self.done:
             return self._get_observation(), 0.0, True, {"error": "Episode already finished"}

        self.step_count += 1
        
        action_type = action.get("type", "")
        params = action.get("params", {})
        
        # Validation & Costs
        reward = 0.0
        budget_spent = 0.0
        coordination_bonus = 0.0
        is_valid = False
        
        try:
            a_enum = ActionType(action_type)
            cost = ACTION_COSTS[a_enum]
            if self.budget >= cost:
                # Apply action effects to grid
                if a_enum == ActionType.DEPLOY_UNIT:
                    ux, uy = params["zone_x"], params["zone_y"]
                    utype = params["unit_type"]
                    res_key = utype + "s" if utype != "police" else "police"
                    if self.resources.get(res_key, 0) > 0:
                        self.resources[res_key] -= 1
                        self.grid.zones[ux][uy].resources_deployed.append(utype)
                        self.resources["total_resources_deployed"] = self.resources.get("total_resources_deployed", 0) + 1
                        self.grader.total_resources_deployed += 1
                        is_valid = True
                        budget_spent = cost
                elif a_enum == ActionType.EVACUATE:
                    ux, uy = params["zone_x"], params["zone_y"]
                    if not self.grid.zones[ux][uy].is_evacuated:
                        self.grid.zones[ux][uy].is_evacuated = True
                        if self.grid.zones[ux][uy].casualty_count < 20: # Example logic for coord bonus
                            pass 
                        is_valid = True
                        budget_spent = cost
                elif a_enum == ActionType.REQUEST_AID:
                     # Delay ignoring for simple baseline since it asks step-based effects
                     self.resources["fire_trucks"] = self.resources.get("fire_trucks", 0) + 2
                     self.grader.requested_aid_before_out = True
                     is_valid = True
                     budget_spent = cost
                elif a_enum == ActionType.ESTABLISH_ICP:
                    ux, uy = params["zone_x"], params["zone_y"]
                    self.grid.zones[ux][uy].has_icp = True
                    if 3 <= ux <= 6 and 3 <= uy <= 6:
                        self.grader.established_icp_central = True
                    is_valid = True
                    budget_spent = cost
                elif a_enum == ActionType.REDIRECT_MEDEVAC:
                    ux, uy = params["zone_x"], params["zone_y"]
                    if self.resources.get("helicopters", 0) > 0:
                        self.grid.zones[ux][uy].casualty_count = max(0, self.grid.zones[ux][uy].casualty_count - 10)
                    is_valid = True
                    budget_spent = cost
                elif a_enum == ActionType.DECLARE_SHORTAGE:
                    is_valid = True
                    budget_spent = cost

        except ValueError:
            pass # Invalid action type
        except KeyError:
            pass # Missing param
        except IndexError:
            pass # Out of bounds grid

        if not is_valid:
            reward = -1.0
            
        if is_valid:
            self.budget -= budget_spent

        # Evolve grid state
        # Track pre-state
        pre_casualties = sum(z.casualty_count for r in self.grid.zones for z in r)
        pre_fire_zones = sum(1 for r in self.grid.zones for z in r if z.fire_spread > 0)
        
        self.grid.spread_fire()
        self.grid.update_casualties()
        
        # infrastructure damage
        for r in self.grid.zones:
            for z in r:
                if z.fire_spread > 0:
                    z.infrastructure_damage = min(1.0, z.infrastructure_damage + 0.05)

        post_casualties = sum(z.casualty_count for r in self.grid.zones for z in r)
        post_fire_zones = sum(1 for r in self.grid.zones for z in r if z.fire_spread > 0)
        
        casualties_added = max(0, post_casualties - pre_casualties)
        zones_cleared = max(0, pre_fire_zones - post_fire_zones)

        # Update grader tracking
        self.grader.update_step(self.grid, action, casualties_added, zones_cleared)
        self.grader.total_fire_zones_encountered += max(0, post_fire_zones - pre_fire_zones)

        if is_valid:
            reward = calculate_step_reward(casualties_added, zones_cleared, budget_spent, coordination_bonus)

        # Check termination
        if self.step_count >= self.max_steps or self.budget <= 0:
            self.done = True
        elif sum(1 for r in self.grid.zones for z in r if z.fire_spread > 0) == 0:
             self.done = True # All fires out
             
        # Add simult features if needed based on task configs
        sim_events = self.config.get("simultaneous_events", [])
        for evt in sim_events:
            if evt["step_trigger"] == self.step_count:
                if evt["type"] == "chemical_spill":
                    cx, cy = evt["zone"]
                    self.grid.zones[cx][cy].infrastructure_damage = 1.0
                    self.grid.zones[cx][cy].casualty_count += 10
                elif evt["type"] == "aftershock":
                    pass # generic effect

        obs = self._get_observation()
        
        self._log_event("STEP", {"action": action, "reward": reward})
        if self.done:
            self._log_event("END", {"final_score": self.get_score()})

        info = {
            "score_breakdown": self.grader.get_score_breakdown(),
            "valid_action": is_valid
        }
            
        return obs, reward, self.done, info

    def get_score(self) -> float:
        if not self.grader:
            return 0.0
        return self.grader.get_final_score()
