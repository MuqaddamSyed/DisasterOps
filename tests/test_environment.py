import pytest
from app.environment import DisasterOpsEnv
from app.agents.heuristic import HeuristicAgent
import random

def test_reset_returns_valid_observation():
    env = DisasterOpsEnv("single_incident", seed=42)
    obs = env.reset()
    assert "grid" in obs
    assert obs["budget"] == 1000
    assert len(obs["grid"]) == 10
    assert len(obs["grid"][0]) == 10

def test_step_reduces_budget():
    env = DisasterOpsEnv("single_incident", seed=42)
    env.reset()
    obs, reward, done, info = env.step({
        "type": "DEPLOY_UNIT", 
        "params": {"zone_x": 0, "zone_y": 0, "unit_type": "fire_truck"}
    })
    assert obs["budget"] < 1000

def test_fire_spreads_over_time():
    env = DisasterOpsEnv("single_incident", seed=42)
    env.reset()
    initial_fire_zones = sum(
        1 for row in env.grid.zones 
        for zone in row if zone.fire_spread > 0
    )
    for _ in range(10):
        env.step({"type": "DECLARE_SHORTAGE", 
                  "params": {"resource_type": "water"}})
    later_fire_zones = sum(
        1 for row in env.grid.zones 
        for zone in row if zone.fire_spread > 0
    )
    assert later_fire_zones >= initial_fire_zones

def test_grader_returns_normalized_score():
    env = DisasterOpsEnv("single_incident", seed=42)
    env.reset()
    for _ in range(50):
        if not env.done:
            env.step({"type": "DECLARE_SHORTAGE", 
                      "params": {"resource_type": "water"}})
    score = env.get_score()
    assert 0.0 <= score <= 1.0

def test_heuristic_beats_random():
    env = DisasterOpsEnv("single_incident", seed=42)
    agent = HeuristicAgent()
    obs = env.reset()
    while not env.done:
        action = agent.act(obs)
        obs, _, _, _ = env.step(action)
    heuristic_score = env.get_score()
    
    env2 = DisasterOpsEnv("single_incident", seed=42)
    obs2 = env2.reset()
    actions = ["DEPLOY_UNIT","EVACUATE","REQUEST_AID",
               "ESTABLISH_ICP","REDIRECT_MEDEVAC","DECLARE_SHORTAGE"]
    while not env2.done:
        action = {"type": random.choice(actions), 
                  "params": {"zone_x": random.randint(0,9), 
                            "zone_y": random.randint(0,9),
                            "unit_type": "fire_truck", 
                            "agency_type": "fire_department",
                            "resource_type": "water"}}
        obs2, _, _, _ = env2.step(action)
    random_score = env2.get_score()
    
    assert heuristic_score > random_score
