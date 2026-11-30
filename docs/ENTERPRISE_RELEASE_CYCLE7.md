# Cycle 7 — Enterprise release readiness and customer data protection (2026-11-30)

## Scope and release decision

MathOS main 6fd704460f6db1f028ce65cf4e56aea6961910b3 and HedgeOps main
7d5460bbc103850cb26a7061740be9b04db99c4a were inspected at the start.
Existing synthetic demonstration artifacts were separately generated and
could be mixed or altered. This cycle packages one canonical set and
verifies the complete ZIP against regenerated, audited content.
Launch remains HOLD. No GitHub release, deployment or external distribution
was performed or authorized. This ZIP is a static synthetic demonstration,
not installable software or a customer-data processor.

## Reproduce

From a trusted HedgeOps checkout and exact MathOS native source pins:

    python tools/offline_release.py --mathos ../MathOS --output /tmp/remetheon-preview.zip
    python tools/offline_release.py --mathos ../MathOS --verify /tmp/remetheon-preview.zip
    MATHOS_CHECKOUT=../MathOS python -m unittest discover -s tests -p test_offline_release.py -v

The output path must not exist. The CLI creates a file with exclusive
creation and mode 0600 on POSIX; use a private, trusted output directory.
It generates six fixed entries rather than recursively collecting local
files. ZIP entries are uncompressed, sorted, with fixed timestamps and
mode 0600. Manifest lists lengths and SHA-256 hashes for the five other
entries. Verification bounds the input at 1 MiB and compares its complete
bytes with a freshly generated archive; it does not parse or extract
untrusted ZIPs. It is not a general ZIP verifier, digital signature,
malware scanner or sandbox. The digest does not authenticate authorship.
Use a trusted Python interpreter and both trusted source checkouts.

## Security architecture and privacy boundaries

| Boundary / threat | Existing or new protection | Before external production use |
|---|---|---|
| Preview contamination | New fixed synthetic allowlist; no customer-data input, source archive or directory walk | Approve actual distribution rights and independently review package |
| Archive tampering / traversal | Exact bounded byte comparison, no extraction, fixed entry names | Release signing and trusted verification distribution if required |
| Untrusted computation | Native pinned source bytes; static demo, no customer code accepted | Separate isolated execution, resource limits, no default network, input review |
| Faculty review identity | MathOS security document describes local login, role, invitation and CSRF controls | Verify actual behavior, SSO/MFA, secure sessions, identity and access reviews |
| Data handling | Keep actual records outside public Git; preview has no forms, credentials, tracking or customer records | Approved private storage, least privilege, encryption, retention/deletion, incident response |
| Network perimeter | Local-only scope; no deployed customer service | Independent threat review, TLS, authentication, tenant separation, monitoring |
| Reliability and recovery | MathOS documents local recovery candidate | Test backups, restore, revocation, continuity and owner responsibility |
| Supply chain | Existing source pins and HedgeOps lock hashes | Resolve and verify full release-specific SBOM, notices, vulnerability evidence and runtime compatibility |

The customer workflow must begin with synthetic or explicitly approved
sanitized fixtures. Before receiving actual data, agree purpose, rights,
classification, permitted processing, access, retention, deletion and incident
reporting in writing. Reject secrets and live trading credentials. Never
place customer files, logs or identifiers in public Git or preview archives.
Customer code execution is out of scope; do not claim encryption, tenant
isolation, incident-response compliance, security certification or privacy
law compliance from this document.

Dependency reproducibility: this scoped preview uses Python standard library
only and the existing pinned native MathOS demo/readiness and HedgeOps
policy. The full MathOS ranged dependencies and HedgeOps platform-specific
hash locks are not an installed environment, SBOM or security clearance.
Do not install packages or use an API to generate the preview. Cross-version
byte reproducibility is not established. Release-specific licenses/notices
and the 41 MathOS selected assets still need clearance; no research
documents or source code are bundled.

## Observed local verification

Python 3.13.5, reconstructed trusted source slice; full checkout unavailable.
The three native source blob hashes and five prior commercial wrapper blob
hashes match the inspected repository records. All 34 prior and six new
scoped unittest methods passed (40 total, 1.656 seconds observed). New tests
verify reproducible archive/manifest, altered-byte rejection, unexpected
customer file and traversal name rejection, rejection of rehashed changed
content, oversized input rejection, and exclusive output creation.
CLI build and exact verification passed.

Generated ZIP size: 28,342 bytes. SHA-256:
03e97b86e68c2303c80ab671d485872eedc534961b1f99552b6dce16345883b6

Full repository installation, Lean, actual browser testing, full dependency
resolution, license and vulnerability review, penetration testing, and
independent review remain outstanding. No actual customer data was used.
All 13 commercial gates remain open. MathOS upstream unchanged; no new
scheduling, paid APIs, payment collection, deployment or outreach.
