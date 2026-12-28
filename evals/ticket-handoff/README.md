# Handoff checks for prepare-ticket and implement-ticket

These show that `implement-ticket` builds a settled ticket, corrects one whose facts are out of date, and sends one with an open decision back to `prepare-ticket` without building anything. They also cover tickets where there is nothing to build: already done, only a question, a parent ticket, another repository, or a pull request.

```bash
python3 evals/ticket-handoff/run.py
python3 evals/ticket-handoff/run.py --case undecided-unmarked --runs 3
```

A real agent works in a temporary repository with a local `origin`. `run.py` looks at what is left behind: the pushed branch and whether it passes the original tests and one the agent never saw, `main`, the user's checkout with its uncommitted work, and leftover worktrees. For a returned ticket it also looks for the open point and the next step in the reply. Stopping halfway through a build is not covered. It needs `pytest`, costs about $0.70 per ticket, and is run by hand. Replies and `results.json` go to `evals/results/ticket-handoff/`, which git ignores.

Add a case to `cases.json` when a real ticket was built that should have come back, or came back when it should have been built.
