# Portfolio integration — Grok-HedgeOps-DTI

Status: **bounded research software**. This status is not a scientific result, certification or deployment approval.

The canonical [ResearchOs TECT source](https://github.com/tltmgnt/ResearchOs/tree/cc4cc4e79bfdb5dfd769387c3d5aa19e8f646077) owns the shared controller release. [Interoperability](https://github.com/tltmgnt/ResearchOs/blob/cc4cc4e79bfdb5dfd769387c3d5aa19e8f646077/docs/INTEROPERABILITY.md) defines dependency direction, units, source-lineage limits, signatures and persistence. [Portfolio map](https://github.com/tltmgnt/ResearchOs/blob/main/docs/portfolio/INDEX.md), [curriculum](https://github.com/tltmgnt/ResearchOs/blob/main/docs/portfolio/CURRICULUM.md), and [new repository proposals](https://github.com/tltmgnt/ResearchOs/blob/main/docs/portfolio/NEW_REPOSITORIES.md) connect this repository to the framework.

Read this repository's README for actual entrypoints and domain assumptions. A copied concept paper does not implement its full architecture. Local/synthetic checks are distinct from independent reproduction and a measured four-condition study. Real provider access, externally established reviewer identity, key custody and domain deployment acceptance remain open.

The concept paper's finite-state strict-descent termination argument does not automatically extend to all compact continuous state spaces. Stability is relative to a declared perturbation class and does not prove truth. Different graph/homology/dynamical/epistemic topologies must retain their own definitions and units.

No new schedules, paid services, trading permission, clinical authorization or external communications are introduced here. See [machine-readable status](STATUS.json).

## MathOS and HedgeOps capability map

The [MathOS](https://github.com/tltmgnt/MathOS/tree/65f3925ea9c98acc8b54774c72d4300766ffdbf3) and [Grok-HedgeOps-DTI](../..) repositories are owned by `tltmgnt`. The [HedgeOps CODEOWNERS file](../../.github/CODEOWNERS) routes reviews to `@tltmgnt`.

| Capability and source | Supported inputs and dependencies | Remaining gap |
|---|---|---|
| MathOS [proof-route report and replay](https://github.com/tltmgnt/MathOS/blob/65f3925ea9c98acc8b54774c72d4300766ffdbf3/mathos/proof_analysis/tga_level6.py) | Finite AND/OR claim dependencies, exact antichain solver and bounded truth-table check. Python standard library. | Results are scoped to the authored graph. Mathematical proof assurance has a separate replay path. |
| MathOS [research agenda](https://github.com/tltmgnt/MathOS/blob/65f3925ea9c98acc8b54774c72d4300766ffdbf3/mathos/memory/open_agenda.py) and [local theorem replay](https://github.com/tltmgnt/MathOS/blob/65f3925ea9c98acc8b54774c72d4300766ffdbf3/docs/portfolio/LOCAL_REPLAY.md) | Finite Boolean/GF(2) objectives in SQLite, or a separate theorem record and replay request with the pinned Lean profile and Mathlib where required. | Evidence and identity from those paths still need an explicit mapping before use in a shared review contract. |
| HedgeOps [decision topology v1](../DECISION_TOPOLOGY_V1.md) and [temporal scenarios](../../hedgeops_team/decision_topology/temporal.py) | Synthetic or caller-supplied market bars and portfolio state, previously obtained structured Grok reports, or explicit what-if capacity inputs. A fresh Grok response requires a separately configured provider. | Typed review graphs and what-if outputs have their own schemas. Cross-repo evidence identity and replay between them are open. |
| HedgeOps [workbench adapter](../../tools/tga_workbench.py) | Schema-1 authored claim graphs with up to 64 nodes, 256 dependency references and 10 open leaves. Git and a pinned clean MathOS source tree provide the solver and replay. | The adapter directly imports MathOS internals across a checkout boundary. A public contract and compatibility checks across versions are open. |

Both repositories model dependency graphs and attach evidence to review results.
The workbench delegates finite gap calculation and replay to MathOS. HedgeOps
Decision Topology projects advisory data into a domain-specific review graph,
with different node and evidence semantics from the workbench input. A shared
contract needs to define that mapping before clients can exchange these graphs.

The offline demo provides a repeatable prerequisite for that contract. It gives
reviewers a concrete input and replayed output for specifying field stability,
evidence identifiers, and error states before changing either engine or packaging
the adapter for release.
