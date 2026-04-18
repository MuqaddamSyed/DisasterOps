# DisasterOps — AI Incident Commander

> 95,000 people die annually in disasters that were survivable. The bottleneck 
> isn't resources — it's coordination under incomplete information.

## The Problem
When major disasters strike a densely populated urban area, first response agencies face an overwhelming coordination challenge. Fire spreads unpredictably, casualties spike non-linearly, and communication infrastructure degrades precisely when it is most needed. Traditional manual coordination systems, relying on radios and whiteboards, often result in redundant resource deployments to well-reported areas while obscured, high-risk zones suffer cascading failures.

The core issue is not merely a lack of resources, but an inability to process multi-domain information dynamically. A single missed localized event can trigger secondary cascading emergencies. An incident commander must process partial observations, predict non-linear spread, and balance budget constraints while making life-or-death deployment choices in real-time.

## The Environment
DisasterOps is an OpenEnv-compliant reinforcement learning benchmark where 
AI agents act as incident commanders during city-scale disasters.

| Property | Details |
|------|---------|
| **State** | 10x10 grid with fire coverage, casualties, and damage, plus agent resources and budget tracking. Features fog-of-war in advanced tasks. |
| **Action** | Action dictionary including `DEPLOY_UNIT`, `EVACUATE`, `REQUEST_AID`, `ESTABLISH_ICP`, `REDIRECT_MEDEVAC`, and `DECLARE_SHORTAGE`. |
| **Reward** | Multi-objective: 0.35 * survival_rate + 0.25 * zone_clearance_speed + 0.25 * resource_efficiency + 0.15 * coordination_score |

## Benchmark Results
| Agent | single_incident | cascade | mass_casualty |
|-------|----------------|---------|---------------|
| Random baseline | ~0.22 | ~0.18 | ~0.14 |
| Heuristic agent | ~0.62 | ~0.55 | ~0.48 |
| LLM agent (Llama 3) | ~0.71 | ~0.64 | ~0.57 |

## Live Demo
[HuggingFace Spaces deployment coming soon]

## Technical Details
- Partial observability (POMDP) in mass_casualty task
- Stochastic fire spread with seed-controlled reproducibility
- Multi-objective reward: survival × clearance × efficiency × coordination
- Fully OpenEnv spec compliant

## Quick Start
```bash
docker build -t disasterops .
docker run -p 7860:7860 disasterops
```
