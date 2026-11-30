"""Investigate the bundled synthetic fixtures and prepare a human review packet."""
import argparse
import json
import os
from http.client import HTTPSConnection, HTTPException

from grid_lab import EXAMPLE, connection_threshold as solve, investigate_omissions, market_demo

FIXTURES = ("terrain", "market")


def fixture(name):
    if name == "terrain":
        return EXAMPLE, (1, 0), (1, 4), "metres"
    if name == "market":
        demo = market_demo()
        start, end = map(tuple, demo["endpoints_row_col"])
        return demo["cost_bps"], start, end, "basis points"
    raise ValueError("unknown fixture")


TOOLS = {
    "adjacency": "Repeat the baseline and strongest omissions with corner connections allowed.",
    "combined": "Mask all tied leaders together, or the leader and runner-up if unique.",
}


def flood_level(grid, start, end, diagonal=False):
    """Independently flood each observed elevation or cost until endpoints connect."""
    for level in sorted({x for row in grid for x in row if x is not None}):
        wet = {(r, c) for r, row in enumerate(grid) for c, x in enumerate(row)
               if x is not None and x <= level}
        if start not in wet:
            continue
        stack = [start]
        wet.remove(start)
        while stack:
            r, c = stack.pop()
            if (r, c) == end:
                return level
            neighbors = [(r-1, c), (r+1, c), (r, c-1), (r, c+1)]
            if diagonal:
                neighbors.extend((r+dr, c+dc) for dr in (-1, 1) for dc in (-1, 1))
            for point in neighbors:
                if point in wet:
                    wet.remove(point)
                    stack.append(point)
    return None


def masked(grid, cells):
    trial = [list(row) for row in grid]
    for r, c in cells:
        trial[r][c] = None
    return trial


def verify(grid, start, end, study):
    base = flood_level(grid, start, end)
    if base != study["baseline"]:
        raise ValueError("baseline disagrees with independent flood")
    expected = []
    if base is not None:
        for r, row in enumerate(grid):
            for c, value in enumerate(row):
                if value is None or (r, c) in (start, end):
                    continue
                level = flood_level(masked(grid, [(r, c)]), start, end)
                expected.append(dict(cell=[r, c], value=value, threshold_after=level,
                                     increase=None if level is None else level-base))
    expected.sort(key=lambda item: (item["threshold_after"] is None,
                                    item["increase"] or 0), reverse=True)
    leaders = [item["cell"] for item in expected
               if item["threshold_after"] == expected[0]["threshold_after"]
               and item["threshold_after"] != base]
    if expected != study["ranking"] or leaders != study["review_cells"]:
        raise ValueError("omission ranking disagrees with independent flood")


def planner_request(context, model):
    if not isinstance(model, str) or not model.strip():
        raise ValueError("an explicit OpenAI model ID is required")
    return {"model": model, "store": False,
            "instructions": "Choose the most informative next experiment on this synthetic fixture. Return only its tool name.",
            "input": json.dumps({"tools": TOOLS, "verified_study": context}),
            "text": {"format": {"type": "json_schema", "name": "experiment", "strict": True,
                                "schema": {"type": "object", "additionalProperties": False,
                                           "properties": {"tool": {"type": "string", "enum": list(TOOLS)}},
                                           "required": ["tool"]}}}}



def model_choice(context, model):
    body = planner_request(context, model)
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise ValueError("set OPENAI_API_KEY for model-assisted planning")
    connection = HTTPSConnection("api.openai.com", timeout=60)
    try:
        connection.request("POST", "/v1/responses", body=json.dumps(body).encode(),
                           headers={"Authorization": "Bearer " + key,
                                    "Content-Type": "application/json"})
        response = connection.getresponse()
        if not 200 <= response.status < 300:
            raise ValueError(f"planner endpoint returned HTTP {response.status}")
        data = json.load(response)
    finally:
        connection.close()
    texts = [part["text"] for item in data.get("output", [])
             for part in item.get("content", []) if part.get("type") == "output_text"]
    if data.get("status") != "completed" or len(texts) != 1:
        raise ValueError("model did not return a completed experiment selection")
    return json.loads(texts[0])["tool"]



