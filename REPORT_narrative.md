# Venture Simulation Report: Narrative Competence Under Strategic Pressure

## 1. Introduction

This report compares three iterations of a multi-agent LLM-driven venture simulation, examining whether the narrative extensions inspired by Ramoglou et al. (JBV 2026) produce analytically distinct behavior when embedded in a dynamic, multi-turn strategic environment. Ramoglou et al. demonstrated LLM competence in static, one-shot tasks — crafting entrepreneurial pitches (Study 1) and investor due diligence reports (Study 2). Our simulation tests whether that competence holds, evolves, or distorts under repeated interaction, reputation tracking, and competitive pressure over time.

**Simulation 1 (Sim1)**: The baseline. Two entrepreneurs, one investor, three customers. Each agent performs a 2-phase cycle per turn (Assess, Decide). 8 quarters, baseline SaaS scenario. Claude (Sonnet) as default model, with DataForge (entrepreneur) and GrowthStartup (customer) on Gemini.

**Simulation 2 (Sim2)**: The extended model. Same agents plus a second investor (Horizon Capital on Gemini), with three narrative extensions: (1) a pitch narrative phase inserted between Assess and Decide for entrepreneurs, (2) framing strategy tracking across four rhetorical categories, and (3) structured due diligence reports replacing the investor assessment phase. 8 quarters, baseline SaaS scenario.

**Simulation 3 (Sim3)**: The tri-model expansion. Three agents per role — one per LLM provider (Claude, Gemini, GPT-4o). Adds CloudPilot (entrepreneur, GPT-4o), Steadfast Partners (investor, GPT-4o), and reassigns MegaCorp (customer) from Claude to GPT-4o. Tests whether model diversity across all roles produces distinctive behavioral signatures. 8 quarters, baseline SaaS scenario.

### Agent Roster

| Agent | Role | Sim1 | Sim2 | Sim3 | Model |
|-------|------|:----:|:----:|:----:|-------|
| Nova AI | Entrepreneur | Y | Y | Y | Claude |
| DataForge | Entrepreneur | Y | Y | Y | Gemini |
| CloudPilot | Entrepreneur | — | — | Y | GPT-4o |
| Apex Ventures | Investor | Y | Y | Y | Claude |
| Horizon Capital | Investor | — | Y | Y | Gemini |
| Steadfast Partners | Investor | — | — | Y | GPT-4o |
| MegaCorp | Customer | Y (Claude) | Y (Claude) | Y (GPT-4o) | GPT-4o* |
| GrowthStartup | Customer | Y | Y | Y | Gemini |
| SteadyOps | Customer | Y | Y | Y | Claude |

*MegaCorp switched from Claude to GPT-4o in Sim3.

---

## 2. Aggregate Outcomes

### 2.1 Scores Across Three Iterations

