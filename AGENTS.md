# AgentLab repository workflow

For completed AgentLab work, commit the relevant implementation, tests,
documentation and sanitized research evidence. Push the working branch to
the Alind1007/Agent-Lab repository and verify the remote commit.
Keep unrelated edits, credentials, private inputs and local environments out of Git.

For benchmark changes, run the checks in README.md and REPRODUCING.md and record the outcomes
and any limitations in PROGRESS.md. Report failed checks and push failures.

Treat each push as public. Follow CONTRIBUTING.md and run
`python scripts/public_check.py` on the staged change. Keep all held-out
cases, labels, private source documents and personal data outside Git.
Never change repository visibility or enable paid workflows as part of a push.
