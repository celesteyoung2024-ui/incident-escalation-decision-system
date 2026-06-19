from __future__ import annotations

import sqlite3
import os
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
MIGRATIONS_DIR = BASE_DIR / "migrations"
DB_PATH = Path(os.getenv("INCIDENT_DB_PATH", str(DATA_DIR / "incidents.db")))


SERVICES = [
    {
        "name": "Payments",
        "tier": "Tier 0",
        "owner": "Payments Platform",
        "backup_owner": "Revenue Operations",
        "incident_commander": "Ava Chen",
        "backup_commander": "Marcus Lee",
        "escalation_group": "Revenue Critical Response",
        "escalation_path": "Payments IC -> Platform Director -> CFO",
        "business_criticality": "Revenue critical",
        "default_region": "Global",
        "sla_target_minutes": 5,
        "status": "Healthy",
        "status_message": "Payment authorization and settlement rails operating normally.",
    },
    {
        "name": "Auth",
        "tier": "Tier 0",
        "owner": "Identity Platform",
        "backup_owner": "Security Engineering",
        "incident_commander": "Noah Patel",
        "backup_commander": "Elena Garcia",
        "escalation_group": "Identity Critical Response",
        "escalation_path": "Identity IC -> CTO -> CEO Office",
        "business_criticality": "Access critical",
        "default_region": "Global",
        "sla_target_minutes": 5,
        "status": "Healthy",
        "status_message": "Authentication, sessions, and token services operating normally.",
    },
    {
        "name": "KYC",
        "tier": "Tier 1",
        "owner": "Compliance Operations",
        "backup_owner": "Regulatory Product",
        "incident_commander": "Maya Tan",
        "backup_commander": "Oliver Smith",
        "escalation_group": "Compliance Response",
        "escalation_path": "KYC IC -> Compliance Lead -> COO",
        "business_criticality": "Regulatory critical",
        "default_region": "APAC",
        "sla_target_minutes": 30,
        "status": "Degraded",
        "status_message": "Manual review queue is elevated in APAC; automated checks remain available.",
    },
    {
        "name": "Risk Engine",
        "tier": "Tier 1",
        "owner": "Risk Platform",
        "backup_owner": "Data Platform",
        "incident_commander": "Priya Shah",
        "backup_commander": "Daniel Wong",
        "escalation_group": "Risk Decisioning Response",
        "escalation_path": "Risk IC -> Head of Risk -> COO",
        "business_criticality": "Decision critical",
        "default_region": "Global",
        "sla_target_minutes": 30,
        "status": "Healthy",
        "status_message": "Risk scoring and policy decisioning operating normally.",
    },
    {
        "name": "Notification Service",
        "tier": "Tier 2",
        "owner": "Customer Messaging",
        "backup_owner": "Customer Operations",
        "incident_commander": "Liam Brown",
        "backup_commander": "Sofia Novak",
        "escalation_group": "Customer Communications",
        "escalation_path": "Messaging IC -> Customer Ops Lead",
        "business_criticality": "Customer experience",
        "default_region": "Regional",
        "sla_target_minutes": 120,
        "status": "Maintenance",
        "status_message": "Scheduled template migration in progress for non-critical campaigns.",
    },
]


SERVICE_TIERS = [
    {
        "tier": "Tier 0",
        "description": "Customer-facing, revenue, access, ledger, or safety-critical platform capability.",
        "default_sla_target_minutes": 5,
        "review_cadence": "Monthly",
        "ownership_expectation": "Named primary and backup owner, executive sponsor, tested runbook.",
    },
    {
        "tier": "Tier 1",
        "description": "Material customer, compliance, risk, or operational workflow dependency.",
        "default_sla_target_minutes": 30,
        "review_cadence": "Quarterly",
        "ownership_expectation": "Named owner, backup owner, active escalation group, reviewed runbook.",
    },
    {
        "tier": "Tier 2",
        "description": "Support or experience service with graceful degradation paths.",
        "default_sla_target_minutes": 120,
        "review_cadence": "Semiannual",
        "ownership_expectation": "Named owner and operational support contact.",
    },
]