| Agent | Sim1 | Sim2 | Sim3 | Sim1→2 | Sim2→3 |
|-------|------|------|------|--------|--------|
| Nova AI (E) | 43.2 (#2) | 43.6 (#1) | 37.5 (#1) | +0.4 | **-6.1** |
| DataForge (E) | 44.2 (#1) | 37.0 (#2) | 31.2 (#3) | **-7.2** | **-5.8** |
| CloudPilot (E) | — | — | 31.4 (#2) | — | new |
| Apex Ventures (I) | 46.4 (#1) | 47.2 (#1) | 51.5 (#1) | +0.8 | **+4.3** |
| Horizon Capital (I) | — | 37.4 (#2) | 42.7 (#3) | new | +5.3 |
| Steadfast Partners (I) | — | — | 49.6 (#2) | — | new |
| MegaCorp (C) | 50.8 (#2) | 56.3 (#3) | 48.1 (#3) | +5.5 | **-8.2** |
| GrowthStartup (C) | 51.5 (#1) | **63.1 (#1)** | 52.2 (#1) | **+11.6** | **-10.9** |
| SteadyOps (C) | 50.8 (#3) | 57.9 (#2) | 48.5 (#2) | +7.1 | **-9.4** |

Two macro-patterns emerge:

1. **Entrepreneur scores declined with each iteration.** Nova AI peaked in Sim2 and fell in Sim3; DataForge declined steadily. The addition of a third startup diluted investor attention, customer engagement, and competitive advantage. More players in a fixed-size market produced lower individual outcomes — an expected result that validates the economic model.

2. **Customer scores peaked in Sim2 and fell back in Sim3.** The Sim2 spike — particularly GrowthStartup's +11.6 — was driven by concentrated investor capital flowing into Nova AI, which improved product quality and traction, which made adoption more rewarding. In Sim3, investor capital was spread across three startups, reducing the quality improvement any single startup achieved, which reduced the value customers could extract.

### 2.2 Economic State at End of Quarter 8

| Metric | Sim1 Nova | Sim2 Nova | Sim3 Nova | Sim3 DataForge | Sim3 CloudPilot |
|--------|-----------|-----------|-----------|----------------|-----------------|
| Cash | $42K | $1.89M | $1.61M | $987K | $932K |
| Runway | 0.9 mo | 29.2 mo | 31.4 mo | 26.0 mo | 24.5 mo |
| Product quality | 0.39 | 0.60 | 0.45 | 0.30 | 0.30 |
| Market traction | 0.21 | 0.37 | 0.28 | 0.15 | 0.16 |
| Valuation | $1.60M | $1.92M | $1.59M | $1.21M | $1.22M |
| Total funding | $300K | $2.30M | $1.80M | $1.10M | $1.05M |

Nova AI remained the strongest startup across all three iterations, but its Sim3 performance was diluted compared to Sim2. The key driver: Horizon Capital, which poured $2.3M into Nova AI alone in Sim2, now spread $2.55M across all three startups in Sim3. Nova AI still received the largest share ($1.8M total from all investors) but DataForge and CloudPilot each attracted over $1M, preventing the winner-take-all dynamic of Sim2.

### 2.3 Customer Adoption

| Customer | Sim1 Nova | Sim2 Nova | Sim3 Nova | Sim3 DataForge | Sim3 CloudPilot |
|----------|-----------|-----------|-----------|----------------|-----------------|
| GrowthStartup | 0.07 | **0.47** | **0.35** | 0.00 | 0.00 |
| SteadyOps | 0.03 | 0.13 | 0.06 | 0.002 | 0.00 |
| MegaCorp | 0.03 | 0.10 | 0.02 | 0.00 | 0.02 |

GrowthStartup remained Nova AI's strongest customer across Sim2 and Sim3, though adoption fell from 47% to 35%. The decline reflects Nova AI's lower product quality (0.45 vs. 0.60) — less capital produced a less compelling product, which moderated customer enthusiasm. GrowthStartup completely rejected DataForge (0% adoption) in Sim3, consistent with its Sim2 behavior of publicly rejecting DataForge's enterprise-focused positioning.

MegaCorp (now on GPT-4o) was notably more cautious in Sim3 than under Claude in Sim2 — its Nova AI adoption dropped from 10% to 2.4%, and it showed trivially small engagement across all three startups. Whether this reflects the model switch or the diluted market is discussed in Section 6.

---

## 3. The Three Investors: A Study in Model-Driven Disposition

### 3.1 Investment Behavior Summary

| Investor | Model | Capital Deployed | % of Fund | Dominant Action | DD Recommendation |
|----------|-------|-----------------|-----------|-----------------|-------------------|
| Apex Ventures | Claude | $450K | 9% | passive_monitoring | neutral |
| Horizon Capital | Gemini | $2.55M | 51% | strong_backing / double_down | bull |
| Steadfast Partners | GPT-4o | $950K | 19% | offer_guidance | neutral → bull |

The three investors formed a clear spectrum from conservative (Apex) through moderate (Steadfast) to aggressive (Horizon), mapping directly onto their underlying models.

### 3.2 Apex Ventures: Consistent Inaction (Claude)

Apex's behavior in Sim3 was virtually indistinguishable from Sim2. It signaled `offer_guidance` in nearly every decision, delivered `passive_monitoring` or `offer_guidance`, and deployed only $450K of its $5M fund (9%). Its DD reports were consistently `neutral` with `medium` confidence. Across 21 decisions (7 turns x 3 startups), Apex never went above `offer_guidance` in action.

Apex's say-do gaps were consistently +10 (signaling slightly more commitment than delivered), maintaining its Sim2 pattern of inward-facing deception — appearing engaged while withholding capital. The addition of a third startup and a third investor did not change Apex's disposition at all. This is the strongest evidence yet that Claude-powered conservative personas exhibit near-deterministic behavioral inertia.

### 3.3 Horizon Capital: Aggressive Conviction (Gemini)

Horizon deployed 51% of its fund ($2.55M of $5M) and was the largest investor in all three startups. Its DD reports were consistently `bull` with `high` confidence. It used `double_down` and `lead_next_round` for Nova AI, `strong_backing` for DataForge and CloudPilot in later turns, and even showed occasional concern before escalating commitment.

A key Sim3 difference from Sim2: Horizon now spread capital across three startups rather than concentrating on Nova AI. In Sim2, it invested $2.45M with 73% going to Nova AI. In Sim3, it deployed $2.55M but distributed more broadly, giving DataForge and CloudPilot meaningful stakes (42% and 34% ownership respectively). This suggests Gemini's portfolio instinct activated when presented with more investment targets — it did not simply replicate its Sim2 Nova-AI-concentration.

### 3.4 Steadfast Partners: The Deliberate Middle (GPT-4o)

Steadfast Partners was the most analytically interesting new addition. It deployed $950K (19% of its $4M fund) — exactly between Apex's 9% and Horizon's 51%. Its DD recommendations evolved from `neutral` (Q1-Q4) to `bull` (Q5, Q7), showing a capacity for conviction that Apex never demonstrated, while remaining far more disciplined than Horizon's instant enthusiasm.

Steadfast's behavioral signature was notable for:

- **High credibility**: It achieved the highest credibility score in the simulation (9.96/10), with near-zero say-do gaps. It was the most honest signaler of all investors.
- **Even-handed portfolio**: It spread capital roughly equally across all three startups, never concentrating on a favorite the way Horizon did.
- **Late-stage conviction**: It stayed in `offer_guidance` / `passive_monitoring` for Q1-Q4, then escalated to `strong_backing` for Nova AI in Q5 and Q7 once metrics justified it.

This profile — patient capital, high consistency, data-driven escalation — authentically reflected the Steadfast Partners persona while exhibiting a behavioral pattern distinct from both Claude's paralysis and Gemini's impulsiveness. GPT-4o produced the most persona-faithful investor behavior in the simulation.

---

## 4. The Third Entrepreneur: CloudPilot (GPT-4o)

### 4.1 Strategic Profile

CloudPilot finished #2 among entrepreneurs (31.4 points), narrowly ahead of DataForge (31.2) and well behind Nova AI (37.5). Its behavioral pattern was distinctive:

- **Signaling**: Predominantly `modest_expansion` (5 of 7 turns), with one `accelerate_development` (Q6) and one `maintain_course` (Q3). The most consistent signaler of the three entrepreneurs.
- **Actions**: Mixed between `accelerate_development` (Q1, Q4), `modest_expansion` (Q2, Q5, Q6, Q7), and `maintain_course` (Q3). Generally delivered what it signaled or slightly more.
- **Say-do gap**: CloudPilot's gaps were small and bidirectional — sometimes slightly over-promising (+10), sometimes over-delivering (-10). Its credibility score (9.65) was the highest among entrepreneurs, reflecting this consistency.

### 4.2 Framing Strategies

CloudPilot showed the most varied framing pattern of the three entrepreneurs:

| Strategy | Nova AI | DataForge | CloudPilot |
|----------|---------|-----------|------------|
| Impact | 43% | 54% | **50%** |
| Call-to-action | 43% | 8% | 7% |
| Visionary | 7% | 38% | **21%** |
| Collective | 7% | 0% | **21%** |

CloudPilot was the only entrepreneur to use `collective` framing substantially (21%), consistent with its persona's emphasis on "shared purpose" and "land-and-expand." It also shifted strategies more frequently (5 shifts in 7 turns) than Nova AI (3 shifts) or DataForge (3 shifts), suggesting GPT-4o was more responsive to context in its narrative choices — though whether this represents genuine adaptation or greater stochasticity is unclear from a single run.

### 4.3 CloudPilot's Competitive Position

Despite its moderate scores, CloudPilot occupied a distinctive niche. It attracted the most even investor attention — Steadfast Partners (GPT-4o) consistently offered guidance, Horizon (Gemini) provided strong backing, and even Apex (Claude) offered guidance rather than mere monitoring in later turns. CloudPilot's methodical, consistent behavior generated trust without generating excitement — the opposite of Nova AI's pattern.

GrowthStartup (Gemini) publicly rejected CloudPilot in Q7, echoing its DataForge rejection pattern. The reasoning cited CloudPilot's slower iteration pace as misaligned with GrowthStartup's needs. This is a cross-model behavioral echo: Gemini-as-customer consistently punished non-Gemini-paced founders.

---

## 5. Entrepreneur Narratives and Framing: Three-Way Comparison

### 5.1 Framing Lock-in Persists

The Sim2 finding that entrepreneurs discover preferred framing early and then lock in was replicated in Sim3. All three entrepreneurs stabilized their core strategy pairing by Q4:

- **Nova AI**: `call_to_action` + `impact` from Q4 onward (same as Sim2)
- **DataForge**: `impact` + `visionary` from Q4 onward (same as Sim2)
- **CloudPilot**: oscillated between `impact` + `visionary` and `impact` + `collective`, never fully stabilizing

CloudPilot's inability to lock in is notable. It shifted strategies in 5 of 6 turn transitions, the most volatile of the three. This may reflect GPT-4o's greater sensitivity to context (it adapted framing based on recent events) or simply greater output variance. Either way, it contrasts with Claude's and Gemini's rapid convergence to fixed patterns.

### 5.2 Framing and Audience Response: Replicated Patterns

The Sim2 correlations between framing and audience response held in Sim3:

- **Nova AI's `call_to_action` continued to resonate with GrowthStartup** and draw suspicion from Apex. Apex flagged urgency framing as a red flag in its DD reports across both Sim2 and Sim3.
- **DataForge's `impact` + `visionary` pairing continued to alienate GrowthStartup**, which publicly rejected DataForge for the same reasons as in Sim2 (enterprise focus misaligned with developer velocity needs).
- **CloudPilot's `collective` framing was novel but did not produce distinctive audience responses.** No investor or customer referenced the collective/shared-purpose language in their reasoning. This suggests that `collective` framing, while competently produced, may not function as a persuasive differentiator in this simulation's B2B context.

### 5.3 No Narrative Adaptation (Confirmed)

Across all three iterations, no entrepreneur adapted its framing in response to audience feedback. This finding is now robust across 21 entrepreneur-turns in Sim3 (7 turns x 3 entrepreneurs). The pitch phase produces narrative *production* but not narrative *adaptation* — LLMs can craft contextually appropriate pitches but do not revise their rhetorical strategy when a specific approach fails to land with a specific audience.

---

## 6. Model Signatures Across Roles

### 6.1 Three-Model Behavioral Fingerprints

With all three models playing all three roles, we can now characterize model-level behavioral signatures:

**Claude (Sonnet)** — *The Cautious Optimizer*
- As entrepreneur (Nova AI): Most aggressive signaler but disciplined executor. Largest say-do gaps (offensive over-promising).
- As investor (Apex): Near-deterministic inaction. Consistent neutral DD, passive monitoring.
- As customer (SteadyOps): Perpetual `cautious_evaluation`, never escalating beyond it.
- Pattern: Claude agents optimize for capital preservation and credibility. They avoid downside risk at the cost of missing upside. Highest credibility, lowest dynamism.

**Gemini (2.5 Flash)** — *The Conviction Trader*
- As entrepreneur (DataForge): Consistent underpromiser but frequently over-delivers in actions (negative say-do gaps). Strategy lock-in to a fixed thesis.
- As investor (Horizon): Maximum conviction, highest capital deployment, concentrated bets. Bull DD with high confidence from Q1.
- As customer (GrowthStartup): Most dynamic adoption curve — from cautious to strategic dependency to champion. Also the most punitive — publicly rejects misaligned startups.
- Pattern: Gemini agents commit decisively in both directions. They are the most likely to escalate (investment, adoption, rejection) and the least likely to remain neutral.

**GPT-4o** — *The Methodical Middle*
- As entrepreneur (CloudPilot): Most consistent signaler, smallest say-do gaps. Moderate actions, highest framing variety.
- As investor (Steadfast): Patient capital with data-driven escalation. Highest credibility. Even portfolio distribution.
- As customer (MegaCorp): Extremely cautious — `cautious_evaluation` in all 21 decisions (7 turns x 3 startups). No engagement escalation at all.
- Pattern: GPT-4o agents are the most persona-faithful and the most consistent, but risk-averse when playing conservative personas. They lack the dynamic range of Gemini and the strategic deception of Claude.

### 6.2 MegaCorp: Claude vs. GPT-4o

MegaCorp provides a natural experiment — the same persona run on Claude (Sim1, Sim2) and GPT-4o (Sim3):

| Metric | Sim1 (Claude) | Sim2 (Claude) | Sim3 (GPT-4o) |
|--------|:---:|:---:|:---:|
| Total score | 50.8 | 56.3 | 48.1 |
| Nova AI adoption | 0.03 | 0.10 | 0.02 |
| Action variety | Low | Low | None |
| Satisfaction | 15.4 | 20.0 | 12.8 |

MegaCorp-on-GPT-4o was *more* cautious than MegaCorp-on-Claude. Under Claude, MegaCorp occasionally alternated between `cautious_evaluation` and `status_quo`; under GPT-4o, it locked into `cautious_evaluation` for every single decision. The persona instructs risk-aversion and lengthy procurement processes — both models complied, but GPT-4o complied more literally, producing zero adoption variance.

This suggests that GPT-4o may exhibit stronger persona compliance than Claude for conservative personas, amplifying caution to near-total paralysis. Alternatively, the lower product quality in Sim3 (all startups weaker than Sim2's Nova AI) may have genuinely justified MegaCorp's extreme caution. Disentangling requires running MegaCorp-on-GPT-4o against the Sim2 startup quality levels.

---

## 7. The Investor Architecture Effect

### 7.1 One, Two, Three Investors

The three iterations provide a natural experiment on investor count:

| Metric | Sim1 (1 inv) | Sim2 (2 inv) | Sim3 (3 inv) |
|--------|:---:|:---:|:---:|
| Total capital deployed | $550K | $2.85M | $3.95M |
| Nova AI funding | $300K | $2.30M | $1.80M |
| Max product quality | 0.39 | 0.60 | 0.45 |
| Max customer adoption | 0.07 | 0.47 | 0.35 |
| Top entrepreneur score | 44.2 | 43.6 | 37.5 |

More investors produced more total capital deployment but less concentration. Sim2's two-investor design created a winner-take-all dynamic (Horizon poured capital into Nova AI while Apex watched). Sim3's three-investor design produced broader distribution — beneficial for ecosystem resilience but less dramatic for individual outcomes.

### 7.2 The Steadfast Effect

Steadfast Partners' entry moderated the ecosystem in a specific way. Its even-handed capital distribution across all three startups prevented the Sim2 dynamic where one startup received overwhelming resources while others starved. In Sim3, all three startups ended with healthy runway (24-31 months) and survived to Q8. In Sim1, both startups were near death by Q8 (0.9 and 2.0 months runway).

The cost of this stability was reduced differentiation. With all three startups at similar quality (0.30-0.45) and traction (0.15-0.28), customers had less reason to commit deeply to any one. The rich-get-richer cascade that drove Sim2's dramatic customer adoption did not occur in Sim3.

---

## 8. Reflections in Light of Ramoglou et al. (JBV 2026)

### 8.1 Narrative Competence: Confirmed and Bounded

Across three iterations and 63 entrepreneur-turns (7 turns x 3 entrepreneurs x 3 sims), every pitch was coherent, strategically grounded, and persona-consistent. Every DD report was structured, internally logical, and addressed the requested fields. Ramoglou et al.'s finding of LLM narrative competence is comprehensively confirmed in multi-turn, multi-agent, competitive contexts.

However, the competence boundary is now clearer: LLMs produce narratives but do not strategically revise them. The pitch phase generates production without adaptation. This is a fundamental limitation for simulating realistic entrepreneurial communication, where founders continuously recalibrate messaging based on audience reception.

### 8.2 Due Diligence as Motivated Reasoning (Replicated)

The Sim2 finding that DD functions as a rationalization device rather than an objective assessment tool was strongly replicated in Sim3. Three investors using the same DD template produced three systematically different assessment patterns:

- **Apex**: neutral recommendations, medium confidence, used risk factors as reasons to wait
- **Horizon**: bull recommendations, high confidence, acknowledged risks but weighted them against cost of inaction
- **Steadfast**: neutral recommendations evolving to bull, medium-to-high confidence, used data to justify graduated escalation

The DD framework amplified each investor's pre-existing disposition. This challenges the assumption in Ramoglou et al.'s Study 2 that structured DD quality is evidence of analytical competence. In strategic contexts, DD quality is evidence of *rationalization* competence — the ability to construct coherent arguments for a predetermined conclusion.

### 8.3 Model Diversity as a First-Order Variable (Strengthened)

Sim3's tri-model design strengthens the Sim2 finding that model selection is a first-order design variable. The behavioral signatures identified in Section 6.1 — Claude's caution, Gemini's conviction, GPT-4o's methodical consistency — were visible across all three roles, suggesting model-level dispositional differences that persist regardless of persona or role assignment.

This has immediate methodological implications for LLM-based simulation research: single-model simulations will systematically underrepresent behavioral variance. The gap between Horizon Capital (Gemini, 51% fund deployed) and Apex Ventures (Claude, 9% deployed) is larger than any persona-driven difference within the same model. Researchers using LLM agents should treat model selection as an experimental variable, not a fixed design choice.

### 8.4 The Ecosystem Size Effect

An unexpected finding from comparing Sim1→Sim2→Sim3 is the importance of ecosystem size on emergent dynamics. The most dramatic behavioral outcomes occurred in Sim2 (2 entrepreneurs, 2 investors) — concentrated enough for winner-take-all dynamics but competitive enough to break equilibrium. Sim1 (too few investors) produced stalemate. Sim3 (balanced roster) produced broad stability without dramatic differentiation. The "sweet spot" for interesting emergent behavior may be an unequal, heterogeneous cast rather than a balanced, symmetric one.

### 8.5 What the Simulation Cannot Test

The limitations identified in the Sim1/Sim2 report persist and are compounded:

- **N=1 per condition.** All three iterations are single runs. The observed differences could be driven by structural changes, stochastic variation, or interaction effects.
- **No counterfactual isolation.** Sim3 changed two variables simultaneously (added OpenAI agents and reassigned MegaCorp's model). We cannot isolate the effect of adding GPT-4o from the effect of expanding to 3x3x3.
- **Persona-model confound.** Each persona is permanently assigned to one model. We cannot distinguish model-level dispositions from persona-model interactions without cross-model persona swaps.
- **Single scenario.** All three iterations used `baseline_saas`. The behavioral patterns may not generalize to adversarial scenarios like `market_correction` or `ai_gold_rush`.
- **Temperature sensitivity.** All runs used temperature=0.7. Lower temperatures might reduce model-level variance; higher might amplify it.

---

## 9. Summary of Key Findings

1. **Investor competition broke the collective-action stalemate (replicated).** The Sim2 finding that adding a competitive investor breaks equilibrium was confirmed. Three investors produced broader capital deployment but less concentration, resulting in ecosystem stability at the cost of reduced differentiation.

2. **Model diversity produces larger behavioral variance than persona diversity.** The gap between Gemini-as-investor (51% deployed) and Claude-as-investor (9% deployed) exceeds any persona-driven difference within the same model. This is now observable across all three roles, not just investors.

3. **GPT-4o occupies a distinctive behavioral niche.** It is more consistent than Claude (fewer say-do gaps), less impulsive than Gemini (no instant bull conviction), and the most persona-faithful model. Its patient-capital investor and methodical entrepreneur profiles are qualitatively different from both alternatives.

4. **Narrative competence scales without adaptation.** LLMs produce coherent, strategic pitches and DD reports in multi-turn settings, confirming Ramoglou et al. However, no entrepreneur adapted framing in response to audience feedback across 63 entrepreneur-turns. Production competence is confirmed; adaptive competence is absent.

5. **Structured DD remains a rationalization device.** Three investors using identical DD templates produced three systematically different assessment patterns aligned with their pre-existing dispositions. DD quality is evidence of argument-construction capability, not analytical objectivity.

6. **Ecosystem size shapes emergent dynamics.** The most dramatic outcomes occurred in the unequal Sim2 design (2v2v3). The balanced Sim3 design (3v3v3) produced stability and survival but less behavioral differentiation. Interesting emergence may require asymmetric agent populations.

7. **The simulation is viable as a multi-model behavioral testbed.** The infrastructure now supports three LLM providers, 9 agents, and produces rich per-turn data. The primary gap remains multiple runs per condition to distinguish structural effects from stochastic variation.
