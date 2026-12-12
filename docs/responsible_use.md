# Responsible use, safety and privacy

**Owner:** Shamritha

## Safety limits
- **Decision support only.** The app recommends; a qualified engineer decides. It never replaces mandated inspections, airworthiness directives or manufacturer limits.
- **Safety override:** any engine with predicted RUL under 15 cycles is "Inspect now", whatever the risk score.
- **Conservative threshold:** the alert threshold favours catching failures (high recall) over avoiding extra inspections.
- **Out-of-scope inputs:** the model is valid only for C-MAPSS-like engines at one operating condition. FD002/FD004-style data is not supported.

## Missed failures vs false alarms
| Error | Consequence | How we limit it |
| --- | --- | --- |
| Missed failure (false negative) | Unplanned failure, possible safety event, high cost | High-recall threshold, safety override, missed-failure KPI tracked |
| False alarm (false positive) | One unnecessary inspection | Accepted cost; precision and alert rate reported so it stays visible |

## Privacy and security
- The dataset is simulated engine telemetry with **no personal data**.
- No credentials, tokens or personal data are committed (`.gitignore` covers data, outputs, models, `.env`).
- Everything runs locally: no data leaves the laptop and there are no paid APIs.
- In a real deployment, engine serial numbers and airline data would be commercially sensitive: access control, encryption at rest and an audit log would be required.

## Bias and fairness
- **Simulated data:** the model learned simulator behaviour. Real engines may degrade differently.
- **Coverage:** one engine type, two fault modes, one operating condition. Performance outside that is unknown.
- Errors are larger early in life (high RUL), where little degradation signal exists (see error analysis).

## Transparency
- Every value in the app is labelled **observed**, **predicted** or **simulated**.
- Per-engine reasons (top abnormal sensors), model card, baselines and limitations are shown in the app and docs.

## AI tool use
The team used AI assistants (Claude) for code scaffolding, documentation drafts and debugging, as the course policy allows. Every use is logged in `docs/ai_usage_log.md`. Team members reviewed, ran and tested the code, and each member can explain their own part.
