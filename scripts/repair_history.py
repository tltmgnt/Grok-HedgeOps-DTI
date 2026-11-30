"""TDR-06: local advisory repair history. No network, SDK, or trading access."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sqlite3

ZERO = "0" * 64
FILES = {"requirements.in", "requirements.txt", "requirements-dev.txt"}
VERSIONS = ("3.10", "3.12", "3.13")
GATES = {"prepare-manifest", "resolve-runtime", "resolve-dev", "reproducibility",
         "impact-analysis", "publish-patch"} | {
             f"{kind}-{v}" for kind in ("runtime", "test", "audit") for v in VERSIONS}
CATEGORIES = {"artifact-integrity", "security-policy", "security-review",
              "python-compatibility", "dependency-resolution", "lock-reproducibility",
              "evidence-integrity", "api-contract", "software-regression", "environment",
              "manifest-policy", "unknown"}
REASONS = ("incorrect-evidence", "new-security-finding", "superseded", "manual-review")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def hex_id(value, length=64):
    return isinstance(value, str) and re.fullmatch(f"[0-9a-f]{{{length}}}", value) is not None


def digests(value):
    return (isinstance(value, dict) and set(value) == FILES
            and all(hex_id(v) for v in value.values()))


def summarize(report_bytes, patch_bytes=None):
    """Keep only allowlisted fields; candidate status is a local report claim."""
    report = json.loads(report_bytes)
    if not isinstance(report, dict):
        raise ValueError("expected an evidence object")
    target, base = report.get("target"), report.get("base_sha")
    if not isinstance(target, str) or not re.fullmatch(r"3\.\d+\.\d+", target):
        raise ValueError("invalid target")
    if not hex_id(base, 40):
        raise ValueError("missing or invalid base commit; pre-checkout failures are not recorded")
    status = report.get("status")
    if status not in ("failed", "candidate-ready-for-review"):
        raise ValueError("unrecognized outcome")
    results = report.get("results", {})
    if not isinstance(results, dict) or not set(results).issubset(GATES):
        raise ValueError("unrecognized validation graph")
    states, categories = {}, set()
    for gate, outcome in results.items():
        if not isinstance(outcome, dict) or outcome.get("status") not in ("passed", "failed", "blocked"):
            raise ValueError("invalid gate outcome")
        states[gate] = outcome["status"]
        failure = outcome.get("failure")
        if isinstance(failure, dict) and failure.get("category") in CATEGORIES:
            categories.add(failure["category"])
    failure = report.get("failure")
    if isinstance(failure, dict) and failure.get("category") in CATEGORIES:
        categories.add(failure["category"])
    result = {"report_sha256": sha(report_bytes), "base_sha": base,
              "target": target, "reported_status": status, "gates": states,
              "categories": sorted(categories), "original_hashes": None,
              "candidate_hashes": None, "patch_sha256": None}
    if digests(report.get("original_hashes")):
        result["original_hashes"] = report["original_hashes"]
    if status == "candidate-ready-for-review":
        if (set(states) != GATES or set(states.values()) != {"passed"}
                or result["original_hashes"] is None or not digests(report.get("candidate_hashes"))
                or patch_bytes is None or not hex_id(report.get("patch_sha256"))
                or sha(patch_bytes) != report["patch_sha256"] or not patch_bytes
                or report.get("failure") is not None):
            raise ValueError("candidate evidence incomplete or inconsistent")
        result["candidate_hashes"] = report["candidate_hashes"]
        result["patch_sha256"] = report["patch_sha256"]
    elif patch_bytes is not None or report.get("patch_sha256") or report.get("candidate_hashes"):
        raise ValueError("failed run contains unrevoked candidate evidence")
    return result


class Ledger:
    """SQLite serializes appends; the hash chain detects edits relative to a trusted head."""

    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=10, isolation_level=None)
        self.db.execute("CREATE TABLE IF NOT EXISTS events "
                        "(seq INTEGER PRIMARY KEY, body TEXT NOT NULL, digest TEXT NOT NULL UNIQUE)")

    def close(self):
        self.db.close()

    def verify(self, expected_head=None):
        previous, entries = ZERO, []
        for seq, body, digest in self.db.execute("SELECT seq,body,digest FROM events ORDER BY seq"):
            event = json.loads(body)
            if (seq != len(entries) or event.get("sequence") != seq
                    or event.get("previous") != previous or canonical(event) != body
                    or sha(body.encode()) != digest):
                raise ValueError("repair history chain verification failed")
            entries.append((digest, event))
            previous = digest
        if expected_head is not None and previous != expected_head:
            raise ValueError("repair history differs from externally retained head")
        return previous, entries

    def _append(self, kind, payload, expected_head=None):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            previous, entries = self.verify(expected_head)
            records = {event["payload"]["report_sha256"]: (digest, event)
                       for digest, event in entries if event["kind"] == "record"}
            revoked = {event["payload"]["report_sha256"] for _, event in entries
                       if event["kind"] == "revoke"}
            identity = payload["report_sha256"]
            if kind == "record" and identity in records:
                raise ValueError("report already recorded")
            if kind == "revoke" and (identity not in records or identity in revoked):
                raise ValueError("unknown or already revoked report")
            event = {"sequence": len(entries), "previous": previous, "kind": kind,
                     "at_utc": datetime.now(timezone.utc).isoformat(), "payload": payload}
            body = canonical(event)
            digest = sha(body.encode())
            self.db.execute("INSERT INTO events VALUES (?,?,?)", (len(entries), body, digest))
            self.db.execute("COMMIT")
            return digest
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def record(self, report_bytes, patch_bytes=None, expected_head=None):
        return self._append("record", summarize(report_bytes, patch_bytes), expected_head)

    def revoke(self, report_id, reason, expected_head=None):
        if not hex_id(report_id) or reason not in REASONS:
            raise ValueError("invalid revocation")
        return self._append("revoke", {"report_sha256": report_id, "reason": reason}, expected_head)

    def lookup(self, target=None, base=None, expected_head=None):
        head, entries = self.verify(expected_head)
        revoked = {event["payload"]["report_sha256"]: event["payload"]["reason"]
                   for _, event in entries if event["kind"] == "revoke"}
        records = []
        for _, event in entries:
            if event["kind"] != "record":
                continue
            payload = event["payload"]
            if (target is not None and payload["target"] != target
                    or base is not None and payload["base_sha"] != base):
                continue
            reason = revoked.get(payload["report_sha256"])
            records.append({**payload, "revoked": reason is not None, "revocation_reason": reason})
        return {"head": head, "records": records, "mode": "advisory-only",
                "fresh_validation_required": True}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--expected-head", help="Externally retained SHA-256 chain head")
    sub = parser.add_subparsers(dest="operation", required=True)
    record = sub.add_parser("record")
    record.add_argument("evidence", type=Path)
    record.add_argument("--patch", type=Path)
    revoke = sub.add_parser("revoke")
    revoke.add_argument("report_sha256")
    revoke.add_argument("--reason", required=True, choices=REASONS)
    lookup = sub.add_parser("lookup")
    lookup.add_argument("--target")
    lookup.add_argument("--base")
    sub.add_parser("verify")
    args = parser.parse_args(argv)
    if args.expected_head is not None and not hex_id(args.expected_head):
        parser.error("expected head must be a SHA-256 digest")
    root = Path(__file__).resolve().parents[1]
    location = args.ledger.resolve()
    if location == root or root in location.parents:
        parser.error("keep the repair history outside the repository")
    ledger = Ledger(location)
    try:
        if args.operation == "record":
            result = {"head": ledger.record(args.evidence.read_bytes(),
                      args.patch.read_bytes() if args.patch else None, args.expected_head)}
        elif args.operation == "revoke":
            result = {"head": ledger.revoke(args.report_sha256, args.reason, args.expected_head)}
        elif args.operation == "lookup":
            result = ledger.lookup(args.target, args.base, args.expected_head)
        else:
            head, events = ledger.verify(args.expected_head)
            result = {"head": head, "event_count": len(events)}
        print(json.dumps(result, indent=2))
    finally:
        ledger.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
