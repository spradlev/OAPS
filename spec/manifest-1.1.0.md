# OAPS Manifest 1.1.0 (draft)

This specification defines a portable manifest for a single archival media
asset. The machine-readable constraints are in
`schemas/oaps-manifest-1.1.0.schema.json`.

## Package name

The manifest filename is the underscore-joined `package_naming.filename_tokens`
followed by `.manifest.json`. Tokens should be stable, meaningful, and limited
to letters, digits, periods, and hyphens.

## Asset and processing record

An asset records its filename, media type, final SHA-256 digest, technical
profile, and ordered processing steps. Each step records input and output
SHA-256 digests. The output digest of each step must equal the next step's
input digest, and the final output must equal `asset.sha256`.

Machine-learning steps identify the model version when known. A non-ML step
uses `model_version: null`. Role identifiers on processing records must also
appear in `w3c_prov_mapping_hints.agent_role_ids`; `ROLE-*` identifiers support
pseudonymous attribution.

## Media requirements

- Audio records include duration and container, audio codec, sample rate, and
  channel count.
- Images include pixel dimensions, container, and color space.
- Video records include duration, pixel dimensions, and container, video
  codec, frame rate, and whether an audio track is present.

Sidecars are referenced by a relative path and media type. For example,
captions may use `text/vtt`.

## Rubric results

Checks identify rubric items such as `OAPS-1.1` through `OAPS-1.4`. A
`pass`, `fail`, or `indeterminate` result is recorded. An indeterminate result
must include a non-empty `failure_or_limitation_note`.

## C2PA

Record the post-edit C2PA status as `intact`, `broken_by_edit`, `not_present`,
or `unknown`. A status of `broken_by_edit` describes the state after
processing; it does not imply that provenance details should be discarded.
