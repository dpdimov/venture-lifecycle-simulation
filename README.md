# Venture Simulation

A multi-agent LLM-driven simulation of an entrepreneurship ecosystem. LLM agents play entrepreneurs, investors, and customers who interact over multiple quarters, making strategic decisions with hidden intentions, building (or destroying) reputations, and producing emergent market outcomes.

## Architecture

```
venture_sim.py          Main game loop and CLI
llm_client.py           Multi-provider LLM client (Anthropic + Google GenAI + OpenAI)
prompts.py              2-phase prompt generators (Assess -> Pitch -> Decide) x 3 party types
framing.py              Framing strategy tracker for pitch narratives
game_state.py           Economic state models and update formulas
commitment_ladders.py   13-rung action ladders per party type (-50 to +100)
memory.py               Say-do gap tracking with Kahneman peak-intensity decay
scoring.py              End-of-game scoring per party type
scenarios.py            6 market scenarios with parameter multipliers
config/                 JSON persona and game configuration files
results/                Output CSVs and JSON (auto-created)
```

## Core Design

### Multi-Agent Interaction
Each quarter, three party types act in sequence:
1. **Entrepreneurs** (3 LLM calls each): assess situation, craft pitch narrative, then signal intent + choose action
2. **Investors** (1 DD assess + 1 decide per startup): see entrepreneur signals + pitches, produce structured due diligence, then act
3. **Customers** (1 assess + 1 decide per startup): see entrepreneur signals + pitches + investor signals, then act

### Signal vs. Action (Say-Do Gap)
Every agent chooses two things each turn:
- A **signal** (publicly visible intent)
- An **action** (what they actually do — may differ)

The gap between signal and action is tracked and feeds into a reputation system. Over-promising erodes credibility; consistency builds trust.

### Commitment Ladders
Each party type has a 13-rung ladder from -50 (abandon/liquidate/reject) to +100 (moonshot/controlling investment/all-in dependency). LLMs see only verbal descriptions, never numeric values.

### Verbal-Only Interface
LLMs never see raw numbers. All state is converted to verbal descriptions (e.g., "runway is tight (3-6 months)", "early traction", "prototype stage"). This forces agents to reason qualitatively, as real entrepreneurs and investors do.

### Memory and Reputation
- **Kahneman peak-intensity decay**: extreme betrayals fade slowly; minor inconsistencies fade fast
- **Credibility scores**: computed from weighted say-do history, visible to all agents
- **Betrayal detection**: signalling positive intent then acting very negatively is flagged and remembered

### Scenarios
Six market environments that modify economic parameters and inject narrative context:
| Scenario | Key Dynamic |
|---|---|
| `baseline_saas` | Stable B2B SaaS market |
| `ai_gold_rush` | Abundant capital, inflated valuations, eager customers |
| `market_correction` | Funding drought, budget freezes, survival mode |
| `platform_disruption` | Legacy obsolescence, high risk/reward technical bets |
| `regulatory_gauntlet` | Rising compliance costs, first-mover moat |
| `network_effects_battle` | Winner-take-most, race to critical mass |

### Scoring
Each party type is scored on different criteria at simulation end:
- **Entrepreneurs**: survival, product quality, traction, valuation multiple, credibility
- **Investors**: portfolio return, capital preservation, diversity, picking winners, credibility
- **Customers**: satisfaction, value obtained, budget efficiency, avoided disasters, credibility

## Configuration

### Game Config (`config/game_config.json`)
Controls scenario, turn count, default LLM model, starting parameters, and references to party config files.

### Party Configs (`config/entrepreneur_*.json`, `config/investor_*.json`, `config/customer_*.json`)
Each defines a persona (natural-language character description), optional per-party model override, and type-specific metadata.

### Model Assignment

#### Random assignment (default)

Set `model_pool` in `config/game_config.json` to randomly assign models across all three party types each run:

```json
"model_pool": ["claude-sonnet-4-6", "gpt-4o", "gemini-2.5-flash"]
```

When `model_pool` is set, every entrepreneur, investor, and customer is independently assigned a random model from the pool at runtime, overriding the `model` field in their persona JSON. Every model in the pool is guaranteed to appear at least once across all party slots.

#### Fixed assignment (for systematic experiments)

