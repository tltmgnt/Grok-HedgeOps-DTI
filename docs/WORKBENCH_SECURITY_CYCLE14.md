# Cycle 14 — Local HTTP integration and application security (2026-11-30)

## Scope
Inspected MathOS main 6fd704460f6db1f028ce65cf4e56aea6961910b3 and
HedgeOps main 6d468f4fa567b0338843b8e92e886d0b38f721cb. Original workbench
Python and HTML source matched their Git blob IDs. Native source uses the
verified Cycle 13 baseline slice. Full clone DNS unavailable; tests inject
the explicitly trusted native modules into the actual HTTP handler, not
the production pinned-checkout loader. No public deployment or customer data.

## Defects and correction
Live baseline HTTP requests with a mismatched allowed local Host/Origin and
duplicate Content-Length both returned 200. The corrected handler requires
a single allowed Host and the single exact matching Origin for POST. It
rejects duplicate Content-Length/Content-Type, Transfer-Encoding, Expect,
nondecimal or excessive body lengths, incomplete UTF-8 JSON, duplicate
keys, nonfinite numbers and unpaired Unicode surrogates. Body reads have a
three-second total deadline; socket inactivity is bounded during header
reads. This is not a total header deadline or a production denial-of-service
defense: the server remains single-threaded and a local client can still
occupy it; computation is bounded by existing finite-model budgets, not a
wall-clock solver timeout. Do not expose the server beyond loopback.
The browser previously parsed and reserialized editor JSON, erasing duplicate
keys before server validation. The new client submits original JSON text
for analysis and the original two validated JSON text values in the replay
envelope. JavaScript syntax check passed; browser behavior not verified.

## Observed verification
Python 3.13.5: eight new live loopback HTTP tests passed (3.555 s observed),
including security headers, seven presets, valid native completion and
blocking sets, replay and stale/type-altered report rejection, malformed
framing/Unicode/JSON, cycles, missing dependencies, excessive open leaves,
truncated request and stalled body returning 408 then successful GET.
Cycle 13 runner pin updated for the corrected handler; both profiles passed
(87 baseline, 92 local patch candidate), five separate runner tests passed,
zero skips: 192 successful executions including eight HTTP tests, with
overlapping profiles. Unified report digest:
00539d5c902492ed34e302b1ea3db3baaf8aa10db9eb0e23e1514e46244b6d2e
Existing synthetic archive and commercial acceptance digests unchanged.

Chromium 144.0.7559.96 and existing Playwright were available, but navigation
to the loopback test server failed with ERR_BLOCKED_BY_ADMINISTRATOR.
No browser policy bypass attempted. Desktop/mobile rendering, keyboard
navigation, DOM escaping and end-to-end UI behavior remain unverified.
Node JavaScript syntax check passed, not a browser test.

## Manual reproduction
Trusted local MathOS source and HedgeOps checkout:
    MATHOS_CHECKOUT=../MathOS python -m unittest discover -s tests -p test_tga_http.py -v
    python tools/unified_verification.py --mathos ../MathOS --archive /tmp/preview-cycle9.zip
    python -m unittest discover -s tests -p test_unified_verification.py -v

For actual UI acceptance on an authorized local browser, use a clean pinned
MathOS checkout and run tools/tga_workbench.py following TGA_MATHOS_WORKBENCH.md.
Check all three tabs, keyboard navigation, seven preset loads, compute/replay,
duplicate-key rejection in both editors, stale results after edits, export,
HTML-like labels rendered as text and narrow viewport layout. No external
requests or customer inputs. Confirm the server is stopped after the check.
Full checkout loader, browser, Lean, independent security review and actual
commercial evidence remain open. MathOS upstream unchanged; candidate patch
not integrated. All 13 commercial gates open; HOLD. No paid APIs, scheduling,
deployment, payment or external outreach.
