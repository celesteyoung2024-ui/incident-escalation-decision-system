from __future__ import annotations

import json
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.database import execute, fetch_all, fetch_one, init_db, seed_database
from app.decision_engine import SEVERITY_PRIORITY, SEVERITY_SLA, evaluate_incident


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    seed_database()
    yield


app = FastAPI(title="Incident & Escalation Decision System", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="app/static"), name="static")

templates = Jinja2Templates(directory="app/templates")


def money_filter(value: Any) -> str:
    try:
        return f"${float(value):,.0f}"
    except (TypeError, ValueError):
        return "$0"


def datetime_filter(value: str) -> str:
    if not value:
        return "Not set"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", ""))
        return parsed.strftime("%d %b %Y, %H:%M")
    except ValueError:
        return value


def percent_filter(value: Any) -> str:
    try:
        return f"{float(value):.1f}%"
    except (TypeError, ValueError):
        return "0.0%"


def minutes_filter(value: Any) -> str:
    try:
        return f"{float(value):.0f} min"
    except (TypeError, ValueError):
        return "n/a"


templates.env.filters["money"] = money_filter
templates.env.filters["datetime"] = datetime_filter
templates.env.filters["percent"] = percent_filter
templates.env.filters["minutes"] = minutes_filter


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    fetch_one("SELECT 1 AS ok")
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request) -> HTMLResponse:
    totals = fetch_one(
        """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN status != 'Resolved' THEN 1 ELSE 0 END) AS active,
            COALESCE(SUM(revenue_impact), 0) AS revenue_exposure,
            COALESCE(SUM(users_affected), 0) AS users_affected
        FROM incidents
        """
    )
    severity_counts = _severity_counts()
    recent_incidents = fetch_all(
        """
        SELECT i.*, s.tier, s.status AS service_status
        FROM incidents i
        JOIN services s ON s.id = i.service_id
        ORDER BY i.created_at DESC
        LIMIT 8
        """
    )
    service_status = fetch_all(
        """
        SELECT status, COUNT(*) AS count
        FROM services
        GROUP BY status
        ORDER BY status
        """
    )
    reliability = calculate_reliability_metrics()
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "totals": totals,
            "severity_counts": severity_counts,
            "severity_order": list(SEVERITY_SLA.keys()),
            "recent_incidents": recent_incidents,
            "service_status": service_status,
            "reliability": reliability,
        },
    )


@app.get("/executive-summary", response_class=HTMLResponse)
async def executive_summary(request: Request) -> HTMLResponse:
    metrics = fetch_all("SELECT * FROM executive_metric_snapshots ORDER BY display_order")
    reliability = calculate_reliability_metrics()
    impact = calculate_executive_impact(metrics, reliability)
    active_policy = get_active_policy_version()
    return templates.TemplateResponse(
        request,
        "executive_summary.html",
        {
            "metrics": metrics,
            "reliability": reliability,
            "impact": impact,
            "active_policy": active_policy,
        },
    )


@app.get("/simulator", response_class=HTMLResponse)
async def incident_simulator(request: Request) -> HTMLResponse:
    services = fetch_all("SELECT * FROM services ORDER BY tier, name")
    return templates.TemplateResponse(
        request,
        "incident_simulator.html",
        {"services": services, "result": None, "active_policy": get_active_policy_version()},
    )


@app.post("/simulator", response_class=HTMLResponse)
async def run_incident_simulator(request: Request) -> HTMLResponse:
    form = await request.form()
    services = fetch_all("SELECT * FROM services ORDER BY tier, name")
    service_id = _parse_int(form.get("service_id"), 0)
    service_row = fetch_one("SELECT * FROM services WHERE id = ?", (service_id,))
    if service_row is None:
        return templates.TemplateResponse(
            request,
            "incident_simulator.html",
            {"services": services, "result": None, "active_policy": get_active_policy_version()},
        )

    service = dict(service_row)
    customer_tier = _clean_text(form.get("customer_tier"), "Paid")
    dependency_status = _clean_text(form.get("dependency_status"), "Healthy")
    business_impact = _parse_float(form.get("business_impact"), 0)
    incident_input = {
        "service_id": service_id,
        "service_impacted": service["name"],
        "users_affected": _parse_int(form.get("users_affected"), 0),
        "revenue_impact": business_impact,
        "duration_minutes": _parse_int(form.get("duration_minutes"), 0),
        "dependency_affected": dependency_status,
        "dependency_status": dependency_status,
        "customer_tier": customer_tier,
        "symptoms": f"{dependency_status} dependency status affecting {customer_tier} customers",
        "region": "Simulation",
        "customer_impact": f"{customer_tier} customer impact with estimated business exposure of ${business_impact:,.0f}",
    }
    provisional = evaluate_incident(incident_input, service)
    rule_row = fetch_one(
        "SELECT * FROM escalation_rules WHERE service_id = ? AND severity = ?",
        (service_id, provisional.severity),
    )
    decision = evaluate_incident(incident_input, service, dict(rule_row) if rule_row else None)
    result = {
        "service": service,
        "input": incident_input,
        "decision": decision,
        "policy": get_active_policy_version(),
        "impact_amount": calculate_incident_impact(incident_input),
    }
    return templates.TemplateResponse(
        request,
        "incident_simulator.html",
        {"services": services, "result": result, "active_policy": get_active_policy_version()},
    )


