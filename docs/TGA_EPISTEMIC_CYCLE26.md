# Cycle 26 — Unified epistemic review and expanded pinned verification

Release HOLD. The new offline CLI delegates existing modes (metadata, TECT,
structural recovery, persistence) unchanged, wrapping their original report.
It also supports information, robust, calibration, dependence, and combined
epistemic modes. The original Cycle 17 CLI and Cycle 19 verifier are not
modified. No browser or native MathOS integration is claimed.

## Usage

From the repository root:
    python -m tools.tga_epistemic run request.json
    python -m tools.tga_epistemic replay request.json --report report.json
    python -m tools.tga_epistemic_verify

Use mode and model for information/calibration; mode and scenarios for
robust; mode, model and groups for dependence; mode, model, groups and
scenarios for epistemic. Existing review modes retain their old contracts.
The combined mode requires exact matching identifiers for forecast models
and research scenarios. Identity equality is a caller declaration, not
semantic authentication or proof of transferability. Calibrated weights
are used only to describe the same shared robust policy's net utility
under ordinary and capped learning. They neither optimize a new policy
nor remove low-weight scenarios or override robust optional stopping.
No independence or probability calibration is inferred. Historical forecast
performance need not generalize to research-action outcome probabilities.

Input/report byte limits and duplicate-key rejection reuse the original
CLI. Strict replay recomputes the full nested packet and rejects numeric
substitutions for Boolean authority flags. Legacy reports remain unchanged
within the new envelope. All authority flags remain false and human
review remains required. No spending, evidence promotion, or trading.

## Verification

The 38-file pinned verifier stages an exact retained source slice into an
isolated temporary directory, runs exactly 103 test methods with no skips,
executes the existing TECT self-test and checks the original synthetic ZIP
digest. This includes the old candidate verifier regression tests, not
a new native engine comparison. The expanded verifier is not self-pinned;
review its code and trust the invoking environment. Git pins detect drift,
not source authorship or safe execution of untrusted code.

Observed local results: 6/6 new integration tests, 103/103 scoped tests
in 10.628 seconds, TECT self-test PASS, original archive digest unchanged:
cec110b038bbc65906628cd1115dc8287fc6514e050fd78b70e87bdfdc2ccfcc
Expanded verification report SHA-256 on this local runtime:
f46be192fd81ced06de65f235157ddcd7752630bfc089f9c1f43166c89e9dff5
Tested source/test/verifier Git blobs:
6506937e9d2e4113a6e45d1805fe99057d93654a
7bc781aa64c60f87b248f418726d854924672626
a5223343eddd1aa93298802c58b44a33cd674f3f

Full checkout is unavailable in the local environment. The 103 methods
are not the full repository test suite. External reproduction, actual
native checkout integration, prospective authenticated model/label binding,
real-world calibration, security review and independent acceptance remain
open. No workflows, commercial gates, or deployment authority changed.