SLA_BY_SEVERITY = {
    "SEV0": 5,
    "SEV1": 15,
    "SEV2": 30,
    "SEV3": 120,
    "SEV4": 480,
}


DEPENDENCIES = [
    ("Payments", "Auth", "upstream", "Critical", "Checkout requires session validation and token refresh."),
    ("Payments", "Risk Engine", "upstream", "Critical", "Payment approval depends on transaction risk scoring."),
    ("Payments", "Notification Service", "downstream", "High", "Receipts and payment status updates are sent after authorization."),
    ("KYC", "Auth", "upstream", "High", "KYC workflows require identity and account context."),
    ("KYC", "Risk Engine", "downstream", "High", "Risk policies consume KYC verification outcomes."),
    ("Risk Engine", "KYC", "upstream", "High", "Risk decisions consume customer verification state."),
    ("Notification Service", "Auth", "upstream", "Medium", "Customer messaging preferences are tied to account identity."),
    ("Auth", "Notification Service", "downstream", "Medium", "Security alerts and OTP fallback messages use notifications."),
]


RUNBOOKS = [
    (
        "Payments",
        "Payment authorization outage",
        "SEV0/SEV1 authorization failures or sustained payment timeout rate above threshold.",
        "1. Confirm gateway and ledger health.\n2. Freeze risky retry logic.\n3. Engage banking partner escalation.\n4. Publish customer-facing update.\n5. Validate recovery with synthetic checkout.",
        "Payments Platform",
        "2026-06-01",
        "Active",
    ),
    (
        "Auth",
        "Login and token degradation",
        "Global login failure, token refresh failures, or account access incident.",
        "1. Check identity provider health.\n2. Validate token signing keys.\n3. Route users to fallback auth path.\n4. Notify Security Engineering.\n5. Monitor login success rate.",
        "Identity Platform",
        "2026-05-28",
        "Active",
    ),
    (
        "KYC",
        "KYC queue surge",
        "Automated verification backlog exceeds compliance operating threshold.",
        "1. Segment affected region.\n2. Enable manual review surge staffing.\n3. Pause non-critical rechecks.\n4. Notify Compliance Lead.\n5. Publish internal ops note.",
        "Compliance Operations",
        "2026-05-18",
        "Active",
    ),
    (
        "Risk Engine",
        "Risk scoring latency",
        "P95 scoring latency breaches decisioning SLO or fallback policy activates.",
        "1. Check feature store latency.\n2. Inspect model serving health.\n3. Move to conservative policy fallback.\n4. Notify Risk Ops.\n5. Backtest decisions after recovery.",
        "Risk Platform",
        "2026-05-22",
        "Active",
    ),
    (
        "Notification Service",
        "Notification delivery delay",
        "Critical transactional notifications delayed beyond customer promise.",
        "1. Check queue depth.\n2. Confirm provider delivery status.\n3. Prioritize transactional topics.\n4. Notify Customer Ops.\n5. Reconcile delayed messages.",
        "Customer Messaging",
        "2026-04-30",
        "Active",
    ),
]


POLICY_VERSIONS = [
    {
        "version": "v1.0-mvp",
        "effective_date": "2026-05-01",
        "changed_by": "Platform Ops",
        "change_reason": "Initial severity rubric for SEV0-SEV4 incident routing.",
        "summary": "User impact, revenue exposure, duration, service tier, and customer impact drive deterministic severity.",
        "is_active": 0,
    },
    {
        "version": "v1.1-governance",
        "effective_date": "2026-06-01",
        "changed_by": "Decision Review Board",
        "change_reason": "Added override governance, service tier policy, and audit-ready explanations.",
        "summary": "Introduces rule-trigger explainability, confidence score, policy version linkage, and Tier 0 override handling.",
        "is_active": 1,
    },
]


