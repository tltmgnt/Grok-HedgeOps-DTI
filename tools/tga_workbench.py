"""Manual, loopback-only TGA workbench backed by a trusted local MathOS checkout."""
from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import subprocess
import sys

MATHOS_REVISION = "65f3925ea9c98acc8b54774c72d4300766ffdbf3"
MAX_BYTES = 512 * 1024
PAGE = Path(__file__).with_name("tga_workbench.html")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate key: " + key)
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
    if submitted != expected:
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


def run_demo(engine):
    """Analyze and replay a synthetic product-readiness dependency graph."""
    model = {
        "schema": 1,
        "goal": "review_ready",
        "claims": {
            "cli_check": {"state": "open", "routes": []},
            "browser_check": {"state": "open", "routes": []},
            "contract": {"state": "open", "routes": []},
            "offline_demo": {
                "state": "derived", "routes": [["cli_check"], ["browser_check"]],
            },
            "review_ready": {
                "state": "derived", "routes": [["offline_demo", "contract"]],
            },
        },
    }
    report = analyze(model, engine)
    verification = verify(model, report, engine)
    return {"model": model, "report": report, "verification": verification}


def handler(engine, port):
    allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(BaseHTTPRequestHandler):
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
            self.wfile.write(raw)

        def permitted(self):
            return self.headers.get("Host") in allowed_hosts

        def do_GET(self):
            if not self.permitted():
                return self.reply(403, {"error": "Local host required"})
            if self.path == "/":
                return self.reply(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            if self.path == "/api/presets":
                return self.reply(200, presets(engine))
            return self.reply(404, {"error": "Not found"})

        def do_POST(self):
            if not self.permitted() or self.headers.get("Origin") not in {"http://" + host for host in allowed_hosts}:
                return self.reply(403, {"error": "Same-origin local request required"})
            if self.path not in {"/api/analyze", "/api/verify"}:
                return self.reply(404, {"error": "Not found"})
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= MAX_BYTES or self.headers.get("Content-Type") != "application/json":
                    raise ValueError("Expected bounded JSON request")
                payload = json.loads(self.rfile.read(size), object_pairs_hook=unique)
                if self.path == "/api/analyze":
                    result = analyze(payload, engine)
                else:
                    if not isinstance(payload, dict) or set(payload) != {"model", "report"}:
                        raise ValueError("Expected model and report")
                    result = verify(payload["model"], payload["report"], engine)
                return self.reply(200, result)
            except (ValueError, TypeError, KeyError, RecursionError) as exc:
                return self.reply(400, {"error": str(exc)})
            except Exception:
                return self.reply(500, {"error": "Local engine failed; no result accepted"})

        def log_message(self, *args):
            pass  # Do not log research inputs.

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mathos", required=True, type=Path, help="Trusted, pinned local MathOS checkout")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--demo", action="store_true", help="Print a replayed synthetic report without starting the server")
    args = parser.parse_args()
    if not args.demo and not 1024 <= args.port <= 65535:
        parser.error("Choose a port between 1024 and 65535")
    try:
        engine = load_mathos(args.mathos)
        if args.demo:
            print(json.dumps(run_demo(engine), indent=2, allow_nan=False))
            return
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        parser.error(str(exc))
    with HTTPServer(("127.0.0.1", args.port), handler(engine, args.port)) as server:
        print(f"Local TGA workbench: http://127.0.0.1:{args.port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
