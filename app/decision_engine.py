from __future__ import annotations

from dataclasses import dataclass
from typing import Any


SEVERITY_SLA = {
    "SEV0": 5,
    "SEV1": 15,
    "SEV2": 30,
    "SEV3": 120,
    "SEV4": 480,
}

SEVERITY_PRIORITY = {
    "SEV4": 0,
    "SEV3": 1,
    "SEV2": 2,
    "SEV1": 3,
    "SEV0": 4,
}

BUSINESS_CRITICAL_TERMS = ("revenue", "access", "regulatory", "decision")
CRITICAL_DEPENDENCIES = ("database", "ledger", "bank", "auth", "payment", "kyc", "risk", "gateway")
SEVERE_SYMPTOMS = ("outage", "unavailable", "data loss", "security", "breach", "incorrect decision")
DEGRADED_SYMPTOMS = ("latency", "timeout", "degraded", "failed", "error", "delayed")


@dataclass(frozen=True)
class IncidentDecision:
    severity: str
    incident_commander: str
    escalation_route: str
    sla_response_minutes: int
    business_impact_summary: str
    communication_template: str
    rationale: list[str]
    rule_triggers: list[str]
    confidence_score: int
    score: int


def evaluate_incident(
    incident: dict[str, Any],
    service: dict[str, Any],
    rule: dict[str, Any] | None = None,
) -> IncidentDecision:
    score, rationale, rule_triggers = _score_incident(incident, service)
    severity = _severity_from_score(score)
    severity = _apply_overrides(severity, incident, service, rationale, rule_triggers)

    sla_response_minutes = int(rule["response_minutes"]) if rule else SEVERITY_SLA[severity]
    incident_commander = service["incident_commander"]
    route_name = rule["route_name"] if rule else service["escalation_path"]
    escalation_route = _format_route(service, rule, route_name)
    summary = _business_impact_summary(incident, service)
    comms = _communication_template(incident, service, severity, incident_commander, escalation_route, sla_response_minutes)
    confidence_score = _confidence_score(score, len(rule_triggers), severity)

    rationale.append(f"Final severity: {severity} with {sla_response_minutes} minute response SLA.")
    rule_triggers.append(f"POLICY_SLA_{severity}: response target set to {sla_response_minutes} minutes.")

    return IncidentDecision(
        severity=severity,
        incident_commander=incident_commander,
        escalation_route=escalation_route,
        sla_response_minutes=sla_response_minutes,
        business_impact_summary=summary,
        communication_template=comms,
        rationale=rationale,
        rule_triggers=rule_triggers,
        confidence_score=confidence_score,
        score=score,
    )


