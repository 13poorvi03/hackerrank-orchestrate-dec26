# OrchestrateAI — Multimodal Marketing Decision Strategist

OrchestrateAI recommends how to allocate campaign budgets using campaign briefs, delivery and outcome evidence, placement eligibility, creative analysis, and campaign constraints. It includes a FastAPI backend, a Next.js dashboard, a decision evaluator, and a CSV output pipeline.

This solution is built for the HackerRank Orchestrate **“Are the Campaigns Working?”** challenge. The challenge instructions and submission requirements remain in the repository-level [`README.md`](../README.md).

For a plain-text walkthrough, see [`ARCHITECTURE_AND_WORKFLOW.txt`](ARCHITECTURE_AND_WORKFLOW.txt).

## Contents

- [Features](#features)
- [Application pages](#application-pages)
- [Architecture](#architecture)
- [End-to-end working process](#end-to-end-working-process)
- [Scoring and budget allocation](#scoring-and-budget-allocation)
- [Data and evidence](#data-and-evidence)
- [Requirements](#requirements)
- [Run the web application](#run-the-web-application)
- [Generate and evaluate output.csv](#generate-and-evaluate-outputcsv)
- [API reference](#api-reference)
- [Optional live vision](#optional-live-vision)
- [Reproducibility and interpretation](#reproducibility-and-interpretation)
- [Troubleshooting](#troubleshooting)

## Features

### Campaign decisions

- Ranks campaign candidates using business performance, creative quality, story impact, media impact, and constraint compliance.
- Recommends placements, ad variants, allocation amounts, and unallocated budget.
- Applies eligibility rules, reporting cutoffs, secondary-metric limits, scope caps, ad limits, shared caps, reservations, and indivisible booking constraints.
- Shows candidate scores, campaign rationale, decision metrics, A/B findings, and source evidence.

### Creative and narrative intelligence

- Evaluates visual quality, video impact, and narrative structure.
- Uses available image and video assets, copy, calls to action, and timestamped video-segment metrics.
- Provides score-guided suggestions for improving product integration, visual clarity, brand presence, customer problem framing, transformation, and CTA strength.
- Surfaces cross-campaign patterns such as concise copy, explicit CTAs, value-first messaging, and transformation structures.

### Executive explainability

- Produces a concise executive brief for each decision, including the recommendation, budget, confidence, rationale, expected outcome when supportable, and next action.
- Shows an agent trace with step timestamps, outputs, and evidence references.
- Compares funded creative against eligible alternatives and shows score differences.
- Provides what-if analyses using confirmed historical outcome rates when available. Projections are directional, not guarantees.
- Breaks confidence into diagnostic signals; component scores are not additive.
- Includes Boardroom Mode, which hides technical detail, and Markdown report export.

### Evaluation and export

- Evaluates evidence, reasoning, reporting cutoffs, budget reconciliation, and applicable limits.
- Exports the scored decisions to the challenge-compatible `output.csv` format.
- Keeps the original campaign explorer, creative intelligence, strategist insights, decision center, evaluation view, and CSV export available.

## Application pages

Start the application at [http://localhost:3000](http://localhost:3000).

| Route | Page |
| --- | --- |
| `/` | Dashboard |
| `/campaigns` | Campaign Explorer |
| `/creatives` | Creative Intelligence and designer recommendations |
| `/decisions` | Decision Center, agent trace, comparisons, confidence, and what-if analysis |
| `/insights` | Strategist Insights and Winning Creative DNA |
| `/evaluation` | Evaluation results and usage report |
| `/executive` | Executive Reports and Boardroom Mode |
| `/architecture` | System architecture and LangGraph workflow |
| `/demo` | Guided seven-step hackathon walkthrough |

The backend health endpoint is [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health).

## Architecture

The application has ten logical decision modules. They are orchestrated by five sequential LangGraph nodes; some modules share a node rather than running as separate graph nodes.

| Logical module | Responsibility |
| --- | --- |
| Campaign Understanding | Reads campaign briefs and parses objectives, directives, budgets, and constraints. |
| SQL Intelligence | Loads and filters campaign, scope, delivery, outcome, secondary-metric, limit, A/B, and video-segment evidence. |
| Image Creative Analyzer | Scores available visual attributes and creative quality. |
| Video Creative Analyzer | Combines video analysis with segment retention and CTA telemetry. |
| Story Impact Analyzer | Scores problem presence, solution presence, product integration, transformation, emotional triggers, and CTA strength. |
| Strategy Decision Engine | Applies weighted candidate scoring and eligibility/compliance gates. |
| Budget Allocation Agent | Allocates within request budgets, scope caps, ad limits, reservations, and other directives. |
| Explanation Engine | Builds rationale, citations, creative recommendations, and A/B findings or proposals. |
| Evaluation Agent | Checks generated decisions against evidence, reporting cutoffs, and allocation constraints. |
| Output Generator | Writes the required CSV output. |

The LangGraph flow is:

1. `campaign_understanding`
2. `sql_intelligence`
3. `multimodal_creative_story`
4. `strategy_budget`
5. `explanation`

The logical request path is:

```text
Marketing request
  -> Campaign understanding
  -> Scope, delivery, outcome, limit, and A/B evidence retrieval
  -> Image, video, and narrative analysis
  -> Constraint checks and candidate scoring
  -> Budget allocation
  -> Explanation, recommendations, comparisons, and citations
  -> Evaluation and API response
  -> output.csv generation
```

The dashboard and executive views consume the FastAPI endpoints. The API lazily computes and caches decision plans on the first request that needs the scored cases; the first data-heavy page load can take longer than subsequent requests.

### End-to-end working process

1. **Load a request.** The pipeline reads a `MarketingRequest` containing a case ID, campaign ID, objective, budget, `as_of` date, success event, and secondary-metric rule.
2. **Understand the campaign.** The Campaign Understanding Engine loads the matching brief and parses directives such as scope targets, spending caps, reservations, minimum outcome requirements, and test requests.
3. **Retrieve eligible evidence.** The SQL Intelligence Engine reads the case's scopes, applies eligibility and date cutoffs, and retrieves available delivery, outcome, secondary-metric, ad-limit, A/B-test, and video-segment records.
4. **Calculate candidate metrics.** For client and peer candidates, the SQL engine calculates the available performance measures and records whether the evidence is confirmed, pending, or unavailable.
5. **Analyze creatives.** The multimodal node analyzes each unique candidate's image, video, and narrative features. Available video telemetry is considered alongside creative analysis.
6. **Apply gates and score candidates.** The strategy node checks eligibility and constraints, calculates candidate scores, and ranks candidates. A high score cannot override a failed eligibility or constraint gate.
7. **Allocate the budget.** The budget agent respects request budget, scope and ad caps, remaining capacity, and parsed reservation or block requirements. Unusable funds remain unallocated.
8. **Explain the recommendation.** The explanation engine produces decision metrics, A/B findings or proposed tests, creative recommendations, citations, rationale, and a strategist summary.
9. **Evaluate the result.** The evaluator validates evidence, reasoning, budget reconciliation, eligible scopes, and relevant spending limits. The per-case API detail response includes this verdict and the evaluation trace event.
10. **Return and export.** The FastAPI response serves the dashboard and report views. The output generator writes the separate challenge-compatible CSV.

The per-case trace records timestamped workflow steps, their outputs, and evidence identifiers. The first nine trace steps come from decision execution; the evaluation step is recorded when the case detail endpoint runs its evaluator.

### Scoring and budget allocation

Candidate scores use these configured weights:

| Component | Weight |
| --- | ---: |
| Business performance | 40% |
| Creative quality | 20% |
| Story impact | 20% |
| Media impact | 10% |
| Constraint compliance | 10% |

Eligibility, secondary-metric checks, and compliance rules are enforced as gates as well as being represented in the scoring framework. Allocation logic then observes budgets and applicable capacity limits. Where the evidence or constraints do not support funding, the amount can remain unallocated.

## Data and evidence

The application reads campaign and media data from the repository's `dataset/` directory:

| Source | Used for |
| --- | --- |
| `marketing_requests.csv` | Scored requests and decision parameters |
| `sample_marketing_requests.csv`, `sample_output.csv` | Worked examples and allocation checks |
| `campaign_briefs/` | Campaign goals, audience, and success criteria |
| `media/` | Image and video assets referenced by ads |
| `ads.sqlite` | Ad copy, creative IDs, CTA labels, and media paths |
| `case_scopes.sqlite` | Case-specific markets, placements, eligibility, and scope caps |
| `delivery_report.sqlite` | Historical delivery, impressions, engagement, spend, and dates |
| `outcome_reports.sqlite` | Funnel and qualifying outcomes |
| `secondary_reports.sqlite` | Secondary-metric counts, denominators, and reporting windows |
| `ad_limits.sqlite` | Ad-level spending and fulfillment limits |
| `ab_tests.sqlite` | Completed comparison arms and deliveries |
| `video_segment_metrics.sqlite` | Playback retention and CTA engagement by video segment |

Historical reports are constrained by the request’s `as_of` date. Decision details include evidence references identifying the source records used.

The SQLite database is loaded read-only into an indexed in-memory store. Report dates and applicable effective dates are checked before evidence is used. API plan and creative-catalog caches are in memory for the lifetime of the backend process.

## Requirements

- Python with support for the packages in [`requirements.txt`](requirements.txt)
- Node.js 18.18 or newer (Node.js 20 LTS recommended)
- npm

Live Gemini or OpenAI vision is optional. No external API key is required for the default local analysis mode.

## Run the web application

Run the backend and frontend in separate terminals from the repository root.

### 1. Install Python dependencies

```powershell
python -m pip install -r code/requirements.txt
```

### 2. Install frontend dependencies

```powershell
Set-Location .\code\frontend
npm.cmd install
Set-Location ..\..
```

### 3. Start the FastAPI backend

In the first terminal, from the repository root:

```powershell
python -m uvicorn backend.app:app --app-dir code --host 127.0.0.1 --port 8000
```

### 4. Start the Next.js dashboard

In a second terminal:

```powershell
Set-Location .\code\frontend
npm.cmd run build
npm.cmd run start
```

Open [http://localhost:3000](http://localhost:3000). The API is available at [http://127.0.0.1:8000](http://127.0.0.1:8000).

For frontend development with hot reload, use `npm.cmd run dev` instead of `npm.cmd run build` and `npm.cmd run start`.

### Port conflicts

The backend uses port `8000`; the frontend uses port `3000`. If either port is already in use, stop the existing project server or update the relevant run command and frontend API URL before starting another instance.

## Generate and evaluate `output.csv`

From the repository root, install the Python requirements and run:

```powershell
python code/main.py
```

The pipeline reads `dataset/marketing_requests.csv`, writes `output.csv` at the repository root, and runs the evaluator. It also writes:

- `code/evaluation/evaluation.md`
- `code/evaluation/usage_report.md`

To compare allocations against the 37 worked sample requests:

```powershell
python code/main.py --check-samples
```

The output CSV uses this column order:

```text
case_id,allocations_json,unallocated_budget_usd,decision_metrics_json,creative_recommendations_json,comparisons_json,evidence_refs_json,rationale
```

The web application also exposes the generated CSV at [http://127.0.0.1:8000/api/export/output.csv](http://127.0.0.1:8000/api/export/output.csv). If the root `output.csv` does not exist, the API generates it from the cached plans.

The agent trace and executive-report fields are API and dashboard enhancements; they do not change the required CSV header or replace any original output columns.

## API reference

All API routes are served from `http://127.0.0.1:8000`.

| Method | Route | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Service status and dataset counts |
| `GET` | `/api/dashboard` | Dashboard aggregates |
| `GET` | `/api/campaigns` | Campaign list and summaries |
| `GET` | `/api/campaigns/{campaign_id}` | Campaign detail, creatives, and cases |
| `GET` | `/api/creatives` | Creative catalog; supports campaign, media type, and source filters |
| `GET` | `/api/decisions` | Decision list; supports campaign, objective, search, limit, and offset |
| `GET` | `/api/decisions/{case_id}` | Case context, ranked candidates, evaluation, trace, executive brief, and explainability |
| `POST` | `/api/decisions/{case_id}/rerun` | Rerun a case; optionally accepts `use_live_vision=true` |
| `GET` | `/api/decisions/{case_id}/report.md` | Download a Markdown executive report |
| `GET` | `/api/insights` | Cross-campaign creative and narrative insights |
| `GET` | `/api/evaluation` | Run or retrieve evaluation results and usage report |
| `GET` | `/api/export/output.csv` | Download `output.csv` |

## Optional live vision

The default mode uses local visual analysis and deterministic narrative logic. To enable optional live vision for CLI runs, configure one provider key in the process environment:

```powershell
$env:GEMINI_API_KEY = "your-key"
python code/main.py --live-vision
```

Alternatively, set `OPENAI_API_KEY`; `GOOGLE_API_KEY` is also accepted as a Gemini key. Do not commit provider keys to the repository. Live requests may add cost and may vary in descriptive output. Usage is recorded in the evaluation usage report.

## Reproducibility and interpretation

- Decision evidence and reports are filtered using the case’s `as_of` cutoff.
- The default local analysis mode does not require external model calls.
- Outcome projections use confirmed historical outcome rates when available and are explicitly directional; they are not guaranteed results.
- Creative improvement suggestions are score-guided. They do not claim a causal performance lift without controlled test evidence.
- Confidence components describe evidence coverage, constraint compliance, narrative, creative, and data signals. They are diagnostic, not additive percentages.
- Winning Creative DNA win rates describe observed allocations among cases where matching ads were eligible. They are descriptive and do not establish causation.

## Troubleshooting

### The dashboard cannot reach the API

Confirm the backend is listening at `http://127.0.0.1:8000/api/health`. Start it from the repository root using the backend command above.

### A port is already in use

Check for an existing app process before starting another server. Stop only the process that belongs to this project, or configure a different port and matching frontend API URL.

### The first page load is slow

Decision plans and creative analysis are cached on first use. The initial data request may take longer; later requests reuse the in-memory results.

### Python emits a Pydantic compatibility warning

Some LangChain dependencies may warn on newer Python versions. The warning does not necessarily mean startup failed; check the Uvicorn startup message and `/api/health` response.