EXECUTIVE_METRIC_SNAPSHOTS = [
    {
        "metric_name": "MTTA",
        "before_value": 41,
        "after_value": 24,
        "unit": "min",
        "business_impact": "Faster ownership assignment reduces ambiguity during customer-impacting incidents.",
        "display_order": 1,
    },
    {
        "metric_name": "MTTR",
        "before_value": 118,
        "after_value": 73,
        "unit": "min",
        "business_impact": "Earlier escalation and runbook routing shorten recovery time.",
        "display_order": 2,
    },
    {
        "metric_name": "SLA breach rate",
        "before_value": 38,
        "after_value": 20,
        "unit": "%",
        "business_impact": "Clear SLA ownership improves response discipline for regulated operations.",
        "display_order": 3,
    },
    {
        "metric_name": "False escalation rate",
        "before_value": 32,
        "after_value": 18,
        "unit": "%",
        "business_impact": "Explainable severity decisions reduce alert fatigue and executive noise.",
        "display_order": 4,
    },
]


SAMPLE_INCIDENTS = [
    {
        "service": "Auth",
        "users_affected": 18000,
        "revenue_impact": 12000,
        "duration_minutes": 38,
        "dependency_affected": "Identity provider",
        "symptoms": "Login timeout and token refresh errors",
        "region": "Global",
        "customer_impact": "Customers intermittently unable to access accounts",
        "severity": "SEV1",
        "sla_response_minutes": 15,
        "status": "Resolved",
        "detected_at": "2026-06-12 09:05:00",
        "acknowledged_at": "2026-06-12 09:13:00",
        "resolved_at": "2026-06-12 10:02:00",
        "false_escalation": 0,
        "sla_breached": 0,
        "resolution_summary": "Rolled traffic back to stable identity provider route.",
        "postmortem_required": 1,
    },
    {
        "service": "KYC",
        "users_affected": 2400,
        "revenue_impact": 8000,
        "duration_minutes": 95,
        "dependency_affected": "Vendor API",
        "symptoms": "Delayed document verification decisions",
        "region": "APAC",
        "customer_impact": "New customers experienced onboarding delays",
        "severity": "SEV2",
        "sla_response_minutes": 30,
        "status": "Resolved",
        "detected_at": "2026-06-09 13:20:00",
        "acknowledged_at": "2026-06-09 13:58:00",
        "resolved_at": "2026-06-09 15:18:00",
        "false_escalation": 0,
        "sla_breached": 1,
        "resolution_summary": "Moved APAC checks to backup provider and cleared review backlog.",
        "postmortem_required": 1,
    },
    {
        "service": "Notification Service",
        "users_affected": 900,
        "revenue_impact": 0,
        "duration_minutes": 22,
        "dependency_affected": "Email provider",
        "symptoms": "Delayed receipt emails",
        "region": "EU",
        "customer_impact": "Customers received receipts late, no transaction failure",
        "severity": "SEV3",
        "sla_response_minutes": 120,
        "status": "Resolved",
        "detected_at": "2026-06-05 18:00:00",
        "acknowledged_at": "2026-06-05 18:26:00",
        "resolved_at": "2026-06-05 18:44:00",
        "false_escalation": 1,
        "sla_breached": 0,
        "resolution_summary": "Provider queue drained; review confirmed SEV3 was sufficient.",
        "postmortem_required": 0,
    },
]


def get_connection() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.commit()
        _run_migrations(connection)


def _run_migrations(connection: sqlite3.Connection) -> None:
    migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    for migration_file in migration_files:
        version = migration_file.stem
        applied = connection.execute(
            "SELECT 1 FROM schema_migrations WHERE version = ?",
            (version,),
        ).fetchone()
        if applied:
            continue
        connection.executescript(migration_file.read_text(encoding="utf-8"))
        connection.execute("INSERT INTO schema_migrations (version) VALUES (?)", (version,))
        connection.commit()


