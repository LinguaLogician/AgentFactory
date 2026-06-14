from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Sequence

from harness.tools.base import ToolDefinition, ToolResult


class OpsStore:
    """SQLite-backed operational data store used by the Harness tools."""

    def __init__(self, database_path: Path, seed_sql_path: Path) -> None:
        self.database_path = database_path
        self.seed_sql_path = seed_sql_path

    def initialize(self, force: bool = False) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        if force and self.database_path.exists():
            self.database_path.unlink()
        if self.database_path.exists():
            return

        sql = self.seed_sql_path.read_text(encoding="utf-8")
        with self.connect() as connection:
            connection.executescript(sql)
            connection.commit()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def query(self, sql: str, params: Sequence[Any] = ()) -> List[Dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def one(self, sql: str, params: Sequence[Any] = ()) -> Dict[str, Any] | None:
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def execute(self, sql: str, params: Sequence[Any] = ()) -> int:
        with self.connect() as connection:
            cursor = connection.execute(sql, params)
            connection.commit()
            return int(cursor.lastrowid or cursor.rowcount)


def _required(args: Dict[str, Any], name: str) -> Any:
    value = args.get(name)
    if value is None or value == "":
        raise ValueError(f"Missing required argument: {name}")
    return value


def _safe_read_sql(sql: str) -> str:
    cleaned = sql.strip().rstrip(";")
    upper = cleaned.upper()
    if not (upper.startswith("SELECT ") or upper.startswith("WITH ")):
        raise ValueError("Only read-only SELECT/WITH queries are allowed.")
    if ";" in cleaned:
        raise ValueError("Multiple statements are not allowed.")
    if " LIMIT " not in upper:
        cleaned = f"{cleaned} LIMIT 50"
    return cleaned


def register_operations_tools(registry, store: OpsStore) -> None:
    def get_incident_context(args: Dict[str, Any]) -> ToolResult:
        incident_id = str(_required(args, "incident_id"))
        incident = store.one("SELECT * FROM incidents WHERE id = ?", (incident_id,))
        if not incident:
            return ToolResult(ok=False, error=f"Incident not found: {incident_id}")

        service_name = incident["service"]
        data = {
            "incident": incident,
            "service": store.one("SELECT * FROM services WHERE name = ?", (service_name,)),
            "recent_events": store.query(
                """
                SELECT at, source, level, message
                FROM events
                WHERE incident_id = ?
                ORDER BY at DESC
                LIMIT 20
                """,
                (incident_id,),
            ),
            "latest_metrics": store.query(
                """
                SELECT captured_at, service, latency_ms, error_rate, throughput_rps, provider_timeout_rate
                FROM service_metrics
                WHERE service = ?
                ORDER BY captured_at DESC
                LIMIT 8
                """,
                (service_name,),
            ),
            "recent_deployments": store.query(
                """
                SELECT service, version, deployed_at, actor, change_summary
                FROM deployments
                WHERE service = ?
                ORDER BY deployed_at DESC
                LIMIT 5
                """,
                (service_name,),
            ),
            "feature_flags": store.query(
                """
                SELECT name, enabled, updated_at, owner, description
                FROM feature_flags
                ORDER BY updated_at DESC
                LIMIT 20
                """
            ),
        }
        return ToolResult(ok=True, data=data)

    def query_operations_db(args: Dict[str, Any]) -> ToolResult:
        sql = _safe_read_sql(str(_required(args, "sql")))
        params = args.get("params") or []
        if not isinstance(params, list):
            raise ValueError("params must be a list.")
        return ToolResult(ok=True, data={"rows": store.query(sql, params), "sql": sql})

    def calculate_customer_impact(args: Dict[str, Any]) -> ToolResult:
        since = str(args.get("since", "2026-05-25T20:00:00+08:00"))
        rows = store.query(
            """
            SELECT
              status,
              failure_reason,
              region,
              COUNT(*) AS payment_count,
              ROUND(SUM(amount), 2) AS amount_total
            FROM payments
            WHERE created_at >= ?
            GROUP BY status, failure_reason, region
            ORDER BY payment_count DESC
            """,
            (since,),
        )
        totals = store.one(
            """
            SELECT
              COUNT(*) AS total_payments,
              SUM(CASE WHEN status = 'FAILED' THEN 1 ELSE 0 END) AS failed_payments,
              ROUND(100.0 * SUM(CASE WHEN status = 'FAILED' THEN 1 ELSE 0 END) / COUNT(*), 2) AS failed_rate
            FROM payments
            WHERE created_at >= ?
            """,
            (since,),
        )
        return ToolResult(ok=True, data={"since": since, "breakdown": rows, "totals": totals})

    def record_incident_update(args: Dict[str, Any]) -> ToolResult:
        incident_id = str(_required(args, "incident_id"))
        author = str(args.get("author", "incident-commander-agent"))
        note = str(_required(args, "note"))
        severity = args.get("severity")
        status = args.get("status")
        update_id = store.execute(
            """
            INSERT INTO incident_updates(incident_id, at, author, note, severity, status)
            VALUES(?, datetime('now'), ?, ?, ?, ?)
            """,
            (incident_id, author, note, severity, status),
        )
        if status or severity:
            current = store.one("SELECT severity, status FROM incidents WHERE id = ?", (incident_id,))
            if not current:
                return ToolResult(ok=False, error=f"Incident not found: {incident_id}")
            store.execute(
                """
                UPDATE incidents
                SET severity = COALESCE(?, severity), status = COALESCE(?, status)
                WHERE id = ?
                """,
                (severity, status, incident_id),
            )
        return ToolResult(ok=True, data={"incident_update_id": update_id})

    def create_change_request(args: Dict[str, Any]) -> ToolResult:
        incident_id = str(_required(args, "incident_id"))
        service = str(_required(args, "service"))
        action = str(_required(args, "action"))
        risk = str(args.get("risk", "medium"))
        rollback_plan = str(_required(args, "rollback_plan"))
        change_id = store.execute(
            """
            INSERT INTO change_requests(
              incident_id, service, action, risk, rollback_plan, status, created_at
            )
            VALUES(?, ?, ?, ?, ?, 'OPEN', datetime('now'))
            """,
            (incident_id, service, action, risk, rollback_plan),
        )
        return ToolResult(ok=True, data={"change_request_id": change_id, "status": "OPEN"})

    def toggle_feature_flag(args: Dict[str, Any]) -> ToolResult:
        flag_name = str(_required(args, "flag_name"))
        enabled = bool(_required(args, "enabled"))
        reason = str(_required(args, "reason"))
        existing = store.one("SELECT * FROM feature_flags WHERE name = ?", (flag_name,))
        if not existing:
            return ToolResult(ok=False, error=f"Feature flag not found: {flag_name}")
        store.execute(
            """
            UPDATE feature_flags
            SET enabled = ?, updated_at = datetime('now'), description = description || ' | last_action: ' || ?
            WHERE name = ?
            """,
            (1 if enabled else 0, reason, flag_name),
        )
        return ToolResult(
            ok=True,
            data={"flag_name": flag_name, "enabled": enabled, "reason": reason},
        )

    registry.register(
        ToolDefinition(
            name="get_incident_context",
            description="Load incident, service ownership, recent telemetry, deployments, and feature flags from the operations SQLite database.",
            input_schema={
                "type": "object",
                "required": ["incident_id"],
                "properties": {"incident_id": {"type": "string"}},
            },
            handler=get_incident_context,
            risk_level="read",
            tags=["sqlite", "incident"],
        )
    )
    registry.register(
        ToolDefinition(
            name="query_operations_db",
            description="Run a read-only SELECT/WITH query against the operations SQLite database.",
            input_schema={
                "type": "object",
                "required": ["sql"],
                "properties": {
                    "sql": {"type": "string"},
                    "params": {"type": "array"},
                },
            },
            handler=query_operations_db,
            risk_level="read",
            tags=["sqlite"],
        )
    )
    registry.register(
        ToolDefinition(
            name="calculate_customer_impact",
            description="Aggregate real payment rows since a timestamp to quantify customer impact.",
            input_schema={
                "type": "object",
                "properties": {"since": {"type": "string"}},
            },
            handler=calculate_customer_impact,
            risk_level="read",
            tags=["sqlite", "impact"],
        )
    )
    registry.register(
        ToolDefinition(
            name="record_incident_update",
            description="Write an incident timeline update into SQLite and optionally adjust status or severity.",
            input_schema={
                "type": "object",
                "required": ["incident_id", "note"],
                "properties": {
                    "incident_id": {"type": "string"},
                    "author": {"type": "string"},
                    "note": {"type": "string"},
                    "severity": {"type": "string"},
                    "status": {"type": "string"},
                },
            },
            handler=record_incident_update,
            risk_level="write",
            tags=["sqlite", "incident"],
        )
    )
    registry.register(
        ToolDefinition(
            name="create_change_request",
            description="Create a remediation change request in SQLite with explicit rollback plan.",
            input_schema={
                "type": "object",
                "required": ["incident_id", "service", "action", "rollback_plan"],
                "properties": {
                    "incident_id": {"type": "string"},
                    "service": {"type": "string"},
                    "action": {"type": "string"},
                    "risk": {"type": "string"},
                    "rollback_plan": {"type": "string"},
                },
            },
            handler=create_change_request,
            risk_level="write",
            tags=["sqlite", "change"],
        )
    )
    registry.register(
        ToolDefinition(
            name="toggle_feature_flag",
            description="Change a feature flag value in SQLite. This represents an operational action, not a mock.",
            input_schema={
                "type": "object",
                "required": ["flag_name", "enabled", "reason"],
                "properties": {
                    "flag_name": {"type": "string"},
                    "enabled": {"type": "boolean"},
                    "reason": {"type": "string"},
                },
            },
            handler=toggle_feature_flag,
            risk_level="action",
            tags=["sqlite", "feature-flag"],
        )
    )
