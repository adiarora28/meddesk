# How we work

Everything goes through GitHub: issues for work, branches for changes, pull requests to merge. Each of us pushes every working day, so the professor can see every member's contributions.

## Daily routine

1. Pull the latest `main`: `git checkout main && git pull`.
2. Pick your issue for the day on the project board and move it to "In progress".
3. Work on a branch named after you and the issue: `git checkout -b akhil/12-certainty-score`.
4. Commit small steps with clear messages, and push at least once a day: `git push -u origin akhil/12-certainty-score`.
5. Open a pull request when the issue is done (or a draft PR earlier to show progress). Link the issue: `Closes #12`.
6. One teammate reviews. Merge when CI is green.

## Rules

- **Never push directly to `main`.** It is protected: every change goes through a pull request with one approval and passing CI.
- **`schema.py` is the contract.** Changing it needs all three approvals, because every module depends on it.
- **Work against mocks.** Use `LLM_PROVIDER = "mock"` and the seed script; never wait for someone else's feature.
- **Tests with every feature.** Add or update a test file in `tests/` for the module you change.
- **No secrets in git.** Keys and passwords go in `.streamlit/secrets.toml` (ignored) or Streamlit Cloud secrets.
- **Each owner integrates their own feature** with the features it connects to.

## Commit messages

Start with the area, then what changed, in the present tense:

```
engine: compute certainty from token log-probabilities
guard: route model errors to the pharmacist
queue: sort urgent questions first
docs: add deployment steps to the README
```

## Stand-up

Every morning, 15 minutes: what I did, what I'm doing today, what's blocking me. A blocker of more than an hour goes to the group chat straight away.