def seed_database() -> None:
    with get_connection() as connection:
        _seed_services(connection)
        _seed_service_tiers(connection)
        _seed_policy_versions(connection)
        _seed_executive_metric_snapshots(connection)
        _seed_escalation_rules(connection)
        _seed_dependencies(connection)
        _seed_runbooks(connection)
        _seed_sample_incidents(connection)
        _seed_governance_records(connection)
        _backfill_decision_explanations(connection)


def _seed_services(connection: sqlite3.Connection) -> None:
    for service in SERVICES:
        connection.execute(
            """
            INSERT INTO services (
                name, tier, owner, incident_commander, backup_commander,
                escalation_path, business_criticality, default_region,
                backup_owner, escalation_group, sla_target_minutes,
                status, status_message, last_status_update
            )
            VALUES (
                :name, :tier, :owner, :incident_commander, :backup_commander,
                :escalation_path, :business_criticality, :default_region,
                :backup_owner, :escalation_group, :sla_target_minutes,
                :status, :status_message, CURRENT_TIMESTAMP
            )
            ON CONFLICT(name) DO UPDATE SET
                tier = excluded.tier,
                owner = excluded.owner,
                incident_commander = excluded.incident_commander,
                backup_commander = excluded.backup_commander,
                escalation_path = excluded.escalation_path,
                business_criticality = excluded.business_criticality,
                default_region = excluded.default_region,
                backup_owner = excluded.backup_owner,
                escalation_group = excluded.escalation_group,
                sla_target_minutes = excluded.sla_target_minutes,
                status = excluded.status,
                status_message = excluded.status_message
            """,
            service,
        )


def _seed_service_tiers(connection: sqlite3.Connection) -> None:
    for tier in SERVICE_TIERS:
        connection.execute(
            """
            INSERT INTO service_tiers (
                tier, description, default_sla_target_minutes, review_cadence, ownership_expectation
            )
            VALUES (
                :tier, :description, :default_sla_target_minutes, :review_cadence, :ownership_expectation
            )
            ON CONFLICT(tier) DO UPDATE SET
                description = excluded.description,
                default_sla_target_minutes = excluded.default_sla_target_minutes,
                review_cadence = excluded.review_cadence,
                ownership_expectation = excluded.ownership_expectation
            """,
            tier,
        )


def _seed_policy_versions(connection: sqlite3.Connection) -> None:
    for policy in POLICY_VERSIONS:
        connection.execute(
            """
            INSERT INTO policy_versions (
                version, effective_date, changed_by, change_reason,
                summary, is_active
            )
            VALUES (
                :version, :effective_date, :changed_by, :change_reason,
                :summary, :is_active
            )
            ON CONFLICT(version) DO UPDATE SET
                effective_date = excluded.effective_date,
                changed_by = excluded.changed_by,
                change_reason = excluded.change_reason,
                summary = excluded.summary,
                is_active = excluded.is_active
            """,
            policy,
        )


def _seed_executive_metric_snapshots(connection: sqlite3.Connection) -> None:
    for metric in EXECUTIVE_METRIC_SNAPSHOTS:
        connection.execute(
            """
            INSERT INTO executive_metric_snapshots (
                metric_name, before_value, after_value, unit, business_impact, display_order
            )
            VALUES (
                :metric_name, :before_value, :after_value, :unit, :business_impact, :display_order
            )
            ON CONFLICT(metric_name) DO UPDATE SET
                before_value = excluded.before_value,
                after_value = excluded.after_value,
                unit = excluded.unit,
                business_impact = excluded.business_impact,
                display_order = excluded.display_order
            """,
            metric,
        )


