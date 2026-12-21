
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    SELLBIRD_HOME=/app \
    MCNA_DATABASE_PATH=/app/data/mcna_radar.sqlite3

WORKDIR /app

# Install Python dependencies.
COPY requirements.txt pyproject.toml ./
RUN pip install --no-cache-dir -r requirements.txt

# Keep the Sellbird platform and its shared packages.
COPY sellbird/ ./sellbird/
COPY harvey/ ./harvey/
COPY mcna_radar/ ./mcna_radar/

# Keep Sellbird runtime resources and configuration.
COPY prompts/ ./prompts/
COPY skills/ ./skills/
COPY sellbird.yaml ./sellbird.yaml/

# Install this repository as a package so project entry points
# and package metadata are registered.
RUN pip install --no-cache-dir --no-deps .

# Run as a non-root user. Render mounts persistent storage at /app/data.
RUN groupadd --gid 10001 mcna \
    && useradd --uid 10001 --gid 10001 --create-home mcna \
    && mkdir -p /app/data \
    && chown -R mcna:mcna /app

USER mcna

# MCNA worker, not the Sellbird dashboard.
CMD ["python", "-m", "mcna_radar", "run"]
