"""Dataclasses and dotenv parsing for the env file auditor."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

MISSING = "missing"
EMPTY = "empty"
DUPLICATE = "duplicate"

KEY_START = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_")
KEY_CHARS = KEY_START | frozenset("0123456789")


class EnvParseError(ValueError):
    """Raised when a line cannot be read as a KEY=value assignment."""

    def __init__(self, path, line_no, message):
        super().__init__(f"{path}:{line_no}: {message}")
        self.path = path
        self.line_no = line_no
        self.message = message


@dataclass(frozen=True)
class EnvEntry:
    """One KEY=value assignment read from an env file."""

    key: str
    value: str
    line_no: int
    quoted: bool = False

    @property
    def is_empty(self):
        return self.value.strip() == ""


@dataclass(frozen=True)
class SchemaKey:
    """A key that the reference env file declares."""

    name: str
    default: str = ""
    required: bool = True


@dataclass(frozen=True)
class Finding:
    """A single problem found while auditing an env file."""

    key: str
    kind: str
    detail: str

    def as_dict(self):
        return {"key": self.key, "kind": self.kind, "detail": self.detail}


@dataclass
class AuditReport:
    """Collected findings for one env file against one schema file."""

    env_path: Path
    schema_path: Path
    findings: list = field(default_factory=list)

    def add(self, finding):
        self.findings.append(finding)

    @property
    def ok(self):
        return not self.findings

    def counts(self):
        summary = {MISSING: 0, EMPTY: 0, DUPLICATE: 0}
        for finding in self.findings:
            summary[finding.kind] = summary.get(finding.kind, 0) + 1
        return summary


def is_valid_key(key):
    if not key or key[0] not in KEY_START:
        return False
    return all(char in KEY_CHARS for char in key)


def strip_quotes(raw):
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        return raw[1:-1], True
    return raw, False


def split_assignment(line):
    key, sep, raw = line.partition("=")
    if not sep:
        raise ValueError("expected KEY=value")
    key = key.strip()
    if key.startswith("export "):
        key = key[len("export "):].strip()
    if not is_valid_key(key):
        raise ValueError(f"invalid key {key!r}")
    return key, raw.strip()


def parse_line(line, line_no):
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
        return None
    key, raw = split_assignment(stripped)
    value, quoted = strip_quotes(raw)
    return EnvEntry(key=key, value=value, line_no=line_no, quoted=quoted)


def parse_text(text, path="<text>"):
    entries = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        try:
            entry = parse_line(line, line_no)
        except ValueError as exc:
            raise EnvParseError(path, line_no, str(exc)) from exc
        if entry is not None:
            entries.append(entry)
    return entries


def parse_env_file(path):
    path = Path(path)
    return parse_text(path.read_text(encoding="utf-8"), path)


def index_by_key(entries):
    indexed = {}
    for entry in entries:
        indexed.setdefault(entry.key, entry)
    return indexed


def duplicate_keys(entries):
    seen = set()
    repeated = set()
    for entry in entries:
        if entry.key in seen:
            repeated.add(entry.key)
        seen.add(entry.key)
    return sorted(repeated)