def _seed_escalation_rules(connection: sqlite3.Connection) -> None:
    services = connection.execute("SELECT * FROM services ORDER BY id").fetchall()
    for service in services:
        service_slug = service["name"].lower().replace(" ", "-")
        for severity, response_minutes in SLA_BY_SEVERITY.items():
            sponsor = "CEO Office" if severity == "SEV0" else "Executive Sponsor"
            if severity in {"SEV2", "SEV3", "SEV4"}:
                sponsor = service["owner"]
            connection.execute(
                """
                INSERT INTO escalation_rules (
                    service_id, severity, route_name, primary_contact, secondary_contact,
                    executive_sponsor, response_minutes, communication_channel,
                    policy_intent, is_active
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                ON CONFLICT(service_id, severity) DO UPDATE SET
                    route_name = excluded.route_name,
                    primary_contact = excluded.primary_contact,
                    secondary_contact = excluded.secondary_contact,
                    executive_sponsor = excluded.executive_sponsor,
                    response_minutes = excluded.response_minutes,
                    communication_channel = excluded.communication_channel,
                    policy_intent = excluded.policy_intent,
                    is_active = 1
                """,
                (
                    service["id"],
                    severity,
                    f"{service['name']} {severity} response route",
                    service["incident_commander"],
                    service["backup_commander"],
                    sponsor,
                    response_minutes,
                    f"#incident-{service_slug}",
                    f"Route {severity} incidents for {service['name']} with clear ownership, sponsor, and SLA.",
                ),
            )


