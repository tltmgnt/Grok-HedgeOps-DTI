# MRA-X | Three-tab Topological Gap Analysis × MathOS

An operator-run local research workbench for finite authored AND/OR proof dependencies.
It calls MathOS's actual exact antichain solver, separate finite truth-table checker
and report replay; no substitute solver, model provider, trading interface or schedule.

## Run the offline demo

Use Python 3.10+ and Git. From the root of your Grok-HedgeOps-DTI checkout, clone
MathOS as a sibling and pin it to the supported commit:

    git clone https://github.com/tltmgnt/MathOS.git ../MathOS
    git -C ../MathOS checkout --detach 65f3925ea9c98acc8b54774c72d4300766ffdbf3

If the sibling repository already exists, skip the clone. Check out the documented
revision in a separate worktree if necessary; do not overwrite local changes.
Only trusted local MathOS code is supported. The program verifies the Git revision
and rejects changed/untracked files under mathos/. No dependency download or
installation occurs at runtime. The referenced native modules use the standard library.

Run the synthetic demo and save its JSON output:

    python -I -S tools/tga_workbench.py --mathos ../MathOS --demo > tga-demo.json

The command exits after analyzing and replaying the graph. The JSON contains
`model`, `report`, and `verification`. In this example, review readiness requires
a versioned contract plus either a CLI check or a browser check. The minimal
completion sets are `[browser_check, contract]` and `[cli_check, contract]`.
The minimal blocking sets are `[contract]` and `[browser_check, cli_check]`.
Expect `report.packet.finite_oracle.assignments_checked` to be `8` and
`verification.replay.reproduced` to be `true`. Use this packet as a sample of
the report format. The graph represents an illustrative review, and its open
leaves are authored inputs.

## Open the browser workbench

    python tools/tga_workbench.py --mathos ../MathOS

Open http://127.0.0.1:8766. Stop the local server with Ctrl+C.

## Three tabs

1. **Map:** custom JSON claim graph or seven native MathOS proof-route presets,
   with labels, states and AND/OR dependency preview.
2. **Gap Analysis:** exact inclusion-minimal completion and blocking sets, common
   obligations and model-relative disposition. Invalid graphs and exhausted budgets
   produce errors, not successful partial certificates.
3. **Verification:** view the finite-oracle assignment count, replay the report from
   scratch, reject altered/stale reports, and manually download a JSON evidence packet.

Claim format: schema=1, goal=claim identifier, claims=object keyed by identifiers.
Each claim has state and routes, optional label and note. State is open,
established_external (assumed), or derived. Derived routes are OR alternatives
of nonempty AND lists; leaf routes are empty. For example T=(A AND B) OR C has
completion sets {A,B} and {C}, and blocking sets {A,C} and {B,C} when all three leaves
are open. No model status is inferred from unverified source assertions.

## Cost and evidence boundaries

The service binds only to 127.0.0.1 and accepts same-origin JSON POSTs. Inputs
remain in the browser/local process until the operator chooses to export them;
the server does not persist them. It makes no external calls, uses no paid
credentials, does not invoke broker APIs, has no background worker and does not
add or reactivate GitHub Actions. Do not expose the loopback server through a
public proxy. Local CPU/memory are still consumed during manual use.
Limits: 64 nodes, 256 dependency references, 10 open leaves, 512 KiB requests,
300,000 solver work units. The independent oracle is required to pass.
Native MathOS commit: https://github.com/tltmgnt/MathOS/commit/65f3925ea9c98acc8b54774c72d4300766ffdbf3

See the [portfolio capability map](portfolio/INTEGRATION.md#mathos-and-hedgeops-capability-map) for the code, supported inputs, and current integration gaps.

The result is a finite graph calculation, not kernel verification of mathematical
truth, a topological invariant calculation, independent scientific acceptance,
market prediction or permission to execute. The seven presets are MathOS's
modeled proof routes, not certified solutions. Human review remains necessary.

## Manual validation

    MATHOS_CHECKOUT=../MathOS python -m unittest discover -s tests -p 'test_tga_workbench.py' -v

On Windows PowerShell set $env:MATHOS_CHECKOUT="../MathOS" before running unittest.
Without the checkout, only local structure tests run; native integration tests skip.
No CI is necessary. Existing hosted private workbenches are not changed by this
local implementation.
