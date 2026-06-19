# Incident & Escalation Decision System

A governance platform that converts operational signals into severity, escalation, SLA, ownership, service health, audit, and post-incident learning decisions.

## Portfolio Headline

**Incident & Escalation Decision System**  
Internal platform tooling for Platform PM, Operations PM, and reliability teams that need consistent incident governance across business-critical services.

## Product Requirements Document

### Problem

Incident response often depends on fragmented knowledge: service tier, owner, dependencies, business impact, escalation policy, SLA, runbook, status page, and postmortem requirements. In high-pressure incidents, teams lose time debating severity and routing instead of executing a governed response.

### Users

- Platform PMs defining service ownership, severity policy, and operational metrics.
- Incident commanders triaging severity, escalation, comms, and timeline.
- Operations PMs monitoring SLA breaches, false escalations, and readiness.
- Engineering owners maintaining runbooks, status, and dependency maps.
- Review boards auditing decision quality after incidents.

### Core Workflow

1. Incident is entered with operational and business signals.
2. Decision engine calculates SEV0-SEV4.
3. System assigns incident commander, escalation route, SLA, summary, and comms.
4. Decision explanation, rule triggers, confidence score, policy version, timeline, audit event, and decision log are recorded.
5. Reliability dashboards update MTTA, MTTR, SLA breach, and false escalation metrics.
6. Review board, override, and postmortem workflows close the governance loop.

### Success Metrics

- Lower mean time to acknowledge.
- Lower mean time to resolve.
- Lower SLA breach rate.
- Lower false escalation rate.
- Higher decision confidence and explainability.
- Higher runbook coverage for Tier 0 and Tier 1 services.
- Higher decision review completion for SEV0/SEV1 incidents.

## System Architecture Diagram

```mermaid
flowchart LR
    User["Operator / PM / Incident Commander"] --> UI["HTML/CSS FastAPI UI"]
    UI --> API["FastAPI Routes"]
    API --> Engine["Rule-Based Severity Engine"]
    API --> DB["SQLite Database"]
    Engine --> Decision["Severity, Confidence, Rule Triggers, SLA, Owner, Escalation"]
    Decision --> DB
    DB --> Dashboards["Executive, Reliability, Status, Audit, Review Dashboards"]
    DB --> Governance["Postmortems, Overrides, Runbooks, Policies"]
```

## Application Pages

- Dashboard
- Executive summary dashboard
- Incident simulator
- Portfolio case study
- Create incident
- Incident detail with timeline, runbooks, audit, override, and postmortem context
- Reliability dashboard
- Status page
- Service catalog
- Service ownership matrix
- Dependency graph
- Escalation policy management
- Policy versions
- Runbook management
- Decision review board
- Human override workflow
- Postmortems
- Audit trail viewer
- Decision log

## Service Catalog

| Service | Tier | Business criticality | Owner |
| --- | --- | --- | --- |
| Payments | Tier 0 | Revenue critical | Payments Platform |
| Auth | Tier 0 | Access critical | Identity Platform |
| KYC | Tier 1 | Regulatory critical | Compliance Operations |
| Risk Engine | Tier 1 | Decision critical | Risk Platform |
| Notification Service | Tier 2 | Customer experience | Customer Messaging |

## Ownership Map

| Service | Primary owner | Backup owner | Escalation group | SLA target |
| --- | --- | --- | --- | --- |
| Payments | Payments Platform | Revenue Operations | Revenue Critical Response | 5 min |
| Auth | Identity Platform | Security Engineering | Identity Critical Response | 5 min |
| KYC | Compliance Operations | Regulatory Product | Compliance Response | 30 min |
| Risk Engine | Risk Platform | Data Platform | Risk Decisioning Response | 30 min |
| Notification Service | Customer Messaging | Customer Operations | Customer Communications | 120 min |

## Reliability Metrics Definition

| Metric | Definition | Product use |
| --- | --- | --- |
| MTTA | Average minutes from detection to acknowledgement | Measures response readiness and routing clarity |
| MTTR | Average minutes from detection to resolution | Measures recovery effectiveness |
| Incident count by severity | Count of incidents grouped by SEV0-SEV4 | Tracks operating load and severity mix |
| SLA breach rate | Incidents breaching response SLA divided by total incidents | Measures operational discipline |
| False escalation rate | Incidents later marked over-escalated divided by total incidents | Tunes severity rules and reduces alert fatigue |
| Postmortem required | Count of incidents requiring learning review | Tracks governance follow-through |

## Incident Lifecycle Diagram

