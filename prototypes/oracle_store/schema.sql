-- Venice Oracle SQLite schema, version 1.
-- Canonical schema for assertions, lifecycle, authority grants and governance events.
-- Existing version-0 databases are upgraded additively with IF NOT EXISTS.
BEGIN IMMEDIATE;

CREATE TABLE IF NOT EXISTS assertion_records (
          assertion_id TEXT PRIMARY KEY, namespace_id TEXT NOT NULL, graph_id TEXT NOT NULL,
          subject_key TEXT NOT NULL, predicate_key TEXT NOT NULL, object_key TEXT NOT NULL,
          envelope_json TEXT NOT NULL, content_digest TEXT NOT NULL,
          recorded_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
        );
        CREATE INDEX IF NOT EXISTS idx_assertion_subject ON assertion_records(namespace_id,graph_id,subject_key,predicate_key);
        CREATE INDEX IF NOT EXISTS idx_assertion_object ON assertion_records(namespace_id,graph_id,object_key,predicate_key);
        CREATE INDEX IF NOT EXISTS idx_assertion_predicate ON assertion_records(namespace_id,graph_id,predicate_key);
        CREATE TABLE IF NOT EXISTS lifecycle_events (
          event_id INTEGER PRIMARY KEY AUTOINCREMENT,
          assertion_id TEXT NOT NULL REFERENCES assertion_records(assertion_id),
          event_type TEXT NOT NULL, status TEXT NOT NULL, event_json TEXT NOT NULL,
          created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
        );
        CREATE INDEX IF NOT EXISTS idx_lifecycle_assertion ON lifecycle_events(assertion_id,event_id);
        CREATE TRIGGER IF NOT EXISTS trg_assertions_no_update
          BEFORE UPDATE ON assertion_records BEGIN SELECT RAISE(ABORT,'assertion records are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS trg_assertions_no_delete
          BEFORE DELETE ON assertion_records BEGIN SELECT RAISE(ABORT,'assertion records are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS trg_lifecycle_no_update
          BEFORE UPDATE ON lifecycle_events BEGIN SELECT RAISE(ABORT,'lifecycle events are append-only'); END;
        CREATE TRIGGER IF NOT EXISTS trg_lifecycle_no_delete
          BEFORE DELETE ON lifecycle_events BEGIN SELECT RAISE(ABORT,'lifecycle events are append-only'); END;

CREATE TABLE IF NOT EXISTS authority_grants (
          grant_id TEXT PRIMARY KEY, principal_id TEXT NOT NULL, action TEXT NOT NULL,
          resource_type TEXT NOT NULL, resource_id TEXT NOT NULL, issuer_id TEXT NOT NULL,
          status TEXT NOT NULL CHECK(status IN ('active','revoked','expired')),
          not_before TEXT NOT NULL, expires_at TEXT NOT NULL, created_at TEXT NOT NULL,
          revoked_at TEXT, grant_json TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_authority_grant_match
          ON authority_grants(principal_id,action,resource_type,resource_id,status);
        CREATE TABLE IF NOT EXISTS governance_events (
          seq INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT NOT NULL UNIQUE,
          event_type TEXT NOT NULL, subject_id TEXT NOT NULL,
          event_json TEXT NOT NULL, recorded_at TEXT NOT NULL
        );
        CREATE TRIGGER IF NOT EXISTS trg_governance_events_no_update
          BEFORE UPDATE ON governance_events BEGIN SELECT RAISE(ABORT,'governance events are append-only'); END;
        CREATE TRIGGER IF NOT EXISTS trg_governance_events_no_delete
          BEFORE DELETE ON governance_events BEGIN SELECT RAISE(ABORT,'governance events are append-only'); END;
        CREATE TRIGGER IF NOT EXISTS trg_authority_grants_no_delete
          BEFORE DELETE ON authority_grants BEGIN SELECT RAISE(ABORT,'authority grants are retained as historical records'); END;
        CREATE TRIGGER IF NOT EXISTS trg_authority_grants_immutable_scope
          BEFORE UPDATE ON authority_grants
          WHEN NEW.grant_id != OLD.grant_id OR NEW.principal_id != OLD.principal_id
            OR NEW.action != OLD.action OR NEW.resource_type != OLD.resource_type
            OR NEW.resource_id != OLD.resource_id OR NEW.issuer_id != OLD.issuer_id
            OR NEW.not_before != OLD.not_before OR NEW.expires_at != OLD.expires_at
            OR NEW.created_at != OLD.created_at
            OR (OLD.grant_json IS NOT NULL AND NEW.grant_json IS NOT NULL
              AND json_remove(NEW.grant_json,'$.status','$.revocation_ref') != json_remove(OLD.grant_json,'$.status','$.revocation_ref'))
          BEGIN SELECT RAISE(ABORT,'authority grant scope and issuer are immutable'); END;
        CREATE TRIGGER IF NOT EXISTS trg_authority_grants_no_reactivation
          BEFORE UPDATE ON authority_grants
          WHEN OLD.status IN ('revoked','expired') AND NEW.status != OLD.status
          BEGIN SELECT RAISE(ABORT,'revoked or expired authority grants cannot be reactivated'); END;

PRAGMA user_version = 1;
COMMIT;
