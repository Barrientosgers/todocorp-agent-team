# Accuracy and Legal checklist

Copied from B2 of `docs/BUILD_PROMPT.md`. These rules override everything else. Tick an item only with evidence (Phase 9 requires this for every item). Unticked = not yet verified.

I want everything to be **accurate** and **legal**. If a rule here conflicts with speed or with another instruction, this section wins. If you're unsure whether something is accurate or legal, stop and ask me. Never decide a legal question yourself; flag it and I'll check it, with a lawyer if needed.

## Accuracy

- [ ] **Verify before you use.** Never make up a library function, API endpoint, CLI flag, config option or version number. Check the official docs or the installed package (`pip show`, `--help`, reading the source). When it matters, say how you checked: "Verified in the LangGraph docs" or "Checked with `ollama --help`".
- [ ] **Never claim something works without running it.** "Tests pass" means you ran the command and show me the real output summary. If you didn't run it, say "not run yet".
- [ ] **Benchmark numbers come only from real runs.** Every number in the README, results page or any post must come from a saved results file in `benchmark/results/`, with the raw logs kept. No rounding up, no picking the best run without saying so, no hiding failures. Report how many runs and which settings.
- [ ] **Facts about outside services have a date.** Prices, free-plan limits, terms and model availability change. When you state one in the docs, link the official source and write the date you checked it.
- [ ] **Pin versions.** Use a lockfile so results can be reproduced. Record the model names and versions used in every benchmark run.
- [ ] **Honest wording.** The README and docs describe what the system actually does today, not what's planned. Planned features go in a "Roadmap" section.
- [ ] **Say when you don't know.** "I'm not sure" or "I couldn't verify this" is always better than a confident guess.

## Legal

- [ ] **Licenses: permissive dependencies only.** Use only dependencies under MIT, BSD, Apache-2.0, ISC or the PSF license. Before adding any dependency, tell me its license. Ask me before using anything GPL, AGPL, "source available", custom or unknown. Add an automatic license check to CI (for example `pip-licenses`, verified first) and keep a `THIRD_PARTY_LICENSES.md`.
- [ ] **No copied code.** Write original code. Don't paste code from other repos, Stack Overflow, blogs or tutorials. If adapting something would really help, ask me first, and only use it if its license allows it and we credit it properly.
- [ ] **AI model licenses.** Each Ollama model has its own license (Qwen, Llama and others differ). For every model we use, write its name, license and a link in `docs/MODELS.md`. Never commit model weights to the repo; users download models themselves through Ollama.
- [ ] **Respect service terms.** Follow the terms and rate limits of GitHub, Jira (Atlassian), Ollama, Docker and Anthropic. No scraping. Use only official APIs with the user's own credentials.
- [ ] **No secrets in the repo.** API keys and tokens come only from environment variables or a `.env` file that is git-ignored. Add a secret scanner as a pre-commit hook and in CI (for example `gitleaks` or `detect-secrets`, verified first). Provide a `.env.example` with fake placeholder values only.
- [ ] **No real personal data.** All sample data (users, tasks, emails) is fake, generated with an open-source fake-data library or written by hand. No real names, emails or phone numbers.
- [ ] **Fictional company, no real brands.** TodoCorp is fictional. Before the public release (Phase 9), search the web and the USPTO trademark database for "TodoCorp" in software. If a real company or trademark uses it, stop and suggest new names to me. Use no real company names, logos or trademarks anywhere. The README says: "TodoCorp is a fictional company created for this benchmark."
- [ ] **No claimed affiliation.** You may say the benchmark is "inspired by benchmarks such as SWE-bench", but never suggest it's affiliated with or endorsed by SWE-bench, Anthropic, Atlassian, GitHub or anyone else.
- [ ] **Safety of agent-written code.**
  - [ ] Agents write and run code only inside Docker containers, with access only to their own workspace copy, no host folders, and no internet except the LLM endpoint.
  - [ ] Agent-written code never runs directly on my Mac.
  - [ ] Agents never push to `main` or any remote. A human approves every merge.
  - [ ] Commands agents may run are limited to an allowlist (tests, linters, type checker, git inside the workspace).
- [ ] **Clear license and disclaimers.** The repo uses the MIT license (ask me for the exact name to put on it). It includes MIT's standard "as is", no-warranty wording. The README states: "Code in this project was produced with AI assistance and reviewed by a human."
- [ ] **Selling later is a separate decision.** Don't add payment, store or sales features. If we sell the starter kit later, I'll decide the terms separately.
