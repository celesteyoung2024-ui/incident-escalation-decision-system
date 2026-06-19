CREATE TABLE IF NOT EXISTS services (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    tier TEXT NOT NULL,
    owner TEXT NOT NULL,
    incident_commander TEXT NOT NULL,
    backup_commander TEXT NOT NULL,
    escalation_path TEXT NOT NULL,
    business_criticality TEXT NOT NULL,
    default_region TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS escalation_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_id INTEGER NOT NULL,
    severity TEXT NOT NULL,
    route_name TEXT NOT NULL,
    primary_contact TEXT NOT NULL,
    secondary_contact TEXT NOT NULL,
    executive_sponsor TEXT NOT NULL,
    response_minutes INTEGER NOT NULL,
    communication_channel TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (service_id) REFERENCES services(id),
    UNIQUE(service_id, severity)
);

CREATE TABLE IF NOT EXISTS incidents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_id INTEGER NOT NULL,
    service_impacted TEXT NOT NULL,
    users_affected INTEGER NOT NULL,
    revenue_impact REAL NOT NULL,
    duration_minutes INTEGER NOT NULL,
    dependency_affected TEXT NOT NULL,
    symptoms TEXT NOT NULL,
    region TEXT NOT NULL,
    customer_impact TEXT NOT NULL,
    severity TEXT NOT NULL,
    incident_commander TEXT NOT NULL,
    escalation_route TEXT NOT NULL,
    sla_response_minutes INTEGER NOT NULL,
    business_impact_summary TEXT NOT NULL,
    communication_template TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Open',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (service_id) REFERENCES services(id)
);

CREATE TABLE IF NOT EXISTS decision_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id INTEGER NOT NULL,
    decision_type TEXT NOT NULL,
    input_snapshot TEXT NOT NULL,
    calculated_severity TEXT NOT NULL,
    assigned_owner TEXT NOT NULL,
    escalation_route TEXT NOT NULL,
    sla_response_minutes INTEGER NOT NULL,
    rationale TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (incident_id) REFERENCES incidents(id)
);