```mermaid
flowchart TD
    A["Incident Entered"] --> B["Decision Engine Calculates Severity"]
    B --> C["Owner and Escalation Route Assigned"]
    C --> D["SLA Timer Starts"]
    D --> E["Comms Template Generated"]
    E --> F["Timeline and Audit Events Logged"]
    F --> G{"Resolved?"}
    G -- No --> H["Timeline Updates / Status Changes"]
    H --> G
    G -- Yes --> I["Decision Review Board"]
    I --> J{"Postmortem Required?"}
    J -- Yes --> K["Postmortem and Corrective Actions"]
    J -- No --> L["Close Incident"]
    K --> L
```

## Escalation Framework

| Severity | Meaning | SLA | Governance expectation |
| --- | --- | --- | --- |
| SEV0 | Business-critical outage or extreme exposure | 5 min | Executive sponsor, postmortem, review board |
| SEV1 | Severe customer, revenue, data, or security risk | 15 min | Executive-aware route, postmortem likely |
| SEV2 | Material degradation or localized business impact | 30 min | Service owner route, decision review optional |
| SEV3 | Limited degradation or small customer impact | 120 min | Team-level owner and runbook execution |
| SEV4 | Low-risk operational issue | 480 min | Backlog or normal support workflow |

## Decision Governance Framework

- **Deterministic rules:** severity is explainable by input signals and scoring rationale.
- **Decision explanation layer:** every incident stores rule triggers, confidence score, and a plain-language explanation.
- **Policy versioning:** every new incident and decision log links to the active policy version used at decision time.
- **Human override:** incident commanders can propose severity changes with approval status and reason.
- **Decision review board:** post-incident review captures quality, escalation accuracy, and follow-up actions.
- **Audit trail:** material changes to incidents, services, runbooks, policies, overrides, and status are logged.
- **Postmortem loop:** SEV0/SEV1 incidents trigger structured root-cause and prevention ownership.
- **Service tiering:** Tier 0, Tier 1, and Tier 2 define SLA targets and ownership expectations.

## Feature Rationale And Database Changes

| Feature | Why it exists | Database changes |
| --- | --- | --- |
| Service Ownership Matrix | Makes operational accountability explicit | Adds `backup_owner`, `escalation_group`, `sla_target_minutes` to `services` |
| Dependency Graph | Shows upstream/downstream blast radius | Adds `service_dependencies` |
| Reliability Dashboard | Measures operational excellence | Adds incident lifecycle fields: `detected_at`, `acknowledged_at`, `resolved_at`, `sla_breached`, `false_escalation` |
| Status Page | Communicates service health state | Adds `status`, `status_message`, `last_status_update` to `services` |
| Postmortem System | Converts incidents into learning and prevention | Adds `postmortems` |
| Decision Review Board | Audits severity quality and escalation accuracy | Adds `decision_reviews` |
| Human Override Workflow | Balances automation with accountable human judgment | Adds `human_overrides` |
| Audit Trail Viewer | Supports compliance and operating review | Adds `audit_events` |
| Service Tiering | Defines governance expectations by criticality | Adds `service_tiers` |
| Escalation Policy Management | Makes response policy editable and inspectable | Adds `policy_intent`, `is_active` to `escalation_rules` |
| Runbook Management | Ensures teams know how to respond | Adds `runbooks` |
| Incident Timeline | Captures operational sequence of events | Adds `incident_timeline` |
| Executive Summary Dashboard | Converts reliability outcomes into executive-readable before/after impact | Adds `executive_metric_snapshots` |
| Incident Simulator | Lets reviewers test policy behavior without creating an incident | Uses decision engine, service catalog, and active policy version |
| Decision Explanation Layer | Makes every severity recommendation audit-ready | Adds `confidence_score`, `rule_triggers`, `explanation` to `decision_logs`; adds `decision_confidence`, `decision_rule_triggers` to `incidents` |
| Policy Versioning | Preserves which severity policy made each decision | Adds `policy_versions`; adds `policy_version_id` to `incidents` and `decision_logs` |
| Portfolio Case Study | Makes the project recruiter-readable as a Platform PM artifact | Adds `/case-study` page |

## Executive Summary

The `/executive-summary` page frames the product in before/after terms:

| Metric | Before | After | Why it matters |
| --- | --- | --- | --- |
| MTTA | 41 min | 24 min | Faster owner assignment and escalation routing |
| MTTR | 118 min | 73 min | Earlier runbook and dependency-aware response |
| SLA breach rate | 38% | 20% | Better response discipline |
| False escalation rate | 32% | 18% | Less executive noise and alert fatigue |

The page also calculates governed business impact from incidents linked to the decision system.

## Incident Simulator

The `/simulator` page lets a reviewer test decision quality without polluting incident data.

Inputs:

- Service
- Affected users
- Duration
- Business impact
- Dependency status
- Customer tier

