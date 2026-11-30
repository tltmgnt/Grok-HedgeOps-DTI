# Cycle 18 — Adversarial replay and provenance hardening

Status: draft, release HOLD. No formal theorem or independent assurance claim.

## Defect and correction

The Cycle 9–16 direct replay functions compared reports with Python equality.
Python treats False == 0 == 0.0 and True == 1 == 1.0, so type-altered authority
flags and counters could pass replay with the original checksum unchanged.
No evidence that execution was authorized or a theorem proved was found.
Use a shared recursive exact-JSON-type comparison across all seven direct
module replay entry points and the unified CLI replay. Dictionary keys must
be strings; list/tuple aliases and nonfinite floats fail. Float encoding
distinguishes signed zero. The CLI's existing input limits and duplicate-key
checks remain. This is schema integrity, not origin authentication.

The TECT adapter now requires positive integer claim/evidence/review versions
(excluding Boolean and float aliases), validates claim identity and dependency
list types, rejects duplicate dependencies and memoizes scoped dependency
checks per review. Existing native TECT checks and conservative authority
boundaries remain unchanged. Artifact reads still require a trusted local
root; file-size, TOCTOU and full adversarial resource testing remain open.

## Reproduction and results

    python -m unittest discover -s tests -p 'test_tga*.py' -v
    python evidence_tect/check.py --self-test
    python -m tools.tga_review build tga-synthetic.zip
    python -m tools.tga_review verify tga-synthetic.zip

Observed in Python 3.13.5, isolated retained source/test slice matching Git
blobs: the seven new regression methods exposed 17 failing assertions and
one missing-helper error on the previous implementation. After correction,
59/59 consolidated TGA test methods passed in 0.282 seconds. The native
local TECT self-test passed. The native adapter replay test mocks the
workbench; it is not pinned MathOS integration. Regression cases cover
authority type aliases, nested counters, exact JSON types and evidence
version aliases. The prior 9203-byte synthetic ZIP reverified byte-for-byte,
SHA-256 cec110b038bbc65906628cd1115dc8287fc6514e050fd78b70e87bdfdc2ccfcc.
No report format changes for valid tested fixtures.

## Integration and assurance limits

Main inspected at 6d468f4fa567b0338843b8e92e886d0b38f721cb, five commits
ahead of the original stack base 9c784cdd011f1daaf5d1c52c1518098310359f76.
Its changed paths do not overlap these new TGA paths. This is a path
comparison, not an actual merge or rebase test. The stack stays on Cycle 17.
The local runner still cannot resolve github.com; full checkout, latest-main
integration, real pinned MathOS replay, external homology comparison,
property/fuzz testing beyond existing seeded cases, formal verification
and independent scientific validation remain outstanding. Existing
workflows, broker, spending, trading permissions and all commercial gates
are unchanged. No release published.
