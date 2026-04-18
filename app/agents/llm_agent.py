import os
import json
import httpx
from .heuristic import HeuristicAgent

SYSTEM_PROMPT = """You are DisasterOps — an AI incident commander coordinating emergency response across a city grid. You must make precise tactical decisions to minimize casualties and contain disasters.

GRID: 10x10 zones. Each zone has: fire_spread (0-1), casualty_count, infrastructure_damage, resources_deployed.

AVAILABLE ACTIONS:
- DEPLOY_UNIT(zone_x, zone_y, unit_type) — unit_type: fire_truck/paramedic/police/helicopter
- EVACUATE(zone_x, zone_y)
- REQUEST_AID(agency_type) — agency_type: fire_department/medical/national_guard
- ESTABLISH_ICP(zone_x, zone_y)
- REDIRECT_MEDEVAC(zone_x, zone_y)
- DECLARE_SHORTAGE(resource_type)

CONSTRAINTS: Each action costs budget. Budget remaining shown in state.
OBJECTIVE: Maximize survival_rate and zone_clearance while minimizing resource waste.

Respond ONLY with valid JSON:
{"type": "DEPLOY_UNIT", "params": {"zone_x": 3, "zone_y": 4, "unit_type": "fire_truck"}}"""

class LLMAgent:
    def __init__(self):
        self.hf_token = os.environ.get("HF_TOKEN")
        self.heuristic_fallback = HeuristicAgent()
        self.api_url = "https://api-inference.huggingface.co/models/meta-llama/Llama-3.1-8B-Instruct"

    def act(self, obs: dict, last_events: list = None) -> dict:
        if not self.hf_token:
            return self.heuristic_fallback.act(obs)
            
        grid = obs.get("grid", [])
        visible_zones = []
        for i in range(10):
            for j in range(10):
                z = grid[i][j]
                if z.get("casualty_count", 0) != -1 and (z.get("fire_spread", 0)>0 or z.get("casualty_count",0)>0):
                    visible_zones.append((i, j, z))
                    
        # Sort for top 5
        visible_zones.sort(key=lambda x: x[2].get("fire_spread", 0) + (x[2].get("casualty_count", 0) * 0.1), reverse=True)
        top_5 = visible_zones[:5]
        
        top_5_str = "\n".join(f"Zone({i},{j}): fire_spread={z['fire_spread']}, casualties={z['casualty_count']}, resources={z['resources_deployed']}" for i, j, z in top_5)
        
        events_str = "None"
        if last_events:
            events_str = "\n".join(str(e) for e in last_events[-3:])

        user_msg = f"""CURRENT STATE (Step {obs.get('step', 0)}):
Budget remaining: {obs.get('budget', 0)}
Resources: fire_trucks={obs.get('resources', {}).get('fire_trucks', 0)}, paramedics={obs.get('resources', {}).get('paramedics', 0)}, police={obs.get('resources', {}).get('police', 0)}, helicopters={obs.get('resources', {}).get('helicopters', 0)}

Top 5 critical zones:
{top_5_str}

Recent events: {events_str}

Choose your action:"""

        headers = {"Authorization": f"Bearer {self.hf_token}", "Content-Type": "application/json"}
        payload = {
            "inputs": f"<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\n{SYSTEM_PROMPT}<|eot_id|><|start_header_id|>user<|end_header_id|>\n\n{user_msg}<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n",
            "parameters": {"max_new_tokens": 150, "temperature": 0.1, "return_full_text": False}
        }
        
        try:
            # We are using synchronous HTTP for simplicity in act() or we should use async. 
            # Given OpenEnv, a sync client is fine for inference if the backend handles it.
            # Using httpx.post directly (blocking)
            response = httpx.post(self.api_url, headers=headers, json=payload, timeout=10.0)
            if response.status_code == 200:
                gen_text = response.json()[0]["generated_text"].strip()
                # Attempt to parse JSON
                # Sometimes LLM puts markdown formatting
                if gen_text.startswith("```json"):
                    gen_text = gen_text.replace("```json", "").replace("```", "").strip()
                elif gen_text.startswith("```"):
                     gen_text = gen_text.replace("```", "").strip()
                
                # Replace 'action_type' with 'type' just in case
                if "action_type" in gen_text and "type" not in gen_text:
                    gen_text = gen_text.replace('"action_type"', '"type"')

                action_dict = json.loads(gen_text)
                if "type" in action_dict and "params" in action_dict:
                     return action_dict
        except Exception:
            pass
            
        return self.heuristic_fallback.act(obs)
