from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Dict, Any, List
import yaml
import os
from pathlib import Path

from .environment import DisasterOpsEnv
from .agents.heuristic import HeuristicAgent

app = FastAPI(title="DisasterOps API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

active_episodes: Dict[str, DisasterOpsEnv] = {}

class ResetRequest(BaseModel):
    task_id: str
    seed: int = 42

class StepRequest(BaseModel):
    episode_id: str
    action: Dict[str, Any]

class RunHeuristicRequest(BaseModel):
    task_id: str
    seed: int = 42

class EpisodeRequest(BaseModel):
    episode_id: str


@app.post("/reset")
async def reset_env(req: ResetRequest):
    try:
        env = DisasterOpsEnv(task_id=req.task_id, seed=req.seed)
        obs = env.reset()
        
        # Max 10 active episodes to prevent memory leak
        if len(active_episodes) >= 10:
             oldest_key = list(active_episodes.keys())[0]
             del active_episodes[oldest_key]
             
        active_episodes[env.episode_id] = env
        return {"observation": obs, "episode_id": env.episode_id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/step")
async def step_env(req: StepRequest):
    if req.episode_id not in active_episodes:
        raise HTTPException(status_code=404, detail="Episode not found")
        
    env = active_episodes[req.episode_id]
    try:
         obs, reward, done, info = env.step(req.action)
         return {"observation": obs, "reward": reward, "done": done, "info": info}
    except Exception as e:
         raise HTTPException(status_code=500, detail=str(e))

@app.get("/score/{episode_id}")
async def get_score(episode_id: str):
    if episode_id not in active_episodes:
        raise HTTPException(status_code=404, detail="Episode not found")
    env = active_episodes[episode_id]
    return {
        "score": env.get_score(),
        "breakdown": env.grader.get_score_breakdown() if env.grader else {}
    }

@app.post("/get_llm_action")
async def get_llm_action(req: EpisodeRequest):
    if req.episode_id not in active_episodes:
        raise HTTPException(status_code=404, detail="Episode not found")
    env = active_episodes[req.episode_id]
    from .agents.llm_agent import LLMAgent
    # Instantiating here. In production, we might want a singleton.
    agent = LLMAgent() 
    obs = env._get_observation()
    action = agent.act(obs, env.logs)
    return {"action": action}

@app.get("/logs/{episode_id}")
async def get_logs(episode_id: str):
    if episode_id not in active_episodes:
        raise HTTPException(status_code=404, detail="Episode not found")
    return {"logs": active_episodes[episode_id].logs}

@app.get("/tasks")
async def get_tasks():
    tasks = []
    tasks_dir = Path("tasks")
    if tasks_dir.exists():
        for file in tasks_dir.glob("*.yaml"):
            with open(file, "r") as f:
                data = yaml.safe_load(f)
                tasks.append({"id": file.stem, "description": data.get("description", "")})
    return tasks

@app.post("/run_heuristic")
async def run_heuristic(req: RunHeuristicRequest):
    try:
        env = DisasterOpsEnv(task_id=req.task_id, seed=req.seed)
        obs = env.reset()
        agent = HeuristicAgent()
        
        while not env.done:
            action = agent.act(obs)
            obs, reward, done, info = env.step(action)
            
        return {
            "score": env.get_score(),
            "logs": env.logs
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


static_dir = Path("static")
if static_dir.exists() and static_dir.is_dir():
    app.mount("/assets", StaticFiles(directory="static/assets"), name="assets")
    
    @app.get("/{full_path:path}")
    async def serve_react_app(full_path: str):
        if full_path.startswith("api"):
            raise HTTPException(status_code=404, detail="Not Found")
            
        file_path = static_dir / full_path
        if file_path.is_file():
             return FileResponse(file_path)
             
        return FileResponse(static_dir / "index.html")
