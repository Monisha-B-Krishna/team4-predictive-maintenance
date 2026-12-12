# Business case

**Owner:** Shamritha

## Target user
**Maintenance planning manager** for a fleet of turbofan engines (airline or MRO shop). Secondary users: maintenance engineers who carry out inspections, and the reliability engineer who owns the model.

## Pain point
- **Unplanned failures** ground aircraft, cause flight cancellations and secondary engine damage, and cost far more than planned work.
- **Fixed-interval maintenance** avoids some failures by servicing engines early, which throws away useful life and adds shop visits.
- Sensor data exists for every flight, but nobody can watch 21 sensors × hundreds of engines by eye.

## Current workflow
1. Engines are serviced at fixed cycle intervals or when a limit alarm fires.
2. Engineers look at a few key parameters in spreadsheets after an alert.
3. There is no fleet-wide ranking of which engine is closest to failure, so inspection slots are allocated by schedule, not by risk.

## Decision we improve
**"Which engines should we inspect or schedule for maintenance this week, and why?"** The app ranks every in-service engine by predicted risk, estimates remaining useful life, recommends an action (Inspect now / Schedule in window / Monitor) and shows the sensors driving it.

## Scope
- NASA C-MAPSS simulated engines, FD001 and FD003 (one operating condition; HPC and fan degradation).
- Batch pipeline on a laptop: ingest → validate → Spark features → model → app.
- RUL estimate, 30-cycle failure risk, action policy, worklist, cost scenarios, data and model status.

## Non-goals
- Not a certified airworthiness tool. It never replaces mandated inspections.
- No real airline data, no live streaming, no cloud deployment in this version.
- No automatic work-order creation: a human approves every action.
- FD002/FD004 (six operating conditions) are out of scope for now (roadmap).

## Value hypothesis (stated as scenarios, not claims)
If the model catches most failures early (validation recall about 0.9), failures become planned shop visits. The Cost Scenarios page shows the simulated effect on cost and downtime under adjustable assumptions (`docs/cost_scenarios.md`). We make **no ROI claim** beyond those scenarios.
