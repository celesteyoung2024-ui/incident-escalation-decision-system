ALTER TABLE services ADD COLUMN backup_owner TEXT NOT NULL DEFAULT '';
ALTER TABLE services ADD COLUMN escalation_group TEXT NOT NULL DEFAULT '';
ALTER TABLE services ADD COLUMN sla_target_minutes INTEGER NOT NULL DEFAULT 120;
ALTER TABLE services ADD COLUMN status TEXT NOT NULL DEFAULT 'Healthy';
ALTER TABLE services ADD COLUMN status_message TEXT NOT NULL DEFAULT 'Operating normally.';
ALTER TABLE services ADD COLUMN last_status_update TEXT NOT NULL DEFAULT '';

ALTER TABLE escalation_rules ADD COLUMN policy_intent TEXT NOT NULL DEFAULT '';
ALTER TABLE escalation_rules ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1;

ALTER TABLE incidents ADD COLUMN detected_at TEXT NOT NULL DEFAULT '';
ALTER TABLE incidents ADD COLUMN acknowledged_at TEXT NOT NULL DEFAULT '';
ALTER TABLE incidents ADD COLUMN resolved_at TEXT NOT NULL DEFAULT '';
ALTER TABLE incidents ADD COLUMN expected_severity TEXT NOT NULL DEFAULT '';
ALTER TABLE incidents ADD COLUMN final_severity TEXT NOT NULL DEFAULT '';
ALTER TABLE incidents ADD COLUMN false_escalation INTEGER NOT NULL DEFAULT 0;
ALTER TABLE incidents ADD COLUMN sla_breached INTEGER NOT NULL DEFAULT 0;
ALTER TABLE incidents ADD COLUMN resolution_summary TEXT NOT NULL DEFAULT '';
ALTER TABLE incidents ADD COLUMN postmortem_required INTEGER NOT NULL DEFAULT 0;
ALTER TABLE incidents ADD COLUMN current_phase TEXT NOT NULL DEFAULT 'Investigating';

CREATE TABLE IF NOT EXISTS service_tiers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tier TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    default_sla_target_minutes INTEGER NOT NULL,
    review_cadence TEXT NOT NULL,
    ownership_expectation TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS service_dependencies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_id INTEGER NOT NULL,
    depends_on_service_id INTEGER NOT NULL,
    dependency_type TEXT NOT NULL,
    criticality TEXT NOT NULL,
    notes TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (service_id) REFERENCES services(id),
    FOREIGN KEY (depends_on_service_id) REFERENCES services(id),
    UNIQUE(service_id, depends_on_service_id, dependency_type)
);

CREATE TABLE IF NOT EXISTS runbooks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    trigger TEXT NOT NULL,
    steps TEXT NOT NULL,
    owner TEXT NOT NULL,
    last_reviewed_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Active',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (service_id) REFERENCES services(id)
);

CREATE TABLE IF NOT EXISTS postmortems (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id INTEGER NOT NULL,
    author TEXT NOT NULL,
    summary TEXT NOT NULL,
    root_cause TEXT NOT NULL,
    customer_impact TEXT NOT NULL,
    corrective_actions TEXT NOT NULL,
    prevention_owner TEXT NOT NULL,
    due_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Open',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (incident_id) REFERENCES incidents(id)
);

CREATE TABLE IF NOT EXISTS decision_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id INTEGER NOT NULL,
    reviewer TEXT NOT NULL,
    decision_quality TEXT NOT NULL,
    escalation_accuracy TEXT NOT NULL,
    notes TEXT NOT NULL,
    follow_up_action TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Pending',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (incident_id) REFERENCES incidents(id)
);

CREATE TABLE IF NOT EXISTS human_overrides (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id INTEGER NOT NULL,
    original_severity TEXT NOT NULL,
    override_severity TEXT NOT NULL,
    requested_by TEXT NOT NULL,
    reason TEXT NOT NULL,
    approval_status TEXT NOT NULL DEFAULT 'Pending',
    approver TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (incident_id) REFERENCES incidents(id)
);

CREATE TABLE IF NOT EXISTS audit_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    actor TEXT NOT NULL,
    details TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS incident_timeline (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    actor TEXT NOT NULL,
    note TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (incident_id) REFERENCES incidents(id)
);

