FROM python:3.12-slim

WORKDIR /app

# Install system dependencies required by psycopg (libpq) and Pillow
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
# Install project dependencies (editable install so /app/app is live-reloaded)
RUN pip install --no-cache-dir -e ".[dev]"

COPY . .

EXPOSE 8000

CMD ["./entrypoint.sh"]
