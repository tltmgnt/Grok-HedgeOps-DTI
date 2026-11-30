# Cycle 6 — Enterprise assets and dependency due diligence (2026-11-30)

## Scope and repository evidence

The [snapshot](enterprise-asset-inventory-cycle6.json) inventories selected
paths and exact Git blobs from two complete, non-truncated recursive trees.
Baseline MathOS main 6fd704460f6db1f028ce65cf4e56aea6961910b3 (2,116 tracked
blobs) and HedgeOps main b46cf4730396004789f0b174e68691f9c870a8aa (305).
Both root LICENSE blobs are 261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64
(Apache-2.0); no separately named NOTICE file was identified by the tree
scan. That is not a finding that NOTICE is unnecessary. No submodules or
symlinks were listed in either tree. MathOS has 40 DOCX and one CSV in
the selected asset-extension inventory; HedgeOps has none in that filter.
Their contents, copyrights, authorship, embedded media and redistribution
rights were not audited. Other file types can contain third-party assets.

## Enterprise capability inventory (not valuation or ownership verification)

| Asset | Repository evidence | Commercial boundary |
|---|---|---|
| Finite TGA and replay | MathOS mathos/proof_analysis/tga_level6.py, mathos/tga_theorem.py | Authored finite models, not proof of open mathematics |
| Research review and curriculum | MathOS apps/tect_x_faculty_review/app.py, mathos/research/local_workbench.py | Local prototype; content rights and reviewer consent pending |
| Commercial planning | MathOS commercialization/demo.py, readiness.py, release.py, funding_dashboard.py | Synthetic and planning evidence only |
| Evidence-gated decision policy | HedgeOps market_regime_policy.py | Advisory only; no trading authority |
| Manual TGA integration | HedgeOps tools/tga_workbench.py | Local trusted pinned source |
| Commercial pilot suite | HedgeOps tools/commercial_pilot.py, commercial_review.py, pilot_scope.py, customer_demo.py, launch_readiness.py | Fixed synthetic demo, launch HOLD |
| Public IP controls | HedgeOps docs/IP_BOUNDARY.md | No retroactive confidentiality or legal clearance |

## Dependency inventory and preliminary license research

MathOS declares seven distinct direct Python names across four ranged
requirements files: openai, torch, transformers, fastapi, uvicorn, pytest,
httpx. No hash lock is present in those four manifests.
HedgeOps runtime input declares openai, python-dotenv and httpx; dev input
includes runtime input plus pytest, bandit, pip-audit. Runtime lock has 23
version declaration lines (20 distinct names, platform conditionals), dev
lock 59 (53 distinct names). The locks contain 404 and 869 SHA-256 hash
lines respectively. These are declaration counts, not installed SBOMs.
The actual eight manifest blob IDs matched tree metadata.

Preliminary project-level licenses from maintainer project metadata checked
2026-11-30; exact release license files and transitive packages still require
review:
- Apache: [OpenAI SDK](https://pypi.org/project/openai/),
  [Transformers](https://pypi.org/project/transformers/),
  [Bandit](https://pypi.org/project/bandit/),
  [pip-audit](https://pypi.org/project/pip-audit/).
- BSD or BSD-style: [PyTorch](https://pypi.org/project/torch/),
  [Uvicorn](https://pypi.org/project/uvicorn/),
  [HTTPX](https://pypi.org/project/httpx/),
  [python-dotenv](https://pypi.org/project/python-dotenv/).
- MIT: [FastAPI](https://pypi.org/project/fastapi/),
  [pytest](https://pypi.org/project/pytest/).

Root [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0.html) permits
commercial use subject to its conditions, including license, modification
and relevant notice/attribution requirements when distributing. It does
not confer exclusive ownership or trademark rights. Separate model weights,
datasets, external APIs, action dependencies, generated artifacts, bundled
binaries and contractor/contributor rights require their own review.
Do not infer vulnerability clearance, patentability or legal compliance.

## Actionable gaps, ordered by priority

1. Inventory exact release environment and collect installed package and
   license metadata, transitive graph, vulnerability results and notices.
   Resolve MathOS version ranges against an approved target; do not update
   dependency versions simply to create a lock. Review third-party Actions
   and runtime downloads separately. Existing HedgeOps hash lock is not
   proof of license compliance or security.
2. Review each document/data asset for creator, source, rights, attribution,
   permission, embedded assets and intended distribution. Keep private
   ownership evidence outside public Git.
3. Establish contributor ownership and trademark clearance; assess any
   new private IP separately. Published code cannot be made secret retroactively.
4. Verify the full trusted installation, isolation, privacy and independent
   review before commercial delivery. No paid services or deployment.

## Offline inventory utility

From HedgeOps (trusted full local checkouts, Git and Python standard library):

    python tools/ip_inventory.py ../MathOS > /tmp/mathos-inventory.json
    python tools/ip_inventory.py . > /tmp/hedgeops-inventory.json
    python -m unittest discover -s tests -p test_ip_inventory.py -v

Reads committed Git tree/blob metadata, not working-tree files. Identifies
selected assets, workflow definitions and manifests; extracts simple
Python requirement names/constraints, pin and marker indicators and declared
hash counts. Includes, direct references and unsupported lines require
review; raw unsupported text is withheld. It is not a full PEP 508 parser,
resolver, SBOM, scanner of package contents, history or workflow dependencies.
No network/provider calls are intended. Full clones were unavailable locally
(DNS); actual tree inventory was via the GitHub connector, not this CLI.
The CLI was tested on an isolated committed fixture repository including a
symlink, dirty/untracked files, hash continuations, markers and unsupported
references. Five new tests and all 29 prior scoped tests passed locally
(Python 3.13.5). Prior native source slice remains pinned. Full repository,
browser, Lean and independent review are outstanding.

## Differentiation and customer discovery preparation

Start with the existing scoped reproducibility and gap review rather than
launching multiple products. Contrast a customer's current artifact review
with a bounded inventory, replay, negative controls, discrepancy register and
unresolved obligations. Do not claim superiority, exclusivity or demand.
Proposed $750 price remains a hypothesis. Prepare three to five interviews:
What computation failed to reproduce? What was the operational impact?
What is the current workflow? What evidence would justify acceptance?
Who owns inputs and who approves spend? Would the buyer request a fixed-scope
proposal at an explicit price? Capture responses privately, including negative
signals, not as Git records. No outreach sent; no customer or revenue verified.
All 13 actual commercial gates remain open and launch remains HOLD.

No MathOS changes or new workflows; HedgeOps's 26 paused workflows preserved.
MathOS had 219 pre-existing workflow definitions. No payment, outreach,
deployment or paid APIs initiated.
