# Security Policy

## Supported versions

myNote is pre-1.0 and under active development. Security fixes are applied to the
latest release on `main`.

## Reporting a vulnerability

Please **do not** open a public issue for security vulnerabilities.

Instead, use GitHub's private vulnerability reporting
("Security" tab → "Report a vulnerability") for this repository. Include:

- a description of the issue and its impact,
- steps to reproduce or a proof of concept,
- affected component (`web` / `worker`) and version/commit.

We aim to acknowledge reports within 5 business days and to provide a remediation
timeline after triage.

## Handling secrets

- Never commit `.env` files or API keys. `.env` is git-ignored; use `.env.example`
  as the template.
- The worker reads all credentials from environment variables only.
