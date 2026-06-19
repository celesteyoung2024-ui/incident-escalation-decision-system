CREATE TABLE IF NOT EXISTS policy_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    version TEXT NOT NULL UNIQUE,
    effective_date TEXT NOT NULL,
    changed_by TEXT NOT NULL,
    change_reason TEXT NOT NULL,
    summary TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS executive_metric_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_name TEXT NOT NULL UNIQUE,
    before_value REAL NOT NULL,
    after_value REAL NOT NULL,
    unit TEXT NOT NULL,
    business_impact TEXT NOT NULL,
    display_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

ALTER TABLE incidents ADD COLUMN policy_version_id INTEGER;
ALTER TABLE incidents ADD COLUMN decision_confidence INTEGER NOT NULL DEFAULT 0;
ALTER TABLE incidents ADD COLUMN decision_rule_triggers TEXT NOT NULL DEFAULT '';
ALTER TABLE incidents ADD COLUMN estimated_impact_amount REAL NOT NULL DEFAULT 0;

ALTER TABLE decision_logs ADD COLUMN policy_version_id INTEGER;
ALTER TABLE decision_logs ADD COLUMN confidence_score INTEGER NOT NULL DEFAULT 0;
ALTER TABLE decision_logs ADD COLUMN rule_triggers TEXT NOT NULL DEFAULT '';
ALTER TABLE decision_logs ADD COLUMN explanation TEXT NOT NULL DEFAULT '';