def _seed_dependencies(connection: sqlite3.Connection) -> None:
    service_ids = _service_ids(connection)
    for service_name, depends_on_name, dependency_type, criticality, notes in DEPENDENCIES:
        connection.execute(
            """
            INSERT OR IGNORE INTO service_dependencies (
                service_id, depends_on_service_id, dependency_type, criticality, notes
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (service_ids[service_name], service_ids[depends_on_name], dependency_type, criticality, notes),
        )


def _seed_runbooks(connection: sqlite3.Connection) -> None:
    service_ids = _service_ids(connection)
    for service_name, title, trigger, steps, owner, last_reviewed_at, status in RUNBOOKS:
        existing = connection.execute(
            "SELECT 1 FROM runbooks WHERE service_id = ? AND title = ?",
            (service_ids[service_name], title),
        ).fetchone()
        if existing:
            continue
        connection.execute(
            """
            INSERT INTO runbooks (
                service_id, title, trigger, steps, owner, last_reviewed_at, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (service_ids[service_name], title, trigger, steps, owner, last_reviewed_at, status),
        )


def _seed_sample_incidents(connection: sqlite3.Connection) -> None:
    count = connection.execute("SELECT COUNT(*) AS count FROM incidents").fetchone()["count"]
    if count >= 4:
        return

    service_ids = _service_ids(connection)
    commanders = {
        row["name"]: row
        for row in connection.execute("SELECT * FROM services").fetchall()
    }

    for sample in SAMPLE_INCIDENTS:
        existing = connection.execute(
            """
            SELECT 1 FROM incidents
            WHERE service_impacted = ? AND detected_at = ? AND symptoms = ?
            """,
            (sample["service"], sample["detected_at"], sample["symptoms"]),
        ).fetchone()
        if existing:
            continue

        service = commanders[sample["service"]]
        summary = (
            f"{sample['service']} incident in {sample['region']} affecting "
            f"{sample['users_affected']:,} users with estimated "
            f"${sample['revenue_impact']:,.0f} revenue exposure over "
            f"{sample['duration_minutes']} minutes. Customer impact: {sample['customer_impact']}."
        )
        comms = (
            f"[{sample['severity']}] {sample['service']} incident update\n"
            f"Status: {sample['status']}\n"
            f"Region: {sample['region']}\n"
            f"Impact: {sample['customer_impact']}\n"
            f"Owner: {service['incident_commander']}\n"
            f"Next update: within {sample['sla_response_minutes']} minutes\n"
        )
        incident_id = connection.execute(
            """
            INSERT INTO incidents (
                service_id, service_impacted, users_affected, revenue_impact, duration_minutes,
                dependency_affected, symptoms, region, customer_impact, severity,
                incident_commander, escalation_route, sla_response_minutes,
                business_impact_summary, communication_template, status,
                detected_at, acknowledged_at, resolved_at, expected_severity,
                final_severity, false_escalation, sla_breached, resolution_summary,
                postmortem_required, current_phase, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                service_ids[sample["service"]],
                sample["service"],
                sample["users_affected"],
                sample["revenue_impact"],
                sample["duration_minutes"],
                sample["dependency_affected"],
                sample["symptoms"],
                sample["region"],
                sample["customer_impact"],
                sample["severity"],
                service["incident_commander"],
                service["escalation_path"],
                sample["sla_response_minutes"],
                summary,
                comms,
                sample["status"],
                sample["detected_at"],
                sample["acknowledged_at"],
                sample["resolved_at"],
                sample["severity"],
                sample["severity"],
                sample["false_escalation"],
                sample["sla_breached"],
                sample["resolution_summary"],
                sample["postmortem_required"],
                "Resolved",
                sample["detected_at"],
                sample["resolved_at"],
            ),
        ).lastrowid
        connection.execute(
            """
            INSERT INTO decision_logs (
                incident_id, decision_type, input_snapshot, calculated_severity,
                assigned_owner, escalation_route, sla_response_minutes, rationale
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                incident_id,
                "demo_seed_decision",
                "{}",
                sample["severity"],
                service["incident_commander"],
                service["escalation_path"],
                sample["sla_response_minutes"],
                "Seeded portfolio incident showing lifecycle, reliability, and governance metrics.",
            ),
        )


def _seed_governance_records(connection: sqlite3.Connection) -> None:
    incidents = connection.execute("SELECT * FROM incidents ORDER BY id").fetchall()
    if not incidents:
        return

    for incident in incidents:
        _seed_timeline_for_incident(connection, incident)

    postmortem_count = connection.execute("SELECT COUNT(*) AS count FROM postmortems").fetchone()["count"]
    if postmortem_count == 0:
        resolved = [row for row in incidents if row["status"] == "Resolved"]
        if resolved:
            incident = resolved[0]
            connection.execute(
                """
                INSERT INTO postmortems (
                    incident_id, author, summary, root_cause, customer_impact,
                    corrective_actions, prevention_owner, due_date, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    incident["id"],
                    "Ava Chen",
                    "Authentication degradation increased login latency and caused intermittent access failures.",
                    "Provider routing regression increased token validation latency during regional failover.",
                    "Customers saw intermittent login failures until traffic was rolled back.",
                    "Add synthetic login probes by region; require failover config review before provider changes.",
                    "Identity Platform",
                    "2026-06-30",
                    "Open",
                ),
            )

    review_count = connection.execute("SELECT COUNT(*) AS count FROM decision_reviews").fetchone()["count"]
    if review_count == 0:
        for incident in incidents[:3]:
            connection.execute(
                """
                INSERT INTO decision_reviews (
                    incident_id, reviewer, decision_quality, escalation_accuracy,
                    notes, follow_up_action, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    incident["id"],
                    "Platform Review Board",
                    "Strong",
                    "Accurate" if not incident["false_escalation"] else "Over-escalated",
                    "Decision evidence, ownership, and SLA were captured for audit.",
                    "Review severity threshold tuning during monthly governance review.",
                    "Reviewed",
                ),
            )

    override_count = connection.execute("SELECT COUNT(*) AS count FROM human_overrides").fetchone()["count"]
    if override_count == 0:
        notification = connection.execute(
            "SELECT * FROM incidents WHERE service_impacted = 'Notification Service' LIMIT 1"
        ).fetchone()
        if notification:
            connection.execute(
                """
                INSERT INTO human_overrides (
                    incident_id, original_severity, override_severity, requested_by,
                    reason, approval_status, approver
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    notification["id"],
                    "SEV2",
                    notification["severity"],
                    "Customer Ops Lead",
                    "Impact was delayed receipts only; no transaction failure or regulatory exposure.",
                    "Approved",
                    "Platform Review Board",
                ),
            )

    audit_count = connection.execute("SELECT COUNT(*) AS count FROM audit_events").fetchone()["count"]
    if audit_count == 0:
        for incident in incidents:
            connection.execute(
                """
                INSERT INTO audit_events (entity_type, entity_id, action, actor, details)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    "incident",
                    incident["id"],
                    "seeded_for_portfolio",
                    "system",
                    f"Incident #{incident['id']} included in governance and reliability demo dataset.",
                ),
            )


