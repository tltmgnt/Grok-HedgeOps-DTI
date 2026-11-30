# Cycle 20 — Research release qualification

Release HOLD. Extend the single aggregate draft PR #115 rather than opening a
competing candidate. The previous Cycle 19 head was
44eb420de43acb06a9c0ed5b8fef87c6cd00ded8. Current main inspected at
170f02edcc27fec749205fbeecfe26f1ac566f2b adds the existing MathOS source-trust
hardening. Preserve it and all earlier main files.

## Reproduce

    python -m tools.tga_candidate_verify
    python -m tools.tga_qualification
    python -m unittest discover -s tests -p test_tga_qualification.py -v
    python -m tools.tga_qualification --mathos ../MathOS

The optional last command requires the actual trusted pinned checkout and
workbench loader. It checks adapter analysis, replay, temporal projection,
native/bitset completion and blocking set agreement, and planning agreement.
It was NOT RUN locally. The earlier native engine source-slice comparison is
a different scope and cannot substitute for this acceptance check.

## Observed qualification

Python 3.13 retained source slice: 68/68 tests passed in 8.496 seconds
(includes the five new qualification tests and the earlier 63).
Cycle 19 pinned verifier reran successfully with the native engine slice.
No full repository checkout: GitHub DNS resolution still fails.

* 729/729 labeled four-vertex dissimilarities with six edges weighted 0,1,2.
  3,991 ordered level pairs (including equal levels), each checked for H0 and
  H1 against a separate explicit cycle/boundary coset reference, no matrix
  reduction. The initial regression test expected an incorrect pair count,
  corrected to 3,991: 602 cases with three levels, 126 with two, one with one.
* Eight-of-sixteen monotone threshold: 65,536 assignments; exact equality
  with all 12,870 size-eight completion sets and 11,440 size-nine blocking
  sets. This exercises a dense output boundary, not a universal speed claim.
* Removing a known square's H1 barcode is rejected by the reference.
* Missing optional native checkout reports NOT_RUN; failure propagates.
* Local qualification JSON SHA-256:
  dff9a2eb0a7e8295f45fb0119f50fd5b39b865aa6ef129d7dff9161f2303a35b.
* Tested source/test Git blobs:
  8750c7e56efe4d69a437e9fd940713a6e21e9a76
  b15d84539690ef24ba7aaef72c4b49c6ceea59c7

## Release gates

Scoped source/test integrity, pinned source-slice comparison, bounded
homology reference and dense threshold fixture PASS. Actual pinned native
checkout adapter and full integrated repository suite remain unverified.
External homology package comparison (neither GUDHI nor Ripser installed),
independent maintainer reproduction, real evidence/ResearchOS integration,
market validation and commercial acceptance are not established. The
reference is separately formulated, not an independent third-party review.
No general proof, performance certification, deployment, trading, spending,
workflow changes or release authorization. All prior drafts retained.
