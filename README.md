# Open Archival Provenance Standard (OAPS)

**Signed is not accountable.** OAPS is an open, platform-agnostic archival
provenance framework designed to complement cryptographic origin signing with
durable file naming, human-verified audit logs, visible and non-visual
Provenance Seals, and testable accessibility outcomes.

Cryptographic credentials show which key signed a byte stream. OAPS records
what happened to an asset, who verified it, why an alteration was made, how
it is disclosed to audiences, and whether it remains accessible after
re-encoding or redistribution.

The public technical repository contains specifications, schemas, validators,
examples, and governance resources. It must not contain unpublished
*First Monday* manuscript prose.

## Validate the examples

Install the verifier's Python dependency, then run from the repository root:

```text
python3 -m pip install -r requirements.txt
python3 validators/oaps_verify.py --schema schemas/oaps-manifest-1.1.0.schema.json --no-disk examples/*.manifest.json
```

The sample digests are illustrative and the media payloads are intentionally
not included. Omit `--no-disk` for packages whose referenced media and
sidecars are present beside their manifest. The verifier uses portable local
Python and JSON Schema Draft 2020-12; CI invokes the same script and does not
contain separate validation logic.

## Project resources

- `spec/` contains the modular 1.1.0-draft specification.
- `schemas/` contains strict JSON Schema Draft 2020-12 definitions.
- `validators/` contains a Python command-line verifier and regression tests.
- `examples/` contains audio, image, and video manifests.
- `seals/` contains monochrome provenance-seal templates and text snippets.
- `paper-companion/first-monday-2027/` contains a plain-text audit checklist
  and an AI-use log template; it does not contain unpublished manuscript
  prose.
- `white-paper/` contains the frozen May 2026 baseline and its checksum list.

Documentation, specifications, examples, and seals are offered under
CC BY 4.0. Files in `schemas/` and `validators/` are offered under Apache-2.0
as described in `LICENSE-CODE`. The existing top-level `LICENSE` is retained
unchanged for its previously licensed material.

See `CONTRIBUTING.md` for contribution options, including an email and
plain-text route, and `GOVERNANCE.md` for project decision-making.

The May 2026 baseline remains frozen. Do not edit files in `white-paper/`;
record technical clarifications and extensions in `RECONCILIATION.md`.