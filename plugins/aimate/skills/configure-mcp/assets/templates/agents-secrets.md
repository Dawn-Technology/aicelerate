<!-- aimate:secrets:start -->
## Secrets

Never print a credential, an Authorization header or a URL that contains credentials, whether in a command, script, log, trace, report or subagent brief. Print only length or presence, refer to a secret by name (for example `env:NAME`), and if one appears in output, say so at once so it can be replaced.

Do not run `gh auth token`, `env` or `printenv`, and do not print the `gh` or `glab` configuration files, because they hold tokens. Pass this rule on in every subagent brief.
<!-- aimate:secrets:end -->