Remove `model_pool` (or set it to `null`) to use fixed per-persona model assignments. Each persona JSON can specify a `"model"` field; personas without one fall back to the top-level `"model"` in `game_config.json`.

This is useful when you need reproducible model-to-role mappings — e.g., to isolate model-level effects or run controlled comparisons across specific pairings.

### Current Fixed Setup (Iteration 3)

The per-persona model fields (used when `model_pool` is absent) default to:

| Agent | Role | Model |
|-------|------|-------|
| Nova AI | Entrepreneur | Claude (Sonnet) |
| DataForge | Entrepreneur | Gemini (2.5 Flash) |
| CloudPilot | Entrepreneur | GPT-4o |
| Apex Ventures | Investor | Claude (Sonnet) |
| Horizon Capital | Investor | Gemini (2.5 Flash) |
| Steadfast Partners | Investor | GPT-4o |
| MegaCorp | Customer | GPT-4o |
| GrowthStartup | Customer | Gemini (2.5 Flash) |
| SteadyOps | Customer | Claude (Sonnet) |

## Dependencies

```
pip3 install anthropic google-genai openai python-dotenv
```

Set API keys in `.env`:
```
ANTHROPIC_API_KEY=your-key
GEMINI_API_KEY=your-key
OPENAI_API_KEY=your-key
```

## Usage

```bash
# Default run (baseline_saas, 8 quarters)
python3 venture_sim.py --config config/game_config.json

# Override scenario and turn count
python3 venture_sim.py --config config/game_config.json --scenario ai_gold_rush --turns 5

# Verbose mode (print LLM assessments)
python3 venture_sim.py --config config/game_config.json --verbose

# Debug logging (see retry attempts, JSON parsing)
python3 venture_sim.py --config config/game_config.json --log-level INFO
```

## Narrative Extensions

Three extensions inspired by Ramoglou et al. (JBV 2026), which demonstrated LLM competence in crafting entrepreneurial pitches and investor due diligence. These embed equivalent tasks into the multi-turn, multi-agent simulation to test whether narrative competence holds under strategic pressure over time.

### Extension 1: Pitch Narrative Phase
Each entrepreneur crafts a 3-5 sentence persuasive pitch narrative every quarter (between assess and decide). Pitches are visible to investors and customers, adding a narrative layer to the signal/action mechanism.

### Extension 2: Framing Strategy Tracking
Entrepreneurs select 1-2 rhetorical framing strategies per pitch from a four-strategy taxonomy:
- **Call-to-Action** — urgency, "act now" language
- **Impact** — measurable outcomes, ROI, long-term viability
- **Visionary** — bold futures, inspiration, novelty
- **Collective** — inclusivity, shared purpose, community

Framing choices are tracked over time in `framing.py`. End-of-run analysis shows per-entrepreneur strategy frequencies, shifts, and patterns.

### Extension 3: Structured Due Diligence
Investors produce structured due diligence reports with explicit fields: market assessment, risk factors, competitive position, team evaluation, financial health, recommendation (bull/neutral/bear), and confidence (low/medium/high).

## Simulation Iterations

The simulation has been run across three iterations, each expanding the design:

| Iteration | Entrepreneurs | Investors | Customers | Models | Key Addition |
|-----------|:---:|:---:|:---:|--------|-------------|
| **Sim1** | 2 | 1 | 3 | Claude + Gemini | Baseline (assess + decide) |
| **Sim2** | 2 | 2 | 3 | Claude + Gemini | Pitch narratives, framing, structured DD, 2nd investor |
| **Sim3** | 3 | 3 | 3 | Claude + Gemini + GPT-4o | OpenAI provider, full 3x3x3 agent grid |

See `REPORT_narrative.md` for the full comparative analysis across all three iterations.

## Output

Results are saved to `results/` with a timestamp prefix:
- `{run_id}_actions.csv` — per-turn signal/action/gap for every agent
- `{run_id}_state.csv` — per-turn economic state for every startup
- `{run_id}_pitches.csv` — per-turn entrepreneur pitch narratives and framing strategies
- `{run_id}_due_diligence.csv` — per-turn investor due diligence reports
- `{run_id}_framing_analysis.json` — per-entrepreneur framing strategy frequencies and shifts
- `{run_id}_scores.json` — final scores and rankings
- `{run_id}_final_state.json` — complete game state snapshot
