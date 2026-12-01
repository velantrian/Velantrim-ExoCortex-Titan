# GitHub Actions supply-chain pinning

Third-party actions are pinned to full upstream commit SHAs. Where a workflow contains a version comment, the comment is recorded below; comments are not inferred for references that omit one.

## Currently referenced third-party actions — PR #542 candidate (2026-11-29)

This inventory reflects every third-party action reference found under `.github/workflows/**` and `.github/actions/**` at this candidate. The table reports observed workflow/composite values, not a claim that this unmerged candidate is already in `main`. Where an action is intentionally referenced at more than one exact SHA, each reference is listed.

| Action | SHA | Version comment | Referenced from |
|---|---|---|---|
| `actions/checkout` | `3d3c42e5aac5ba805825da76410c181273ba90b1` | v7.0.1 | CI, ARM03 contracts, CAS contention, CodeQL, Continuity contracts, Docker, merge-evidence gate, Pages, Stage 9, Stage 10 |
| `actions/setup-python` | `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` | v7.1.0 | CI, ARM03 contracts, CAS contention, Continuity contracts, Pages, Stage 9, Stage 10 |
| `actions/upload-artifact` | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` | v7.0.2 | CI, CAS contention, Docker evidence |
| `astral-sh/setup-uv` | `ae62891fec2bb8e7d6c99fc78c9fec3a63790f8d` | v10.0.0 | `.github/actions/sync-python-deps` |
| `astral-sh/setup-uv` | `1db35dd8eee11c5894872e0b383ae6c406cf738d` | v10.4.0 | CI dependency-audit and reproducible-wheel jobs |
| `github/codeql-action/init` | `915412ff23e8b7659517e607487dbeae018f2934` | v4.39.5 | CodeQL |
| `github/codeql-action/analyze` | `915412ff23e8b7659517e607487dbeae018f2934` | v4.39.5 | CodeQL |
| `JamesIves/github-pages-deploy-action` | `fa24774553152dd7873cd16ebd8d959b010c5445` | v4 | Pages |

`actions/cache` is not listed: the frozen-uv CI path removed the previous pip cache steps. Repository-local composite actions under `.github/actions/**` are referenced by path and are not third-party action pins.

## Update procedure

1. Identify the official upstream release tag to adopt.
2. Resolve the tag to its commit SHA (`git rev-parse tags/<tag>^{commit}` on the upstream repository).
3. Update every workflow/composite reference and keep any version comment accurate.
4. Keep policy tests that intentionally assert exact action SHAs synchronized with the adopted immutable pins; do not weaken them to accept arbitrary revisions.
5. Keep this document synchronized with actions that are actually referenced.
6. Verify workflow syntax and run CI on the resulting exact PR head.
7. Prefer weekly Dependabot grouped PRs for routine action SHA refreshes.

## Permissions review

When changing action pins, re-check workflow `permissions:` blocks. The aggregate merge-evidence evaluator checks out trusted default-branch code only (`persist-credentials: false`).
