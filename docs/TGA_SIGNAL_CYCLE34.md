# Cycle 34 — Feature collisions and conditional information

Release HOLD. This is a finite diagnostic of representation redundancy,
not proof of predictive value or universal topological irreducibility.

## Contract and comparators

The library tools.tga_signal.analyze(rows) accepts 2–128 rows, each
with id, matrix, metadata_ppm and binary integer outcome, using the
existing Cycle 32 bounded matrix and metadata validation. IDs are unique.
The weighted signature is exactly the Cycle 33 conventional weighted
feature vector. The richer signature appends, at every observed edge
weight (including zero), the weight itself, sorted vertex degrees,
sorted triangle incidences per vertex, and four-clique count.
H1 means the three existing normalized Cycle 32/33 persistence features,
not the complete barcode. Equal signatures can still hide other
mathematical information. No feature subset is selected using outcomes.

Report groups of exact baseline matches with distinct H1 feature vectors.
For supplied labels, compute the descriptive plug-in conditional
information H(Y|X) - H(Y|X,H1) in bits, using empirical frequency
partitions, and report singleton counts before and after augmentation.
This is in-sample, sparse-stratum-sensitive and can overstate or obscure
useful signal; a partition of singletons has zero conditional entropy
regardless of generalization. No statistical independence, hypothesis
test, information estimator consistency, confidence interval or
out-of-sample predictive benefit is established. No real data needed.

## Matched witness and negative control

Both graphs have six vertices, nine weight-100 edges, six weight-900
nonedges, degree sequence 2,2,3,3,4,4, and identical Cycle 33 weighted
features. G0 has no positive H1 interval; G1 has [100,900).
G0 triangle incidences are 1,1,2,2,3,3; G1 has 0,0,3,3,3,3 and a
four-clique. Thus the richer descriptor separates the pair.
The two authored opposite labels give one plug-in bit conditional on
the weighted signature and zero conditional on the richer signature.
The latter has two singleton strata. This is not evidence for population
conditional independence. Duplicating each graph with the opposite label
is a constructed no-signal control: conditional information is zero
for both baselines.

## Optional unlabeled atlas audit

    python -m tools.tga_signal
    python -m tools.tga_signal --atlas

The first command reproduces the two-graph witness, the second requires
the optional NetworkX library (observed version 3.6.1). The atlas audit
has constant metadata, binary dissimilarities (100 for edges, 900
otherwise), and all 1251 atlas representatives with 2–7 vertices.
It has no labels. It counts baseline signature groups containing more
than one normalized H1 signature, not pair counts or outcome metrics.

| Descriptor | Distinct signatures | Heterogeneous H1 groups |
| --- | ---: | ---: |
| Cycle 33 weighted | 734 | 53 |
| Richer | 1064 | 0 |

This refutes the assertion that the Cycle 33 feature representation
always determines the tested H1 features. The richer descriptor had
no such collision on this particular finite family. It does not
prove sufficiency for larger graphs, multilevel weights or other H1
descriptors. Atlas representatives are enumerated, not independent
population samples. Runtime comparison, statistical power, actual
prospective validation and independent acceptance remain open.

## Reproduction and limits

    python -m unittest discover -s tests -p test_tga_signal.py -v

Observed 18/18 retained benchmark-slice methods passed in 6.722 seconds
(Python 3.13.5), including six new methods: exact matched pair,
conditional information, opposite-label negative control, 60 seeded
vertex permutations, strict replay and invalid input. The optional
atlas command ran separately. Existing six core/persistence and
benchmark source/test files match published Git hashes. New source/test
Git blobs:
3ac23b204c111377aea1b51176d24b26bc73d648
842c9d6f1af1a0a3f836d64dbd302a1891d91b9b

Witness report SHA256 c502c255647771728e66f13b71cd97914aa6ab1f5527e8ac1a4de6049e4a0ac2.
Atlas report SHA256 08844f8e61390e5eb9cfc8df6da167487766f092b6c48063a0e80da5b4181d7e.

The previous 129 pinned tests and three optional external tests were
not rerun. Earlier reports and interfaces are unchanged. New module
is standalone. No evidence promotion, workflow, main, spending,
trading, deployment or release authorization changes.
