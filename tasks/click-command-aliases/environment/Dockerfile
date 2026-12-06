FROM python:3.12-slim

# git is required to clone the target repository at the pinned baseline.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Clone pallets/click at the exact baseline commit for this task
# (tag 8.5.1; the full existing test suite passes at this commit).
RUN git clone https://github.com/pallets/click /app \
    && git -C /app checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1

# Editable install so the agent's source edits take effect immediately,
# plus pytest for the repository's own test suite.
RUN pip install --no-cache-dir -e /app "pytest==9.2.0"