@app.get("/case-study", response_class=HTMLResponse)
async def case_study(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "case_study.html",
        {
            "reliability": calculate_reliability_metrics(),
            "active_policy": get_active_policy_version(),
        },
    )


@app.get("/incidents/new", response_class=HTMLResponse)
async def new_incident(request: Request) -> HTMLResponse:
    services = fetch_all("SELECT * FROM services ORDER BY name")
    return templates.TemplateResponse(request, "create_incident.html", {"services": services})


@app.post("/incidents")
async def create_incident(request: Request) -> RedirectResponse:
    form = await request.form()
    service_id = int(form.get("service_id", "0"))
    service_row = fetch_one("SELECT * FROM services WHERE id = ?", (service_id,))
    if service_row is None:
        return RedirectResponse(url="/incidents/new", status_code=303)

    service = dict(service_row)
    incident_input = {
        "service_id": service_id,
        "service_impacted": service["name"],
        "users_affected": _parse_int(form.get("users_affected"), 0),
        "revenue_impact": _parse_float(form.get("revenue_impact"), 0.0),
        "duration_minutes": _parse_int(form.get("duration_minutes"), 0),
        "dependency_affected": _clean_text(form.get("dependency_affected"), "None"),
        "symptoms": _clean_text(form.get("symptoms"), "Not provided"),
        "region": _clean_text(form.get("region"), service["default_region"]),
        "customer_impact": _clean_text(form.get("customer_impact"), "Not provided"),
    }

    provisional = evaluate_incident(incident_input, service)
    rule_row = fetch_one(
        "SELECT * FROM escalation_rules WHERE service_id = ? AND severity = ?",
        (service_id, provisional.severity),
    )
    decision = evaluate_incident(incident_input, service, dict(rule_row) if rule_row else None)
    now = _now()
    policy_version = get_active_policy_version()
    policy_version_id = policy_version["id"] if policy_version else None
    estimated_impact = calculate_incident_impact(incident_input)

    incident_id = execute(
        """
        INSERT INTO incidents (
            service_id, service_impacted, users_affected, revenue_impact, duration_minutes,
            dependency_affected, symptoms, region, customer_impact, severity,
            incident_commander, escalation_route, sla_response_minutes,
            business_impact_summary, communication_template, status, detected_at,
            expected_severity, final_severity, postmortem_required, current_phase,
            policy_version_id, decision_confidence, decision_rule_triggers,
            estimated_impact_amount
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            incident_input["service_id"],
            incident_input["service_impacted"],
            incident_input["users_affected"],
            incident_input["revenue_impact"],
            incident_input["duration_minutes"],
            incident_input["dependency_affected"],
            incident_input["symptoms"],
            incident_input["region"],
            incident_input["customer_impact"],
            decision.severity,
            decision.incident_commander,
            decision.escalation_route,
            decision.sla_response_minutes,
            decision.business_impact_summary,
            decision.communication_template,
            "Open",
            now,
            decision.severity,
            decision.severity,
            1 if decision.severity in {"SEV0", "SEV1"} else 0,
            "Triage",
            policy_version_id,
            decision.confidence_score,
            "\n".join(decision.rule_triggers),
            estimated_impact,
        ),
    )

    _log_decision(incident_id, incident_input, decision, policy_version_id)
    _add_timeline_event(
        incident_id,
        "created",
        "System",
        f"Incident created, classified {decision.severity}, and routed to {decision.incident_commander}.",
    )
    _log_audit(
        "incident",
        incident_id,
        "incident_created",
        "System",
        f"Policy {policy_version['version'] if policy_version else 'unversioned'} assigned {decision.severity} with {decision.confidence_score}% confidence.",
    )

    return RedirectResponse(url=f"/incidents/{incident_id}", status_code=303)


@app.get("/incidents/{incident_id}", response_class=HTMLResponse)
async def incident_detail(request: Request, incident_id: int) -> HTMLResponse:
    incident = fetch_one(
        """
        SELECT i.*, s.tier, s.owner, s.backup_owner, s.escalation_group,
               s.business_criticality, s.status AS service_status,
               pv.version AS policy_version, pv.effective_date AS policy_effective_date
        FROM incidents i
        JOIN services s ON s.id = i.service_id
        LEFT JOIN policy_versions pv ON pv.id = i.policy_version_id
        WHERE i.id = ?
        """,
        (incident_id,),
    )
    if incident is None:
        return templates.TemplateResponse(request, "not_found.html", {"incident_id": incident_id}, status_code=404)

    logs = fetch_all("SELECT * FROM decision_logs WHERE incident_id = ? ORDER BY created_at DESC", (incident_id,))
    timeline = fetch_all(
        "SELECT * FROM incident_timeline WHERE incident_id = ? ORDER BY created_at ASC, id ASC",
        (incident_id,),
    )
    overrides = fetch_all(
        "SELECT * FROM human_overrides WHERE incident_id = ? ORDER BY created_at DESC",
        (incident_id,),
    )
    postmortem = fetch_one("SELECT * FROM postmortems WHERE incident_id = ? ORDER BY created_at DESC", (incident_id,))
    runbooks = fetch_all(
        "SELECT * FROM runbooks WHERE service_id = ? ORDER BY status, title",
        (incident["service_id"],),
    )
    return templates.TemplateResponse(
        request,
        "incident_detail.html",
        {
            "incident": incident,
            "logs": logs,
            "timeline": timeline,
            "overrides": overrides,
            "postmortem": postmortem,
            "runbooks": runbooks,
            "severity_order": list(SEVERITY_SLA.keys()),
        },
    )


@app.post("/incidents/{incident_id}/timeline")
async def add_timeline_event(incident_id: int, request: Request) -> RedirectResponse:
    form = await request.form()
    actor = _clean_text(form.get("actor"), "Incident Team")
    event_type = _clean_text(form.get("event_type"), "update")
    note = _clean_text(form.get("note"), "Timeline update")
    _add_timeline_event(incident_id, event_type, actor, note)
    _log_audit("incident", incident_id, "timeline_event_added", actor, note)
    return RedirectResponse(url=f"/incidents/{incident_id}", status_code=303)


@app.post("/incidents/{incident_id}/override")
async def submit_human_override(incident_id: int, request: Request) -> RedirectResponse:
    incident = fetch_one("SELECT * FROM incidents WHERE id = ?", (incident_id,))
    if incident is None:
        return RedirectResponse(url="/overrides", status_code=303)

    form = await request.form()
    override_severity = _clean_text(form.get("override_severity"), incident["severity"])
    requested_by = _clean_text(form.get("requested_by"), "Incident Commander")
    reason = _clean_text(form.get("reason"), "Human override submitted.")
    approval_status = _clean_text(form.get("approval_status"), "Pending")
    approver = _clean_text(form.get("approver"), "")

    execute(
        """
        INSERT INTO human_overrides (
            incident_id, original_severity, override_severity, requested_by,
            reason, approval_status, approver
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (incident_id, incident["severity"], override_severity, requested_by, reason, approval_status, approver),
    )

    if approval_status == "Approved":
        false_escalation = _is_lower_severity(override_severity, incident["severity"])
        execute(
            """
            UPDATE incidents
            SET severity = ?, final_severity = ?, false_escalation = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (override_severity, override_severity, 1 if false_escalation else incident["false_escalation"], incident_id),
        )
        execute(
            """
            INSERT INTO decision_logs (
                incident_id, decision_type, input_snapshot, calculated_severity,
                assigned_owner, escalation_route, sla_response_minutes, rationale,
                policy_version_id, confidence_score, rule_triggers, explanation
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                incident_id,
                "human_override",
                json.dumps({"original": incident["severity"], "override": override_severity, "reason": reason}),
                override_severity,
                incident["incident_commander"],
                incident["escalation_route"],
                incident["sla_response_minutes"],
                f"Human override approved by {approver or 'governance reviewer'}: {reason}",
                incident["policy_version_id"],
                incident["decision_confidence"],
                incident["decision_rule_triggers"],
                f"Human override moved severity from {incident['severity']} to {override_severity}. Reason: {reason}",
            ),
        )

    _add_timeline_event(incident_id, "override", requested_by, f"{approval_status} override to {override_severity}: {reason}")
    _log_audit("incident", incident_id, "human_override_submitted", requested_by, reason)
    return RedirectResponse(url=f"/incidents/{incident_id}", status_code=303)


@app.get("/decision-log", response_class=HTMLResponse)
async def decision_log(request: Request) -> HTMLResponse:
    logs = fetch_all(
        """
        SELECT dl.*, i.service_impacted, i.region, i.customer_impact,
               pv.version AS policy_version
        FROM decision_logs dl
        JOIN incidents i ON i.id = dl.incident_id
        LEFT JOIN policy_versions pv ON pv.id = dl.policy_version_id
        ORDER BY dl.created_at DESC
        """
    )
    return templates.TemplateResponse(request, "decision_log.html", {"logs": logs})


@app.get("/audit-trail", response_class=HTMLResponse)
async def audit_trail(request: Request) -> HTMLResponse:
    events = fetch_all("SELECT * FROM audit_events ORDER BY created_at DESC, id DESC")
    return templates.TemplateResponse(request, "audit_trail.html", {"events": events})


@app.get("/policy-versions", response_class=HTMLResponse)
async def policy_versions(request: Request) -> HTMLResponse:
    rows = fetch_all(
        """
        SELECT pv.*, COUNT(i.id) AS incident_count
        FROM policy_versions pv
        LEFT JOIN incidents i ON i.policy_version_id = pv.id
        GROUP BY pv.id
        ORDER BY pv.effective_date DESC
        """
    )
    return templates.TemplateResponse(request, "policy_versions.html", {"policy_versions": rows})


@app.get("/services", response_class=HTMLResponse)
async def services(request: Request) -> HTMLResponse:
    service_rows = fetch_all("SELECT * FROM services ORDER BY tier, name")
    tiers = fetch_all("SELECT * FROM service_tiers ORDER BY tier")
    return templates.TemplateResponse(
        request,
        "service_catalog.html",
        {"services": service_rows, "tiers": tiers},
    )


@app.get("/ownership", response_class=HTMLResponse)
async def ownership_matrix(request: Request) -> HTMLResponse:
    service_rows = fetch_all("SELECT * FROM services ORDER BY tier, name")
    return templates.TemplateResponse(request, "ownership_matrix.html", {"services": service_rows})


@app.get("/dependencies", response_class=HTMLResponse)
async def dependency_graph(request: Request) -> HTMLResponse:
    services = fetch_all("SELECT * FROM services ORDER BY tier, name")
    dependencies = fetch_all(
        """
        SELECT sd.*, s.name AS service_name, s.tier AS service_tier,
               d.name AS depends_on_name, d.tier AS depends_on_tier
        FROM service_dependencies sd
        JOIN services s ON s.id = sd.service_id
        JOIN services d ON d.id = sd.depends_on_service_id
        ORDER BY s.name, sd.criticality, d.name
        """
    )
    return templates.TemplateResponse(
        request,
        "dependency_graph.html",
        {"services": services, "dependencies": dependencies},
    )


@app.get("/reliability", response_class=HTMLResponse)
async def reliability_dashboard(request: Request) -> HTMLResponse:
    metrics = calculate_reliability_metrics()
    service_metrics = calculate_service_reliability()
    return templates.TemplateResponse(
        request,
        "reliability_dashboard.html",
        {
            "metrics": metrics,
            "service_metrics": service_metrics,
            "severity_counts": _severity_counts(),
            "severity_order": list(SEVERITY_SLA.keys()),
        },
    )


@app.get("/status", response_class=HTMLResponse)
async def status_page(request: Request) -> HTMLResponse:
    service_rows = fetch_all("SELECT * FROM services ORDER BY tier, name")
    return templates.TemplateResponse(request, "status_page.html", {"services": service_rows})


@app.post("/services/{service_id}/status")
async def update_service_status(service_id: int, request: Request) -> RedirectResponse:
    form = await request.form()
    status = _clean_text(form.get("status"), "Healthy")
    status_message = _clean_text(form.get("status_message"), "Operating normally.")
    actor = _clean_text(form.get("actor"), "Service Owner")
    execute(
        """
        UPDATE services
        SET status = ?, status_message = ?, last_status_update = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (status, status_message, service_id),
    )
    _log_audit("service", service_id, "status_updated", actor, f"{status}: {status_message}")
    return RedirectResponse(url="/status", status_code=303)


@app.get("/escalation-matrix", response_class=HTMLResponse)
async def escalation_matrix(request: Request) -> HTMLResponse:
    return await escalation_policies(request)


@app.get("/escalation-policies", response_class=HTMLResponse)
async def escalation_policies(request: Request) -> HTMLResponse:
    rules = fetch_all(
        """
        SELECT er.*, s.name AS service_name, s.tier
        FROM escalation_rules er
        JOIN services s ON s.id = er.service_id
        ORDER BY s.name, er.severity
        """
    )
    return templates.TemplateResponse(request, "escalation_policies.html", {"rules": rules})


@app.post("/escalation-policies/{rule_id}")
async def update_escalation_policy(rule_id: int, request: Request) -> RedirectResponse:
    form = await request.form()
    response_minutes = _parse_int(form.get("response_minutes"), 30)
    execute(
        """
        UPDATE escalation_rules
        SET route_name = ?, primary_contact = ?, secondary_contact = ?,
            executive_sponsor = ?, response_minutes = ?, communication_channel = ?,
            policy_intent = ?, is_active = ?
        WHERE id = ?
        """,
        (
            _clean_text(form.get("route_name"), "Escalation route"),
            _clean_text(form.get("primary_contact"), "Primary contact"),
            _clean_text(form.get("secondary_contact"), "Secondary contact"),
            _clean_text(form.get("executive_sponsor"), "Executive sponsor"),
            response_minutes,
            _clean_text(form.get("communication_channel"), "#incidents"),
            _clean_text(form.get("policy_intent"), "Governed incident response route."),
            1 if form.get("is_active") else 0,
            rule_id,
        ),
    )
    _log_audit("escalation_rule", rule_id, "policy_updated", "Platform Ops", "Escalation policy updated.")
    return RedirectResponse(url="/escalation-policies", status_code=303)


@app.get("/postmortems", response_class=HTMLResponse)
async def postmortems(request: Request) -> HTMLResponse:
    rows = fetch_all(
        """
        SELECT p.*, i.service_impacted, i.severity, i.status AS incident_status
        FROM postmortems p
        JOIN incidents i ON i.id = p.incident_id
        ORDER BY p.created_at DESC
        """
    )
    incidents = fetch_all("SELECT id, service_impacted, severity FROM incidents ORDER BY created_at DESC")
    return templates.TemplateResponse(request, "postmortems.html", {"postmortems": rows, "incidents": incidents})


@app.post("/postmortems")
async def create_postmortem(request: Request) -> RedirectResponse:
    form = await request.form()
    incident_id = _parse_int(form.get("incident_id"), 0)
    execute(
        """
        INSERT INTO postmortems (
            incident_id, author, summary, root_cause, customer_impact,
            corrective_actions, prevention_owner, due_date, status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            incident_id,
            _clean_text(form.get("author"), "Incident Commander"),
            _clean_text(form.get("summary"), "Postmortem summary"),
            _clean_text(form.get("root_cause"), "Root cause pending"),
            _clean_text(form.get("customer_impact"), "Customer impact pending"),
            _clean_text(form.get("corrective_actions"), "Corrective actions pending"),
            _clean_text(form.get("prevention_owner"), "Service Owner"),
            _clean_text(form.get("due_date"), ""),
            _clean_text(form.get("status"), "Open"),
        ),
    )
    execute("UPDATE incidents SET postmortem_required = 1, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (incident_id,))
    _add_timeline_event(incident_id, "postmortem", "Incident Commander", "Postmortem opened.")
    _log_audit("incident", incident_id, "postmortem_created", "Incident Commander", "Postmortem record created.")
    return RedirectResponse(url="/postmortems", status_code=303)


@app.get("/decision-review-board", response_class=HTMLResponse)
async def decision_review_board(request: Request) -> HTMLResponse:
    reviews = fetch_all(
        """
        SELECT dr.*, i.service_impacted, i.severity
        FROM decision_reviews dr
        JOIN incidents i ON i.id = dr.incident_id
        ORDER BY dr.created_at DESC
        """
    )
    incidents = fetch_all("SELECT id, service_impacted, severity FROM incidents ORDER BY created_at DESC")
    return templates.TemplateResponse(
        request,
        "decision_review_board.html",
        {"reviews": reviews, "incidents": incidents},
    )


@app.post("/decision-review-board")
async def create_decision_review(request: Request) -> RedirectResponse:
    form = await request.form()
    incident_id = _parse_int(form.get("incident_id"), 0)
    reviewer = _clean_text(form.get("reviewer"), "Platform Review Board")
    execute(
        """
        INSERT INTO decision_reviews (
            incident_id, reviewer, decision_quality, escalation_accuracy,
            notes, follow_up_action, status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            incident_id,
            reviewer,
            _clean_text(form.get("decision_quality"), "Pending"),
            _clean_text(form.get("escalation_accuracy"), "Pending"),
            _clean_text(form.get("notes"), "Review notes pending."),
            _clean_text(form.get("follow_up_action"), "No action recorded."),
            _clean_text(form.get("status"), "Pending"),
        ),
    )
    _add_timeline_event(incident_id, "review", reviewer, "Decision review recorded.")
    _log_audit("incident", incident_id, "decision_review_created", reviewer, "Decision review board record created.")
    return RedirectResponse(url="/decision-review-board", status_code=303)


@app.get("/overrides", response_class=HTMLResponse)
async def overrides(request: Request) -> HTMLResponse:
    rows = fetch_all(
        """
        SELECT ho.*, i.service_impacted, i.status AS incident_status
        FROM human_overrides ho
        JOIN incidents i ON i.id = ho.incident_id
        ORDER BY ho.created_at DESC
        """
    )
    incidents = fetch_all("SELECT id, service_impacted, severity FROM incidents ORDER BY created_at DESC")
    return templates.TemplateResponse(
        request,
        "overrides.html",
        {"overrides": rows, "incidents": incidents, "severity_order": list(SEVERITY_SLA.keys())},
    )


@app.get("/runbooks", response_class=HTMLResponse)
async def runbooks(request: Request) -> HTMLResponse:
    rows = fetch_all(
        """
        SELECT r.*, s.name AS service_name, s.tier
        FROM runbooks r
        JOIN services s ON s.id = r.service_id
        ORDER BY s.name, r.title
        """
    )
    services = fetch_all("SELECT id, name FROM services ORDER BY name")
    return templates.TemplateResponse(request, "runbooks.html", {"runbooks": rows, "services": services})


@app.post("/runbooks")
async def create_runbook(request: Request) -> RedirectResponse:
    form = await request.form()
    service_id = _parse_int(form.get("service_id"), 0)
    execute(
        """
        INSERT INTO runbooks (
            service_id, title, trigger, steps, owner, last_reviewed_at, status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            service_id,
            _clean_text(form.get("title"), "Runbook"),
            _clean_text(form.get("trigger"), "Incident trigger"),
            _clean_text(form.get("steps"), "1. Assess\n2. Mitigate\n3. Communicate"),
            _clean_text(form.get("owner"), "Service Owner"),
            _clean_text(form.get("last_reviewed_at"), datetime.today().strftime("%Y-%m-%d")),
            _clean_text(form.get("status"), "Active"),
        ),
    )
    _log_audit("service", service_id, "runbook_created", "Service Owner", "Runbook created.")
    return RedirectResponse(url="/runbooks", status_code=303)


@app.get("/api/incidents")
async def incidents_api() -> list[dict[str, Any]]:
    rows = fetch_all("SELECT * FROM incidents ORDER BY created_at DESC")
    return [dict(row) for row in rows]


@app.get("/api/services")
async def services_api() -> list[dict[str, Any]]:
    rows = fetch_all("SELECT * FROM services ORDER BY tier, name")
    return [dict(row) for row in rows]


@app.get("/api/dependencies")
async def dependencies_api() -> list[dict[str, Any]]:
    rows = fetch_all(
        """
        SELECT sd.*, s.name AS service_name, d.name AS depends_on_name
        FROM service_dependencies sd
        JOIN services s ON s.id = sd.service_id
        JOIN services d ON d.id = sd.depends_on_service_id
        ORDER BY s.name, d.name
        """
    )
    return [dict(row) for row in rows]


@app.get("/api/reliability")
async def reliability_api() -> dict[str, Any]:
    return calculate_reliability_metrics()


@app.get("/api/executive-summary")
async def executive_summary_api() -> dict[str, Any]:
    metrics = fetch_all("SELECT * FROM executive_metric_snapshots ORDER BY display_order")
    reliability = calculate_reliability_metrics()
    return {
        "metrics": [dict(row) for row in metrics],
        "impact": calculate_executive_impact(metrics, reliability),
        "active_policy": dict(get_active_policy_version() or {}),
    }


@app.get("/api/policy-versions")
async def policy_versions_api() -> list[dict[str, Any]]:
    rows = fetch_all("SELECT * FROM policy_versions ORDER BY effective_date DESC")
    return [dict(row) for row in rows]


@app.get("/api/status")
async def status_api() -> list[dict[str, Any]]:
    rows = fetch_all("SELECT id, name, tier, status, status_message, last_status_update FROM services ORDER BY tier, name")
    return [dict(row) for row in rows]


@app.get("/api/postmortems")
async def postmortems_api() -> list[dict[str, Any]]:
    rows = fetch_all("SELECT * FROM postmortems ORDER BY created_at DESC")
    return [dict(row) for row in rows]


@app.get("/api/runbooks")
async def runbooks_api() -> list[dict[str, Any]]:
    rows = fetch_all("SELECT * FROM runbooks ORDER BY title")
    return [dict(row) for row in rows]


@app.get("/api/audit-events")
async def audit_events_api() -> list[dict[str, Any]]:
    rows = fetch_all("SELECT * FROM audit_events ORDER BY created_at DESC")
    return [dict(row) for row in rows]


@app.get("/api/incidents/{incident_id}/timeline")
async def incident_timeline_api(incident_id: int) -> list[dict[str, Any]]:
    rows = fetch_all(
        "SELECT * FROM incident_timeline WHERE incident_id = ? ORDER BY created_at ASC, id ASC",
        (incident_id,),
    )
    return [dict(row) for row in rows]


def calculate_reliability_metrics() -> dict[str, Any]:
    incidents = fetch_all("SELECT * FROM incidents ORDER BY created_at DESC")
    total = len(incidents)
    mtta_values: list[float] = []
    mttr_values: list[float] = []
    sla_breaches = 0
    false_escalations = 0
    postmortem_required = 0

    for incident in incidents:
        detected_at = incident["detected_at"] or incident["created_at"]
        acknowledged_at = incident["acknowledged_at"]
        resolved_at = incident["resolved_at"]

        if acknowledged_at:
            mtta = _minutes_between(detected_at, acknowledged_at)
            if mtta is not None:
                mtta_values.append(mtta)
                if incident["sla_breached"] or mtta > int(incident["sla_response_minutes"]):
                    sla_breaches += 1
        elif incident["sla_breached"]:
            sla_breaches += 1

        if resolved_at:
            mttr = _minutes_between(detected_at, resolved_at)
            if mttr is not None:
                mttr_values.append(mttr)

        if incident["false_escalation"]:
            false_escalations += 1
        if incident["postmortem_required"]:
            postmortem_required += 1

    return {
        "incident_count": total,
        "mtta_minutes": _average(mtta_values),
        "mttr_minutes": _average(mttr_values),
        "sla_breach_rate": (sla_breaches / total * 100) if total else 0,
        "false_escalation_rate": (false_escalations / total * 100) if total else 0,
        "postmortem_required": postmortem_required,
        "open_incidents": len([row for row in incidents if row["status"] != "Resolved"]),
    }


def calculate_service_reliability() -> list[dict[str, Any]]:
    services = fetch_all("SELECT * FROM services ORDER BY tier, name")
    incidents = fetch_all("SELECT * FROM incidents")
    by_service: dict[int, list[Any]] = defaultdict(list)
    for incident in incidents:
        by_service[incident["service_id"]].append(incident)

    service_metrics: list[dict[str, Any]] = []
    for service in services:
        rows = by_service.get(service["id"], [])
        mtta_values = []
        mttr_values = []
        for row in rows:
            detected_at = row["detected_at"] or row["created_at"]
            if row["acknowledged_at"]:
                mtta = _minutes_between(detected_at, row["acknowledged_at"])
                if mtta is not None:
                    mtta_values.append(mtta)
            if row["resolved_at"]:
                mttr = _minutes_between(detected_at, row["resolved_at"])
                if mttr is not None:
                    mttr_values.append(mttr)
        service_metrics.append(
            {
                "name": service["name"],
                "tier": service["tier"],
                "owner": service["owner"],
                "status": service["status"],
                "incident_count": len(rows),
                "sev01_count": len([row for row in rows if row["severity"] in {"SEV0", "SEV1"}]),
                "sla_breaches": len([row for row in rows if row["sla_breached"]]),
                "mtta_minutes": _average(mtta_values),
                "mttr_minutes": _average(mttr_values),
            }
        )
    return service_metrics


def calculate_executive_impact(metrics: list[Any], reliability: dict[str, Any]) -> dict[str, Any]:
    metric_map = {row["metric_name"]: row for row in metrics}
    incident_count = int(reliability["incident_count"])
    mtta_saved = _metric_delta(metric_map, "MTTA") * incident_count
    mttr_saved = _metric_delta(metric_map, "MTTR") * incident_count
    sla_breach_delta = _metric_delta(metric_map, "SLA breach rate")
    false_escalation_delta = _metric_delta(metric_map, "False escalation rate")
    governed_impact = fetch_one(
        "SELECT COALESCE(SUM(estimated_impact_amount), 0) AS amount FROM incidents"
    )["amount"]
    return {
        "response_minutes_saved": max(0, mtta_saved + mttr_saved),
        "sla_breach_reduction": max(0, sla_breach_delta),
        "false_escalation_reduction": max(0, false_escalation_delta),
        "governed_impact": governed_impact,
        "summary": (
            "The platform makes incident decisions faster, more explainable, and easier to review "
            "by linking every severity recommendation to owners, policy version, SLA, and rule triggers."
        ),
    }


def calculate_incident_impact(incident_input: dict[str, Any]) -> float:
    revenue = float(incident_input.get("revenue_impact", 0))
    users = int(incident_input.get("users_affected", 0))
    duration = int(incident_input.get("duration_minutes", 0))
    user_disruption_value = min(users * duration * 0.15, 100000)
    return max(revenue, revenue + user_disruption_value)


def get_active_policy_version() -> Any:
    return fetch_one(
        """
        SELECT *
        FROM policy_versions
        WHERE is_active = 1
        ORDER BY effective_date DESC
        LIMIT 1
        """
    )


def _metric_delta(metric_map: dict[str, Any], metric_name: str) -> float:
    row = metric_map.get(metric_name)
    if not row:
        return 0
    return max(0.0, float(row["before_value"]) - float(row["after_value"]))


def _severity_counts() -> dict[str, int]:
    rows = fetch_all("SELECT severity, COUNT(*) AS count FROM incidents GROUP BY severity")
    return {row["severity"]: row["count"] for row in rows}


def _log_decision(
    incident_id: int,
    incident_input: dict[str, Any],
    decision: Any,
    policy_version_id: int | None,
) -> None:
    execute(
        """
        INSERT INTO decision_logs (
            incident_id, decision_type, input_snapshot, calculated_severity,
            assigned_owner, escalation_route, sla_response_minutes, rationale,
            policy_version_id, confidence_score, rule_triggers, explanation
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            incident_id,
            "severity_assignment",
            json.dumps(incident_input, indent=2),
            decision.severity,
            decision.incident_commander,
            decision.escalation_route,
            decision.sla_response_minutes,
            "\n".join(decision.rationale),
            policy_version_id,
            decision.confidence_score,
            "\n".join(decision.rule_triggers),
            " ".join(decision.rationale),
        ),
    )


def _add_timeline_event(incident_id: int, event_type: str, actor: str, note: str) -> None:
    execute(
        """
        INSERT INTO incident_timeline (incident_id, event_type, actor, note)
        VALUES (?, ?, ?, ?)
        """,
        (incident_id, event_type, actor, note),
    )


def _log_audit(entity_type: str, entity_id: int, action: str, actor: str, details: str) -> None:
    execute(
        """
        INSERT INTO audit_events (entity_type, entity_id, action, actor, details)
        VALUES (?, ?, ?, ?, ?)
        """,
        (entity_type, entity_id, action, actor, details),
    )


def _parse_int(value: Any, default: int) -> int:
    try:
        return max(0, int(str(value).replace(",", "").strip()))
    except (TypeError, ValueError):
        return default


def _parse_float(value: Any, default: float) -> float:
    try:
        return max(0.0, float(str(value).replace("$", "").replace(",", "").strip()))
    except (TypeError, ValueError):
        return default


def _clean_text(value: Any, default: str) -> str:
    cleaned = str(value or "").strip()
    return cleaned if cleaned else default


def _now() -> str:
    return datetime.now().replace(microsecond=0).isoformat(sep=" ")


def _parse_datetime(value: str) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", ""))
    except ValueError:
        return None


def _minutes_between(start: str, end: str) -> float | None:
    start_dt = _parse_datetime(start)
    end_dt = _parse_datetime(end)
    if not start_dt or not end_dt:
        return None
    return max(0.0, (end_dt - start_dt).total_seconds() / 60)


def _average(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0


def _is_lower_severity(candidate: str, current: str) -> bool:
    return SEVERITY_PRIORITY.get(candidate, 0) < SEVERITY_PRIORITY.get(current, 0)