def _score_incident(incident: dict[str, Any], service: dict[str, Any]) -> tuple[int, list[str], list[str]]:
    score = 0
    rationale: list[str] = []
    rule_triggers: list[str] = []

    users = int(incident["users_affected"])
    revenue = float(incident["revenue_impact"])
    duration = int(incident["duration_minutes"])
    impact = incident["customer_impact"].strip().lower()
    dependency = incident["dependency_affected"].strip().lower()
    dependency_status = str(incident.get("dependency_status", "")).strip().lower()
    customer_tier = str(incident.get("customer_tier", "")).strip().lower()
    symptoms = incident["symptoms"].strip().lower()
    region = incident["region"].strip().lower()
    criticality = service["business_criticality"].strip().lower()
    tier = service["tier"].strip().lower()

    user_points = _band_points(users, [(100000, 45), (10000, 35), (1000, 25), (100, 15), (1, 5)])
    score += user_points
    if user_points:
        rationale.append(f"User impact contributes {user_points} points for {users:,} affected users.")
        rule_triggers.append(f"USER_IMPACT_{user_points}: {users:,} affected users crossed a severity scoring band.")

    revenue_points = _band_points(revenue, [(100000, 45), (25000, 35), (5000, 25), (1, 10)])
    score += revenue_points
    if revenue_points:
        rationale.append(f"Revenue exposure contributes {revenue_points} points for ${revenue:,.0f}.")
        rule_triggers.append(f"REVENUE_EXPOSURE_{revenue_points}: ${revenue:,.0f} estimated exposure crossed a scoring band.")

    duration_points = _band_points(duration, [(240, 30), (60, 20), (15, 10), (1, 3)])
    score += duration_points
    if duration_points:
        rationale.append(f"Duration contributes {duration_points} points after {duration} minutes.")
        rule_triggers.append(f"DURATION_{duration_points}: incident duration of {duration} minutes increased severity confidence.")

    if any(term in impact for term in ("widespread", "unable", "blocked", "severe", "outage")):
        score += 35
        rationale.append("Customer impact is widespread or blocking.")
        rule_triggers.append("CUSTOMER_BLOCKING: customer impact indicates blocked or widespread user harm.")
    elif any(term in impact for term in ("degraded", "partial", "intermittent", "high")):
        score += 20
        rationale.append("Customer impact is degraded or intermittent.")
        rule_triggers.append("CUSTOMER_DEGRADED: customer impact indicates degraded or intermittent experience.")
    elif impact and "none" not in impact:
        score += 10
        rationale.append("Customer impact is present but limited.")
        rule_triggers.append("CUSTOMER_LIMITED: customer impact exists but appears bounded.")

    if any(term in dependency for term in CRITICAL_DEPENDENCIES):
        score += 15
        rationale.append("A critical platform dependency is affected.")
        rule_triggers.append("DEPENDENCY_CRITICAL: dependency maps to a critical platform component.")
    elif dependency and dependency not in {"none", "n/a", "na"}:
        score += 8
        rationale.append("A non-critical dependency is affected.")
        rule_triggers.append("DEPENDENCY_PRESENT: dependency impact detected.")

    if dependency_status in {"down", "outage", "unavailable", "failed"}:
        score += 18
        rationale.append("Dependency status indicates an outage or unavailable upstream.")
        rule_triggers.append("DEPENDENCY_STATUS_DOWN: upstream/downstream dependency is unavailable.")
    elif dependency_status in {"degraded", "partial", "latency"}:
        score += 10
        rationale.append("Dependency status indicates degradation.")
        rule_triggers.append("DEPENDENCY_STATUS_DEGRADED: dependency is degraded rather than healthy.")

    if tier == "tier 0":
        score += 25
        rationale.append("Service is Tier 0.")
        rule_triggers.append("SERVICE_TIER_0: service tier requires highest response discipline.")
    elif tier == "tier 1":
        score += 15
        rationale.append("Service is Tier 1.")
        rule_triggers.append("SERVICE_TIER_1: material platform service increases severity floor.")
    elif any(term in criticality for term in BUSINESS_CRITICAL_TERMS):
        score += 8
        rationale.append("Service has elevated business criticality.")
        rule_triggers.append("BUSINESS_CRITICALITY: service criticality adds decision weight.")

    if customer_tier in {"enterprise", "strategic", "vip"}:
        score += 12
        rationale.append("Customer tier indicates strategic or enterprise exposure.")
        rule_triggers.append("CUSTOMER_TIER_ENTERPRISE: strategic customer segment increases business impact.")
    elif customer_tier in {"paid", "business"}:
        score += 6
        rationale.append("Customer tier indicates paying customer exposure.")
        rule_triggers.append("CUSTOMER_TIER_PAID: paying customer impact increases business impact.")

    if any(term in symptoms for term in SEVERE_SYMPTOMS):
        score += 30
        rationale.append("Symptoms include outage, data, security, or correctness risk.")
        rule_triggers.append("SYMPTOM_SEVERE: outage, data, security, or correctness risk detected.")
    elif any(term in symptoms for term in DEGRADED_SYMPTOMS):
        score += 15
        rationale.append("Symptoms indicate degraded service quality.")
        rule_triggers.append("SYMPTOM_DEGRADED: symptoms show degraded platform behavior.")

    if any(term in region for term in ("global", "multi", "all", "multiple")):
        score += 15
        rationale.append("Incident spans multiple regions.")
        rule_triggers.append("REGION_MULTI: incident spans multiple regions.")
    elif region:
        score += 5
        rationale.append("Incident is region-scoped.")
        rule_triggers.append("REGION_SCOPED: incident impact is region-scoped.")

    rationale.append(f"Decision score: {score}.")
    return score, rationale, rule_triggers


