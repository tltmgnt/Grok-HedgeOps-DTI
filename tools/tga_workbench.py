"""Manual, loopback-only TGA workbench backed by a trusted local MathOS checkout."""
from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import subprocess
import sys
import time

MATHOS_REVISION = "65f3925ea9c98acc8b54774c72d4300766ffdbf3"
MAX_BYTES = 512 * 1024
REQUEST_TIMEOUT = 3.0
PAGE = Path(__file__).with_name("tga_workbench.html")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def load_mathos(root):
    """Operator-selected trusted code only; never download or install anything."""
    root = Path(root).resolve(strict=True)
    if not (root / "mathos" / "proof_analysis" / "tga_level6.py").is_file():
        raise ValueError("Expected a local MathOS repository checkout")
    def git(*args):
        return subprocess.check_output(
            ["git", "-C", str(root), *args], text=True, timeout=10
        ).strip()
    if git("rev-parse", "HEAD") != MATHOS_REVISION:
        raise ValueError("Checkout the documented MathOS revision first")
    if git("status", "--porcelain", "--untracked-files=all", "--", "mathos"):
        raise ValueError("MathOS source tree must be clean")
    sys.path.insert(0, str(root))
    from mathos.proof_analysis import gap_analysis, tga_level6, tga_engine
    from mathos import tga_theorem
    for module in (gap_analysis, tga_level6, tga_engine, tga_theorem):
        if not Path(module.__file__).resolve().is_relative_to(root):
            raise ValueError("Unexpected MathOS module location")
    return gap_analysis, tga_level6, tga_engine, tga_theorem


def graph_from_model(model, engine):
    claims, _, _, parser = engine
    if not isinstance(model, dict) or set(model) != {"schema", "goal", "claims"} or type(model["schema"]) is not int or model["schema"] != 1:
        raise ValueError("Expected schema 1, goal and claims")
    nodes = model["claims"]
    if not isinstance(nodes, dict) or not 1 <= len(nodes) <= 64:
        raise ValueError("Use 1–64 claims")
    native = {}
    labels = {}
    edges = 0
    for name, node in nodes.items():
        if not isinstance(node, dict) or not {"state", "routes"} <= node.keys() or not node.keys() <= {"state", "routes", "label", "note"}:
            raise ValueError("Invalid claim fields: " + name)
        label, note = node.get("label", name), node.get("note", "")
        if not isinstance(label, str) or not label.strip() or len(label) > 300 or not isinstance(note, str) or len(note) > 1500:
            raise ValueError("Invalid label or note")
        if not isinstance(node["routes"], list) or any(not isinstance(route, list) for route in node["routes"]):
            raise ValueError("Routes must be arrays of AND dependency arrays")
        edges += sum(len(route) for route in node["routes"])
        native[name] = {"state": node["state"], "routes": node["routes"]}
        labels[name] = (label, note)
    if edges > 256 or sum(node["state"] == "open" for node in native.values()) > 10:
        raise ValueError("Limit: 256 dependency references and 10 open leaves")
    graph, _, goal, _, _ = parser.parse_spec(
        {"schema": 1, "claims": native, "premises": [], "goal": model["goal"]}
    )
    return {k: claims.Claim(labels[k][0], c.state, c.routes, labels[k][1])
            for k, c in graph.items()}, goal


def analyze(model, engine):
    _, tga, solver, _ = engine
    graph, goal = graph_from_model(model, engine)
    limits = solver.Limits(max_nodes=64, max_edges=256, max_frontier=1024,
                           max_retained_sets=8192, max_work=300000)
    packet = tga.report(graph, goal, limits=limits)
    if packet.get("finite_oracle", {}).get("status") != "PASS":
        raise ValueError("No exact independently checked finite result within budget: " +
                         str(packet.get("reason", packet.get("status", "unknown"))))
    return {"mathos_revision": MATHOS_REVISION, "packet": packet,
            "execution_authorized": False, "mathematical_theorem_certified": False}


