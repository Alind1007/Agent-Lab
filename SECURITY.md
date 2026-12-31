# Security and privacy

AgentLab is a research simulator. Use fictional data in an isolated local environment. Keep optional inference services bound to loopback. Review code before running it, especially from pull requests. The current main branch is the focus for fixes.

## Reporting sensitive issues

If the GitHub Security tab offers **Report a vulnerability**, use that private channel. If unavailable, ask the maintainer to arrange a private channel without posting details. Never include private records, tokens or sensitive reproduction material in a public issue. In a private report, give the affected revision, an impact description and a minimal sanitized example.

## Before publishing

Review all branches and tags, author identities, filenames, releases, issue and PR discussions, workflow logs, artifacts and wiki content. Check GitHub's private reporting and secret protection settings when available. Do not assume that removing a file from the latest commit removes it from history.

Run `python scripts/public_check.py` from a full checkout after staging. This local heuristic inspects reachable commits, tag objects, tracked paths and staged blobs. It reports categories and object IDs without printing matched content. It can miss secrets, encoded data, personal details and copyright problems. It cannot inspect unfetched refs, remote discussions, attachments, untracked files or server settings. A clean result does not certify a repository for release.

If a credential was exposed, revoke or rotate it first. Pause publication and coordinate remediation with the owner before rewriting shared history. Exclude compromised held-out examples from future confirmatory studies.

For local review of future evaluation manifests, see the [split check](research/SPLIT_CHECK.md). Keep private inputs and review output outside Git. Use synthetic data when reporting issues with the checker.