def sdk_model_choice(context, model):
    """Optional single-call OpenAI SDK adapter for the verified synthetic lab only."""
    if not isinstance(context, dict) or context.get("fixture") not in FIXTURES:
        raise ValueError("SDK planner requires a bundled synthetic fixture")
    # Recompute the permitted packet locally; do not transmit caller-supplied fields.
    expected = investigate(context["fixture"])
    for field in ("fixture", "units", "scope", "study", "independent_check"):
        if context.get(field) != expected[field]:
            raise ValueError("SDK planner requires independently verified fixture evidence")
    if context.get("review_status") != "pending":
        raise ValueError("SDK planner requires a pending human review")
    safe_context = {field: expected[field] for field in (
        "fixture", "units", "scope", "study", "independent_check", "review_status")}
    body = planner_request(safe_context, model)
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not key:
        raise ValueError("set OPENAI_API_KEY for model-assisted planning")
    # Lazy imports preserve the standalone offline lab without SDK dependencies.
    from openai import OpenAI
    import httpx
    # Disable environmental proxies and redirects; never use an xAI endpoint.
    with httpx.Client(follow_redirects=False, trust_env=False, timeout=60.0) as transport:
        with OpenAI(api_key=key, base_url="https://api.openai.com/v1",
                    timeout=60.0, max_retries=0, http_client=transport) as client:
            response = client.responses.create(**body, background=False,
                                               max_output_tokens=512, tools=[])
    if response.status != "completed":
        raise ValueError("SDK planner response did not complete")
    texts = []
    for item in response.output:
        if item.type == "reasoning":
            continue
        if item.type != "message" or item.role != "assistant" or item.status != "completed":
            raise ValueError("SDK planner returned an unexpected output item")
        for part in item.content:
            if part.type != "output_text":
                raise ValueError("SDK planner refused or returned unexpected content")
            texts.append(part.text)
    if len(texts) != 1:
        raise ValueError("SDK planner must return exactly one text output")
    result = json.loads(texts[0])
    if (not isinstance(result, dict) or set(result) != {"tool"}
            or not isinstance(result["tool"], str) or result["tool"] not in TOOLS):
        raise ValueError("SDK planner returned an invalid experiment")
    return result["tool"]


def investigate(name, planner=None):
    grid, start, end, unit = fixture(name)
    study = investigate_omissions(grid, start, end)
    verify(grid, start, end, study)
    cells = study["review_cells"]
    packet = {"fixture": name, "units": unit, "scope": "synthetic", "study": study,
              "independent_check": "passed", "review_status": "pending",
              "planner": "model" if planner else "offline rule"}
    if not cells:
        packet["next_question"] = study["review_question"]
        return packet
    tool = planner(packet) if planner else ("adjacency" if len(cells) > 1 else "combined")
    if tool not in TOOLS:
        raise ValueError("unknown experiment")
    if tool == "combined":
        selected = cells if len(cells) > 1 else [item["cell"] for item in study["ranking"][:2]]
        trials = [selected]
    else:
        trials = [[]] + [[cell] for cell in cells]
    observations = []
    for removed in trials:
        trial = masked(grid, removed)
        level = solve(trial, start, end, diagonals=(tool == "adjacency"))
        if level != flood_level(trial, start, end, diagonal=(tool == "adjacency")):
            raise ValueError("follow-up result disagrees with independent flood")
        observations.append({"removed": removed, "threshold": level})
    packet["follow_up"] = {"tool": tool, "description": TOOLS[tool], "observations": observations}
    packet["next_question"] = (f"Which independent observation supports {cells} in the {name} grid? "
                               + ("Can these cells share a corner connection in the real system?"
                                  if tool == "adjacency" else
                                  "Could the selected observations be missing together?"))
    return packet


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("fixture", choices=FIXTURES)
    cli.add_argument("--model", help="Opt in to one OpenAI planning call with this model ID")
    cli.add_argument("--backend", choices=("https", "sdk"), default="https",
                     help="Explicitly opt into the SDK transport; default keeps the existing HTTPS path")
    args = cli.parse_args()
    if args.backend == "sdk" and not args.model:
        cli.error("--backend sdk requires --model")
    planner = sdk_model_choice if args.backend == "sdk" else model_choice
    try:
        report = investigate(args.fixture, (lambda p: planner(p, args.model)) if args.model else None)
    except (OSError, HTTPException, ValueError, KeyError, TypeError) as exc:
        cli.exit(1, f"Investigation stopped: {type(exc).__name__}: {exc}\n")
    print(json.dumps(report, indent=2))