def verify(model, submitted, engine):
    """Bind replay to the current operator model, not just the submitted digest."""
    expected = analyze(model, engine)
    # JSON canonicalization preserves boolean/number distinctions that Python equality does not.
    def canonical(value):
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    if canonical(submitted) != canonical(expected):
        raise ValueError("Report differs from the current model or was modified")
    result = engine[1].replay(expected["packet"])
    if result.get("reproduced") is not True:
        raise ValueError("MathOS replay did not reproduce the report")
    return {"mathos_revision": MATHOS_REVISION, "replay": result,
            "execution_authorized": False, "mathematical_theorem_certified": False,
            "human_review_required": True}


def presets(engine):
    return {name: {"schema": 1, "goal": "target",
                   "claims": {k: {"label": c.label, "state": c.state,
                                  "routes": [list(r) for r in c.routes], "note": c.note}
                              for k, c in graph.items()}}
            for name, graph in engine[0].models().items()}


def handler(engine, port):
    allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(REQUEST_TIMEOUT)
            super().setup()

        def read_payload(self):
            if self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Expect"):
                raise ValueError("Unsupported request framing")
            lengths = self.headers.get_all("Content-Length", [])
            if len(lengths) != 1 or self.headers.get_all("Content-Type") != ["application/json"]:
                raise ValueError("Expected bounded JSON request")
            length = lengths[0]
            if not length.isascii() or not length.isdecimal() or len(length) > 6:
                raise ValueError("Invalid content length")
            size = int(length)
            if not 0 < size <= MAX_BYTES:
                raise ValueError("Expected bounded JSON request")
            deadline = time.monotonic() + REQUEST_TIMEOUT
            data = bytearray()
            while len(data) < size:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("Request body deadline exceeded")
                self.connection.settimeout(remaining)
                chunk = self.rfile.read1(min(65536, size - len(data)))
                if not chunk:
                    raise ValueError("Incomplete request body")
                data.extend(chunk)
            self.connection.settimeout(REQUEST_TIMEOUT)
            payload = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
            # Reject nonfinite numbers and unpaired Unicode surrogates before analysis.
            json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
            return payload

        def reply(self, status, data, mime="application/json; charset=utf-8"):
            raw = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False, allow_nan=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.end_headers()
            try:
                self.wfile.write(raw)
            except OSError:
                self.close_connection = True

        def permitted(self):
            hosts = self.headers.get_all("Host", [])
            return len(hosts) == 1 and hosts[0] in allowed_hosts

        def do_GET(self):
            if not self.permitted():
                return self.reply(403, {"error": "Local host required"})
            if self.path == "/":
                return self.reply(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            if self.path == "/api/presets":
                return self.reply(200, presets(engine))
            return self.reply(404, {"error": "Not found"})

        def do_POST(self):
            if not self.permitted() or self.headers.get_all("Origin") != ["http://" + self.headers.get("Host")]:
                return self.reply(403, {"error": "Same-origin local request required"})
            if self.path not in {"/api/analyze", "/api/verify"}:
                return self.reply(404, {"error": "Not found"})
            try:
                payload = self.read_payload()
                if self.path == "/api/analyze":
                    result = analyze(payload, engine)
                else:
                    if not isinstance(payload, dict) or set(payload) != {"model", "report"}:
                        raise ValueError("Expected model and report")
                    result = verify(payload["model"], payload["report"], engine)
                return self.reply(200, result)
            except TimeoutError:
                self.connection.settimeout(REQUEST_TIMEOUT)
                return self.reply(408, {"error": "Request body deadline exceeded"})
            except (ValueError, TypeError, KeyError, RecursionError) as exc:
                return self.reply(400, {"error": str(exc).encode("utf-8", "replace").decode("utf-8")})
            except Exception:
                return self.reply(500, {"error": "Local engine failed; no result accepted"})

        def log_message(self, *args):
            pass  # Do not log research inputs.

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mathos", required=True, type=Path, help="Trusted, pinned local MathOS checkout")
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a port between 1024 and 65535")
    engine = load_mathos(args.mathos)
    with HTTPServer(("127.0.0.1", args.port), handler(engine, args.port)) as server:
        print(f"Local TGA workbench: http://127.0.0.1:{args.port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