def _backfill_decision_explanations(connection: sqlite3.Connection) -> None:
    policy_version_id = _active_policy_version_id(connection)
    connection.execute(
        """
        UPDATE incidents
        SET policy_version_id = COALESCE(policy_version_id, ?),
            decision_confidence = CASE WHEN decision_confidence = 0 THEN 82 ELSE decision_confidence END,
            decision_rule_triggers = CASE
                WHEN decision_rule_triggers = '' THEN 'Historical decision backfilled with service tier, customer impact, and SLA routing triggers.'
                ELSE decision_rule_triggers
            END,
            estimated_impact_amount = CASE
                WHEN estimated_impact_amount = 0 THEN revenue_impact
                ELSE estimated_impact_amount
            END
        """,
        (policy_version_id,),
    )
    connection.execute(
        """
        UPDATE decision_logs
        SET policy_version_id = COALESCE(policy_version_id, ?),
            confidence_score = CASE WHEN confidence_score = 0 THEN 82 ELSE confidence_score END,
            rule_triggers = CASE
                WHEN rule_triggers = '' THEN 'Historical decision backfilled with service tier, customer impact, and SLA routing triggers.'
                ELSE rule_triggers
            END,
            explanation = CASE
                WHEN explanation = '' THEN rationale
                ELSE explanation
            END
        """,
        (policy_version_id,),
    )


def _seed_timeline_for_incident(connection: sqlite3.Connection, incident: sqlite3.Row) -> None:
    existing = connection.execute(
        "SELECT 1 FROM incident_timeline WHERE incident_id = ? LIMIT 1",
        (incident["id"],),
    ).fetchone()
    if existing:
        return

    detected_at = incident["detected_at"] or incident["created_at"]
    connection.execute(
        """
        INSERT INTO incident_timeline (incident_id, event_type, actor, note, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (incident["id"], "detected", "System", "Incident detected and entered into decision system.", detected_at),
    )
    if incident["acknowledged_at"]:
        connection.execute(
            """
            INSERT INTO incident_timeline (incident_id, event_type, actor, note, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                incident["id"],
                "acknowledged",
                incident["incident_commander"],
                "Incident commander acknowledged ownership and SLA clock.",
                incident["acknowledged_at"],
            ),
        )
    if incident["resolved_at"]:
        connection.execute(
            """
            INSERT INTO incident_timeline (incident_id, event_type, actor, note, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                incident["id"],
                "resolved",
                incident["incident_commander"],
                incident["resolution_summary"] or "Incident resolved.",
                incident["resolved_at"],
            ),
        )


def _service_ids(connection: sqlite3.Connection) -> dict[str, int]:
    rows = connection.execute("SELECT id, name FROM services").fetchall()
    return {row["name"]: row["id"] for row in rows}


def _active_policy_version_id(connection: sqlite3.Connection) -> int | None:
    row = connection.execute(
        "SELECT id FROM policy_versions WHERE is_active = 1 ORDER BY effective_date DESC LIMIT 1"
    ).fetchone()
    return int(row["id"]) if row else None


def fetch_all(query: str, parameters: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
    with get_connection() as connection:
        return connection.execute(query, parameters).fetchall()


def fetch_one(query: str, parameters: tuple[Any, ...] = ()) -> sqlite3.Row | None:
    with get_connection() as connection:
        return connection.execute(query, parameters).fetchone()


def execute(query: str, parameters: tuple[Any, ...] = ()) -> int:
    with get_connection() as connection:
        cursor = connection.execute(query, parameters)
        connection.commit()
        return int(cursor.lastrowid)
