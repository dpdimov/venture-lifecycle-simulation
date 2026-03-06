# Simulation Cost Estimate (Sim3 — 3x3x3 Tri-Model Run)

## LLM Calls Per Turn

| Role | Calls/turn | Claude | Gemini | GPT-4o |
|------|:-:|:-:|:-:|:-:|
| Entrepreneurs (assess + pitch + decide) | 9 | 3 (Nova AI) | 3 (DataForge) | 3 (CloudPilot) |
| Investors (1 DD + 3 decide) | 12 | 4 (Apex) | 4 (Horizon) | 4 (Steadfast) |
| Customers (3 assess + 3 decide) | 18 | 6 (SteadyOps) | 6 (GrowthStartup) | 6 (MegaCorp) |
| **Per turn** | **39** | **13** | **13** | **13** |

**7 action turns x 39 = 273 total LLM calls** (91 per provider)

## Token Estimates

Rough averages based on prompt complexity (game state, reputation briefings, pitch texts, DD context):
- Input: ~2,500-3,000 tokens/call
- Output: ~400-600 tokens/call (DD reports higher at ~800)

| Provider | Input tokens | Output tokens | Total |
|----------|--:|--:|--:|
| Claude (91 calls) | ~250K | ~45K | ~295K |
| Gemini (91 calls) | ~250K | ~45K | ~295K |
| GPT-4o (91 calls) | ~250K | ~45K | ~295K |
| **Total** | **~750K** | **~135K** | **~885K** |

## Approximate Cost

| Provider | Input rate | Output rate | Est. cost |
|----------|-----------|------------|-----------|
| Claude Sonnet | $3/M | $15/M | ~$1.40 |
| Gemini 2.5 Flash | $0.15/M | $0.60/M | ~$0.07 |
| GPT-4o | $2.50/M | $10/M | ~$1.10 |
| **Total** | | | **~$2.60** |

## Notes

- Claude and GPT-4o contribute ~95% of the cost; Gemini Flash is essentially free
- Sim2 (2x2x3, no GPT-4o) cost roughly $1.50-2.00 per run
- Sim1 (2x1x3, Claude + Gemini only) cost roughly $0.80-1.00 per run
- All estimates assume March 2026 API pricing
