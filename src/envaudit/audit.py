"""Compare a candidate env file against a schema env file."""

from __future__ import annotations

import json

from envaudit.model import (
    DUPLICATE,
    EMPTY,
    MISSING,
    AuditReport,
    Finding,
    SchemaKey,
    duplicate_keys,
    index_by_key,
    parse_env_file,
)


def load_schema(path):
    entries = parse_env_file(path)
    return [SchemaKey(name=entry.key, default=entry.value) for entry in entries]


def audit_entries(entries, schema, env_path, schema_path):
    report = AuditReport(env_path=env_path, schema_path=schema_path)
    actual = index_by_key(entries)
    for requirement in schema:
        if not requirement.required:
            continue
        entry = actual.get(requirement.name)
        if entry is None:
            report.add(Finding(requirement.name, MISSING, "key is absent from the env file"))
            continue
        if entry.is_empty and not requirement.default:
            report.add(Finding(requirement.name, EMPTY, f"empty value on line {entry.line_no}"))
    for name in duplicate_keys(entries):
        report.add(Finding(name, DUPLICATE, "key is defined more than once"))
    return report


def audit(env_path, schema_path):
    entries = parse_env_file(env_path)
    schema = load_schema(schema_path)
    return audit_entries(entries, schema, env_path, schema_path)


def render_text(report):
    lines = [f"{report.env_path} vs {report.schema_path}"]
    if report.ok:
        lines.append("all required keys are present")
        return "\n".join(lines)
    for finding in report.findings:
        lines.append(f"{finding.kind:9} {finding.key:24} {finding.detail}")
    counts = report.counts()
    lines.append(
        f"summary: {counts[MISSING]} missing, {counts[EMPTY]} empty, {counts[DUPLICATE]} duplicate"
    )
    return "\n".join(lines)


def render_json(report):
    payload = {
        "env": str(report.env_path),
        "schema": str(report.schema_path),
        "ok": report.ok,
        "counts": report.counts(),
        "findings": [finding.as_dict() for finding in report.findings],
    }
    return json.dumps(payload, indent=2, sort_keys=True)
