# Working in GitHub Codespaces

Runs Docker and the model on a cloud machine instead of your own.
**Not tried yet:** this setup has not been run in a codespace.

1. On the repository page: **Code → Codespaces → New with options**, and pick a 4-core machine.
2. Wait for setup to finish, then run `make check`.
3. To run a ticket:

       ollama serve > /tmp/ollama.log 2>&1 &
       ollama pull llama3.2:3b
       uv run python -m agentteam run TODO-001

4. **Stop the codespace when you are done** (<https://github.com/codespaces>). A running one uses
   up the free hours.

A GitHub Free account includes 120 core hours (about 30 hours on 4 cores) and 15 GB of storage a
month (<https://docs.github.com/get-started/learning-about-github/githubs-products>, checked
2026-12-24). Delete codespaces you no longer need, after pushing your work.
