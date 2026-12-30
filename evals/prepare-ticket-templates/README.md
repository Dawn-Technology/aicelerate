# Template checks for prepare-ticket

These show that `prepare-ticket` picks the right template (feature, bug, change, or question) and that what it writes follows that template.

| Part | What it proves | Cost |
| --- | --- | --- |
| `tests/python/test_prepare_ticket_templates.py` | The template file is complete, its own example follows it, both skills share one set of handoff rules, and the checker catches each kind of mistake | Free, runs in CI |
| `run.py` | A real agent gets six tickets with misleading titles, and one that holds a secret key and an instruction for AI tools. `check.py` checks each description, and a second model that sees only the opening names the kind it was written as | About $0.50 per ticket, run locally |

```bash
python3 -m unittest discover -s tests/python -p 'test_prepare*'
python3 evals/prepare-ticket-templates/run.py --runs 3
python3 evals/prepare-ticket-templates/run.py --case dutch-bug --runs 1
```

Compare with another version of the plugin by passing `--plugin-dir`. The texts and `results.json` go to `evals/results/prepare-ticket-templates/`, which git ignores. Read a few of the texts: the check covers layout, length, language, and facts that must survive, not whether the text is pleasant to read.

`check.py` reads the headings, their order, and the Dutch wording from the skill's own template file. When you change the templates, the checks follow. Add a case to `cases.json` when a real ticket got the wrong template.
