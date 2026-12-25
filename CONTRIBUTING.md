# Contributing

Contributions to specifications, schemas, validators, examples, and
accessibility resources are welcome. Do not submit unpublished *First Monday*
manuscript prose to this public repository.

## Email and plain-text contributions

You do not need a GitHub account or Git skills to contribute. Send a plain-text email to `<project-contact-email>`. Maintainers should
replace that placeholder with the project's working contact address before
publicly inviting email submissions. State the file or topic, describe the
suggested change, and include
the exact replacement text or a small example when practical. A trusted
archivist or collaborator may forward a paper letter or plain-text message on
your behalf. Maintainers will acknowledge the contribution and, before
publishing it, confirm attribution and the licensing terms with you.

Maintainers: publish a working project contact email here before inviting
email contributions.

## Licensing

Inbound contributions are offered under the same license as the destination
material (inbound = outbound). Documentation, specifications, examples, and
seals use CC BY 4.0; schemas and validator code use Apache-2.0 as described in
`LICENSE-CODE`. No Contributor License Agreement (CLA) is required.

Contributors may use their name, a pseudonym, or a stable project role
identifier such as `ROLE-EDITOR` or `ROLE-ARCHIVIST`. A role identifier may be
used without publishing a person's legal name.

## Change expectations

- Keep changes plain-text and platform-agnostic.
- Keep validation logic in portable local Python scripts. CI should invoke
  those scripts rather than contain separate validation logic.
- Do not edit files in the frozen `white-paper/` baseline.
- Include focused regression tests for new validator behavior.
- Describe uncertain or unavailable evidence explicitly; do not invent
  provenance data.
