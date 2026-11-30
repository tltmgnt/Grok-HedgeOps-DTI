# Cycle 27 — Local visual research inspector

Release HOLD. A static HTML report inspector is added alongside the existing
offline nine-mode CLI. The existing browser workbench and pinned profiles
are unchanged. There is no new server, deployment or external dependency.

## Use

    python -m tools.tga_epistemic run request.json > report.json
    python -m tools.tga_inspect request.json --report report.json --output review.html

For TECT mode supply the same trusted local artifact --root to both commands.
The inspector recomputes the complete unified result, checks exact JSON
types and contents, and renders only the fresh matching result. It will
not create output on a failed replay, overwrite an existing file or
automatically open a browser. Open the generated HTML locally. Reopening
HTML does not verify it; regenerate against the original request and report
to recheck. A hash is not source authentication.

The report includes the goal and projected claim/dependency table preserving
AND/OR semantics, exact completion/blocking sets, resource frontier,
structural recovery order, persistence interval table, advisory policy
branches and competing-model values, calibration scores and reliability
bins, model-weight meters, dependence sensitivity and conditional bootstrap
results as appropriate for the selected mode. Preview tables show at most
32 rows and disclose omissions; the complete JSON is expandable below.
This is a static inspector, not an editable graph canvas or a live
analysis dashboard. It displays existing model assumptions and results,
not independent scientific verification.

Input/report size limits are inherited (512 KiB / 4 MiB); generated HTML is
bounded to 32 MiB. Text is HTML-escaped, there are no scripts, external
assets, links or forms, and a restrictive content security policy is set.
Exclusive publication reuses the existing hard-link method; trusted local
output directory required. No confidentiality guarantee after export:
operator reports may contain sensitive data. Keep them local and never
publish private evidence. A synthetic example is suitable for preview.

## Observed local validation

Python 3.13.5 retained source slice: 6/6 new tests passed (2.894 s);
109/109 consolidated test methods passed (13.434 s). Native TECT self-test
passed. Tests cover all nine modes, deterministic HTML, malicious markup
in claim labels, changed TECT artifact, tampered metrics, Boolean/numeric
aliases, preview limits and exclusive/fail-closed CLI export.
Chromium/Playwright rendered the combined synthetic example at 1280x900
and 390x844; the expandable JSON section worked, six model-weight meters
were present, no document horizontal overflow, zero network requests
and zero page errors. Direct file-URL navigation was blocked by the
environment's browser policy; these browser checks used in-memory HTML
content, not a file-URL acceptance test.

Tested source/test Git blobs:
276d7d2e5f0b440cee27c101368ce395ef144886
37ed51f9fefbedf10b68285d16d51500df1a933e
Synthetic combined HTML: 25,342 bytes; SHA-256
ff9c686316f7eff5eee103b0fd83692aa16aaedf50891636c7aae40d9a53308b.

The Cycle 26 pinned profile still covers its original 103 scoped tests;
run the six new tests separately. Full repository clone remains blocked
by DNS, and full native checkout, independent review and empirical
validation remain open. No new approval, workflow, spending, trading,
promotion or deployment authorization. No release published.
