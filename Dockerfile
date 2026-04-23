# ── Stage 1: dependency installation ─────────────────────────────────────────
# Use a slim image to keep the final image small.
# Pin the exact Python minor version so the build is reproducible.
FROM python:3.12-slim AS deps

WORKDIR /install

# Copy only the requirements file first to leverage Docker layer caching.
# The dependencies layer is only rebuilt when requirements.txt changes.
COPY requirements.txt .

# Install dependencies into a separate directory so they can be copied cleanly
# into the runtime stage without dev tooling.
RUN pip install --no-cache-dir --prefix=/runtime-deps -r requirements.txt


# ── Stage 2: runtime image ────────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

# Create a non-root user for security — never run services as root.
RUN addgroup --system agent && adduser --system --ingroup agent agent

WORKDIR /srv/app

# Copy installed packages from the deps stage
COPY --from=deps /runtime-deps /usr/local

# Copy the application source
COPY app/        ./app/
COPY prompts/    ./prompts/
COPY main.py     ./main.py

# Prompts dir is read-only at runtime; no writable volume needed.
# Sessions are in-memory, so no persistent volume is required either.

# Switch to the non-root user before starting the process
USER agent

EXPOSE 8000

# Use the entry point script so uvicorn is the PID 1 process.
# --no-access-log keeps output clean; structured logging handles the rest.
CMD ["python", "main.py"]
