# OAPS May 2026 White Paper Reconciliation Log

This log distinguishes the frozen May 2026 founding baseline from later
technical extensions. It does not reproduce or summarize unpublished
*First Monday* manuscript prose.

## Status key

- **Verbatim carryover:** the core idea or syntax is present in the baseline.
- **Clarified / tightened:** an existing idea is made more precise or testable.
- **Technical extension:** a new repository-level machine-readable or
  operational requirement.

## Source baseline

- Archived file: `white-paper/OAPS_Manifesto_May2026.md`
- Checksum list: `white-paper/checksums.sha256`
- Baseline status: frozen; verify with `sha256sum -c
  white-paper/checksums.sha256` and do not edit the file in place.

## Reconciliation areas

- **Platform-agnostic custody and deterministic naming:** founding concepts;
  refined as testable package and manifest conventions.
- **Native, Enhanced, and Reconstructed tiers and the Provenance Seal:**
  founding concepts; technical extensions add compact filename tokens and
  accessible text equivalents.
- **Human review and derivation records:** expanded into SHA-256-linked
  processing steps, role attribution, and schema constraints.
- **C2PA and validator uncertainty:** technical extension that records
  post-edit status and uncertainty rather than treating a signature as the
  sole source of truth.
- **Outcome-based rubrics and accessibility:** technical extension expressed
  as OAPS-1.1 through OAPS-1.4 checks with evidence and limitation notes.

The manifests in `examples/` are illustrative fixtures. Their SHA-256 values
are syntactically valid examples, not hashes of supplied media files. Use
`--no-disk` when checking those fixtures.