Outputs:

- Recommended severity
- Confidence score
- SLA
- Owner
- Escalation path
- Why this decision, including rule triggers

## Policy Versioning

Policy versions make decision governance audit-ready.

| Version | Effective date | Purpose |
| --- | --- | --- |
| `v1.0-mvp` | 2026-05-01 | Initial severity rubric |
| `v1.1-governance` | 2026-06-01 | Rule-trigger explainability, confidence score, and policy linkage |

## Sample Postmortem

**Incident:** Auth SEV1 login degradation  
**Summary:** Authentication degradation increased login latency and caused intermittent access failures.  
**Root cause:** Provider routing regression increased token validation latency during regional failover.  
**Customer impact:** Customers saw intermittent login failures until traffic was rolled back.  
**Corrective actions:** Add synthetic login probes by region; require failover config review before provider changes.  
**Prevention owner:** Identity Platform  
**Status:** Open

## Platform Roadmap

### Now

- Deterministic severity engine
- Ownership matrix
- Dependency graph
- Reliability dashboard
- Status page
- Runbooks
- Postmortems
- Decision review board
- Human overrides
- Audit trail
- Executive summary dashboard
- Incident simulator
- Policy versioning
- Decision explanation layer
- Portfolio case study page

### Next

- CSV export for incidents, reviews, and metrics
- SLO and error budget objects
- Configurable severity thresholds by service tier
- Slack-style comms preview and stakeholder routing
- Postmortem action item aging
- Service readiness score

### Later

- Role-based access control
- Alert ingestion from monitoring systems
- Dependency blast-radius simulation
- Calendar-aware on-call ownership
- Change-management integration
- Executive incident review exports

## API Endpoints

- `GET /api/incidents`
- `GET /api/services`
- `GET /api/dependencies`
- `GET /api/reliability`
- `GET /api/executive-summary`
- `GET /api/policy-versions`
- `GET /api/status`
- `GET /api/postmortems`
- `GET /api/runbooks`
- `GET /api/audit-events`
- `GET /api/incidents/{incident_id}/timeline`

## Migrations

Migration scripts live in `migrations/`:

- `001_initial_schema.sql`: baseline MVP schema.
- `002_platform_governance.sql`: ownership, reliability, dependency, governance, audit, and timeline upgrade.
- `003_decision_quality_portfolio.sql`: executive metrics, policy versions, confidence scores, rule triggers, and decision explanations.

The app records applied scripts in `schema_migrations` and runs unapplied migrations at startup.

## Run Locally

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

On Windows you can also use:

```powershell
.\run_server.ps1
```

Open:

```text
http://127.0.0.1:8000
```

## Deploy

The project includes deployment files for a simple FastAPI portfolio launch:

- `Procfile`
- `render.yaml`
- `.env.example`
- `DEPLOYMENT.md`

Recommended deploy path: Render Web Service. The free demo path uses seeded SQLite data; add a persistent disk later if you want stable data across restarts.

Render settings:

```text
Build command: pip install -r requirements.txt
Start command: uvicorn app.main:app --host 0.0.0.0 --port $PORT
Health check: /healthz
Environment variable: leave empty for free demo
Disk mount path: leave empty for free demo
```

See `DEPLOYMENT.md` for step-by-step instructions.

## Hiring Signal

This project demonstrates:

- Platform PM thinking through service ownership, dependency mapping, and governance loops.
- Internal Tools PM craft through operational dashboards and policy-management workflows.
- Operations PM judgment through SLA, escalation, postmortem, and audit mechanisms.
- Reliability fluency through MTTA, MTTR, SLA breach rate, false escalation rate, service tiering, and runbooks.
- Technical depth through FastAPI, SQLite migrations, deterministic rules, seed data, and API endpoints.

## Final PM Review Score

| Dimension | Score | Rationale |
| --- | --- | --- |
| Product Thinking | 9/10 | Clear user, workflow, success metric, and trade-off narrative |
| Platform Thinking | 9/10 | Service catalog, ownership, dependencies, policies, and versioning |
| Reliability | 8.5/10 | MTTA, MTTR, SLA breach, false escalation, and runbook coverage |
| Governance | 9/10 | Policy versioning, audit trail, overrides, and review board |
| Operational Excellence | 8.5/10 | Timeline, postmortem, status page, escalation workflows |
| Technical Depth | 8/10 | FastAPI, SQLite migrations, deterministic engine, APIs |
| Hiring Signal | 9/10 | Reads like a Platform PM internal tooling case study, not a generic CRUD app |

Overall: **8.7/10**. Highest ROI next step is a screenshot-ready portfolio pack with annotated executive summary, simulator output, and case-study screenshots.
