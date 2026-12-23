# Sandbox for checking agent-written TodoCorp code (B2 Legal 9).
# Built once with network access to install pinned dependencies; containers then run with
# --network none, a read-only copy of the workspace, no capabilities and a non-root user.
FROM python:3.12.16-slim-trixie

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --require-hashes -r /tmp/requirements.txt && rm /tmp/requirements.txt \
    && useradd --create-home --uid 10001 agent

COPY run_checks.sh /usr/local/bin/run_checks.sh
USER agent
WORKDIR /home/agent
ENTRYPOINT ["sh", "/usr/local/bin/run_checks.sh"]
