# Cycle 15 — Enterprise trust and source integrity (2026-11-30)

## Scope and demonstrated defect
MathOS main 6fd704460f6db1f028ce65cf4e56aea6961910b3 and HedgeOps main
a75777db0a4822831027d2f3b889370e4ce632cd inspected. Original workbench
and runner matched prior Git blobs. Seven native source files match the
documented MathOS revision 65f3925ea9c98acc8b54774c72d4300766ffdbf3.
Full clone still unavailable (DNS).

The previous workbench used ordinary imports after checking HEAD and
Git status, then checked module locations after import. A harmless ignored
shadow package in an isolated local Git fixture was executed despite empty
Git status. The fixture uses an explicitly substituted expected revision,
not a claim that a full upstream checkout was tested.

The corrected loader retains the HEAD and clean-tree checks, reads seven
allowlisted source files with a 256 KiB per-file cap, rejects resolved
symlink paths, checks exact SHA-256 before compiling any native file,
then executes those verified bytes in a private module namespace with
empty package search paths. It does not insert the checkout in sys.path
or reuse ordinary mathos modules. Private modules remain loaded for
the process lifetime; this is a startup loader, not a hot-reload API.
The loader is not a sandbox or defense against a compromised interpreter,
operating system, trusted HedgeOps code, standard library, Git or
concurrent manipulation of a trusted checkout. Hashes identify content,
not author identity or signatures. Never accept an untrusted checkout
or execute customer-supplied code. No upstream source modified.

## Observed tests
Python 3.13.5, exact verified source slice and isolated Git fixtures.
Six new source-trust methods passed: real Git fixture HEAD and native
replay, ignored shadow package, hidden source modification (assume-unchanged),
symlink source, private namespace preservation, dirty checkout rejection.
All seven native presets replayed. Updated unified runner pin; baseline
87/87, local candidate 92/92, five runner tests and eight previous loopback
HTTP tests passed. Total 198 successful overlapping test executions.
Unified report digest:
da517046495fa3243c318e8569d6e0f7ddb34a25ae780d7fbea6360224b1a46a
Synthetic ZIP and commercial acceptance digests unchanged.

## Independent technical handoff
Using trusted checkouts and exact pinned source (review the code and pin
provenance first), run:
    MATHOS_CHECKOUT=../MathOS python -m unittest discover -s tests -p test_tga_source_trust.py -v
    MATHOS_CHECKOUT=../MathOS python -m unittest discover -s tests -p test_tga_http.py -v
    python -m unittest discover -s tests -p test_unified_verification.py -v
    python tools/unified_verification.py --mathos ../MathOS --archive /tmp/preview-cycle9.zip
For the original upstream checkout-loader test, use the documented exact
revision and clean tree from TGA_MATHOS_WORKBENCH.md. The candidate patch
remains separate and not applied upstream. Independent reviewer should
compare trusted revision and source pins, rerun tests on an approved
host, record Python/Git/OS, actual outcomes, discrepancies and limitations.
Do not claim signature verification, installed SBOM, vulnerability
clearance, dependency isolation beyond this source namespace, browser
acceptance, Lean certification, or full installation from these results.
Production authorization and external technical review remain pending.
All 13 commercial gates open; HOLD. No paid APIs, scheduling, deployment,
payment collection or outreach initiated.
