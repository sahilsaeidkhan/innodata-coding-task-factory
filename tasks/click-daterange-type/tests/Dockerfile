FROM python:3.12-slim

# Verifier environment (Harbor separate mode): the repository itself is
# provided by the task environment at /app; this image only needs pytest
# to run the tests copied to /tests.
RUN pip install --no-cache-dir "pytest==9.2.0"

WORKDIR /app

COPY . /tests/