def _band_points(value: float, bands: list[tuple[float, int]]) -> int:
    for minimum, points in bands:
        if value >= minimum:
            return points
    return 0


def _severity_from_score(score: int) -> str:
    if score >= 120:
        return "SEV0"
    if score >= 85:
        return "SEV1"
    if score >= 55:
        return "SEV2"
    if score >= 25:
        return "SEV3"
    return "SEV4"


def _apply_overrides(
    severity: str,
    incident: dict[str, Any],
    service: dict[str, Any],
    rationale: list[str],
    rule_triggers: list[str],
) -> str:
    users = int(incident["users_affected"])
    revenue = float(incident["revenue_impact"])
    duration = int(incident["duration_minutes"])
    impact = incident["customer_impact"].lower()
    symptoms = incident["symptoms"].lower()
    tier = service["tier"].lower()

    if users >= 250000 or revenue >= 250000:
        rationale.append("Override: extreme user or revenue exposure requires SEV0.")
        rule_triggers.append("OVERRIDE_EXTREME_EXPOSURE: extreme user or revenue exposure requires SEV0.")
        return "SEV0"

    if tier == "tier 0" and duration >= 15 and any(term in impact for term in ("widespread", "blocked", "unable")):
        rationale.append("Override: Tier 0 blocking impact for 15+ minutes requires SEV0.")
        rule_triggers.append("OVERRIDE_TIER0_BLOCKING: Tier 0 blocking impact for 15+ minutes requires SEV0.")
        return "SEV0"

    if any(term in symptoms for term in ("data loss", "security", "breach")):
        severity = _raise_to_at_least(severity, "SEV1")
        rationale.append("Override: data or security risk cannot be below SEV1.")
        rule_triggers.append("OVERRIDE_SECURITY_DATA: data or security risk cannot be below SEV1.")

    return severity


def _raise_to_at_least(current: str, minimum: str) -> str:
    if SEVERITY_PRIORITY[current] < SEVERITY_PRIORITY[minimum]:
        return minimum
    return current


def _confidence_score(score: int, trigger_count: int, severity: str) -> int:
    if severity == "SEV0":
        band_floor = 120
    elif severity == "SEV1":
        band_floor = 85
    elif severity == "SEV2":
        band_floor = 55
    elif severity == "SEV3":
        band_floor = 25
    else:
        band_floor = 0
    distance_bonus = min(18, max(0, score - band_floor) // 3)
    trigger_bonus = min(24, trigger_count * 3)
    confidence = 58 + distance_bonus + trigger_bonus
    return int(max(55, min(98, confidence)))


def _format_route(service: dict[str, Any], rule: dict[str, Any] | None, route_name: str) -> str:
    if not rule:
        return f"{route_name}: {service['incident_commander']} -> {service['backup_commander']}"
    return (
        f"{route_name}: {rule['primary_contact']} -> {rule['secondary_contact']} "
        f"-> {rule['executive_sponsor']} via {rule['communication_channel']}"
    )


def _business_impact_summary(incident: dict[str, Any], service: dict[str, Any]) -> str:
    return (
        f"{service['name']} incident in {incident['region']} affecting "
        f"{int(incident['users_affected']):,} users with estimated "
        f"${float(incident['revenue_impact']):,.0f} revenue exposure over "
        f"{int(incident['duration_minutes'])} minutes. Customer impact: "
        f"{incident['customer_impact']}."
    )


def _communication_template(
    incident: dict[str, Any],
    service: dict[str, Any],
    severity: str,
    owner: str,
    escalation_route: str,
    sla_minutes: int,
) -> str:
    return (
        f"[{severity}] {service['name']} incident update\n"
        f"Status: Investigating\n"
        f"Region: {incident['region']}\n"
        f"Impact: {incident['customer_impact']}\n"
        f"Symptoms: {incident['symptoms']}\n"
        f"Owner: {owner}\n"
        f"Escalation: {escalation_route}\n"
        f"Next update: within {sla_minutes} minutes\n"
    )
