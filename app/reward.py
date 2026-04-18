class SurvivalRubric:
    def __init__(self, initial_casualty_zones: int, max_steps: int):
        self.weight = 0.35
        self.max_possible_casualties = initial_casualty_zones * 50 * max_steps * 0.1
        if self.max_possible_casualties == 0:
            self.max_possible_casualties = 1 # Avoid division by zero

    def evaluate(self, total_casualties: int) -> float:
        score = 1.0 - (total_casualties / self.max_possible_casualties)
        return max(0.0, min(1.0, score))

class ZoneClearanceRubric:
    def __init__(self):
        self.weight = 0.25

    def evaluate(self, zones_cleared: int, total_fire_zones: int) -> float:
        if total_fire_zones == 0:
            return 1.0
        return max(0.0, min(1.0, zones_cleared / total_fire_zones))

class ResourceEfficiencyRubric:
    def __init__(self):
        self.weight = 0.25

    def evaluate(self, resources_wasted: int, total_resources_deployed: int) -> float:
        if total_resources_deployed == 0:
            return 1.0
        score = 1.0 - (resources_wasted / total_resources_deployed)
        return max(0.0, min(1.0, score))

class CoordinationRubric:
    def __init__(self):
        self.weight = 0.15

    def evaluate(self, requested_aid_before_out: bool, established_icp_central: bool, evacuated_before_high_casualties: bool) -> float:
        score = 0.0
        if requested_aid_before_out:
            score += 0.3
        if established_icp_central:
            score += 0.3
        if evacuated_before_high_casualties:
            score += 0.4
        return score

class DisasterOpsGrader:
    def __init__(self, initial_casualty_zones: int, max_steps: int):
        self.survival_rubric = SurvivalRubric(initial_casualty_zones, max_steps)
        self.clearance_rubric = ZoneClearanceRubric()
        self.efficiency_rubric = ResourceEfficiencyRubric()
        self.coordination_rubric = CoordinationRubric()

        # Tracking variables
        self.total_casualties_encountered = 0
        self.total_fire_zones_encountered = 0
        self.zones_cleared = 0
        self.total_resources_deployed = 0
        self.resources_wasted = 0
        
        self.requested_aid_before_out = False
        self.established_icp_central = False
        self.evacuated_before_high_casualties = True # True by default until proven otherwise? Or start false? Let's say false and become true if EVACUATE used properly. Or start true and penalize if a zone goes >20 without evacuate? Let's penalize.
        self.has_high_casualty_unevacuated_zone = False

    def update_step(self, grid, action, casualties_added, zones_cleared_this_step):
        self.total_casualties_encountered += casualties_added
        self.zones_cleared += zones_cleared_this_step
        
        # Check resources wasted
        for row in grid.zones:
            for zone in row:
                if len(zone.resources_deployed) > 0 and zone.fire_spread == 0 and zone.casualty_count == 0:
                    self.resources_wasted += len(zone.resources_deployed)
                if zone.casualty_count > 20 and not zone.is_evacuated:
                    self.has_high_casualty_unevacuated_zone = True

        self.evacuated_before_high_casualties = not self.has_high_casualty_unevacuated_zone

    def get_score_breakdown(self) -> dict:
        survival = self.survival_rubric.evaluate(self.total_casualties_encountered)
        clearance = self.clearance_rubric.evaluate(self.zones_cleared, self.total_fire_zones_encountered)
        efficiency = self.efficiency_rubric.evaluate(self.resources_wasted, self.total_resources_deployed)
        coordination = self.coordination_rubric.evaluate(
            self.requested_aid_before_out, 
            self.established_icp_central, 
            self.evacuated_before_high_casualties
        )
        return {
            "survival": survival,
            "clearance": clearance,
            "efficiency": efficiency,
            "coordination": coordination
        }

    def get_final_score(self) -> float:
        b = self.get_score_breakdown()
        score = (
            b["survival"] * self.survival_rubric.weight +
            b["clearance"] * self.clearance_rubric.weight +
            b["efficiency"] * self.efficiency_rubric.weight +
            b["coordination"] * self.coordination_rubric.weight
        )
        return max(0.0, min(1.0, score))

def calculate_step_reward(casualties_added: int, zones_cleared: int, budget_spent: float, coordination_bonus: float) -> float:
    step_reward = (
        -casualties_added * 0.1
        + zones_cleared * 5.0
        - budget_spent * 0.01
        + coordination_bonus
    )
    return max(-1.0, min(1.0, step_reward))
