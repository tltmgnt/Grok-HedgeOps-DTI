# Cross-repository commercial pilot evidence — 2026-11-30

## Scope and audit

Read MathOS main at 65f3925ea9c98acc8b54774c72d4300766ffdbf3 and
Grok-HedgeOps-DTI main at 42a82b9f7685b020017fffc94b2233268fbd493d.
MathOS already offers a proposed USD 750 scoped reproducibility pilot, a
synthetic sample, a commercial dependency model and a local faculty review
application. HedgeOps has deterministic advisory policy and a TGA workbench.
The gap selected for this cycle was a single manually replayable evidence
handoff demonstrating both codebases without starting paid infrastructure.
It precedes hosting, customer intake, independent assurance or payment setup.
No customer data, provider calls, trading orders or CI changes are introduced.

## Run (Python 3.10+)

From the HedgeOps repository, using a trusted MathOS checkout at the above
revision (or the exact pinned source bytes):

    python tools/commercial_pilot.py --mathos ../MathOS > pilot.json
    python tools/commercial_pilot.py --mathos ../MathOS --replay pilot.json
    MATHOS_CHECKOUT=../MathOS python -m unittest discover -s tests -p test_commercial_pilot.py -v

On PowerShell, set the MATHOS_CHECKOUT environment variable separately.
Only three exact source files are loaded; SHA-256 pins are checked before
execution, and the exact reviewed bytes are compiled. Source changes require
review, renewed pins and regression testing. This is not a sandbox for
untrusted customer code. Do not run it from an untrusted Python environment.
Report replay recalculates the complete canonical JSON, not just its digest.

## Observed local validation

The local runner lacked DNS access to GitHub, so a full clone was unavailable.
Three native files were reconstructed from authenticated connector reads;
each local Git blob hash matched the source repository exactly:
- MathOS commercialization/demo.py: 29975817dd572de2dba552cf7c8db0d09369bc49
- MathOS commercialization/readiness.py: 0f7c3c9271c923be14e5dbf074af4ed69685fc3d
- HedgeOps market_regime_policy.py: c1a9ea815b79dbc208dc1e07889d047c968d92b4

Executed five unittest methods, all passed (0.040 seconds in this runner);
CLI generation and replay also passed. Six MathOS positive cases matched,
six deliberate negative controls were detected, five HedgeOps missing-evidence
cases returned UNKNOWN with execution disabled. Rehashed falsified reports,
type changes, duplicate JSON keys, oversized inputs and altered source bytes
were rejected. Native business analysis returned 13 open gates, 3 alternative
completion sets and 13 minimal blocking sets. Open obligations: paid pilot 8,
institutional 9, subscription 10. These are modeled prerequisites, not
difficulty rankings or proof of market demand.

Canonical synthetic report SHA-256:
604a59f911e4d1eff36181bfc6c661cbcc335a96684cf163dd39bfbf4b53c224

The financial inputs are hypothetical with zero projects and zero modeled
fixed cost for this demonstration only; they do not measure actual overhead
or establish profitability. No real commercial gate is promoted, no customer
acceptance or mathematical certification is asserted. Full repository test
suites, browser integration and independent review remain unexecuted.

## Next decisions

1. Ask a prospective research/software buyer to evaluate the sample report
   against one concrete reproducibility problem (no outreach sent).
2. Agree on a bounded scope, evidence, privacy, acceptance and compute cap.
3. Verify full installation and relevant regressions on a trusted local
   checkout before any commercial delivery.
4. Keep paid infrastructure, payment collection and broker access off until
   explicitly approved. Existing MathOS workflow activity was observed;
   no MathOS ref was changed to avoid introducing new CI runs. The 26 paused
   HedgeOps workflows remain outside its active workflow directory.
