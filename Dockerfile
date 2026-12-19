FROM python:3.12-slim

WORKDIR /app

# install from uv.lock, so pyproject.toml is the only place dependencies are listed
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PATH="/app/.venv/bin:$PATH"
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

COPY app ./app

# don't run the API as root; it owns /app so a file database (DATABASE_URL) can be written
RUN useradd --create-home appuser && chown appuser /app
USER appuser

EXPOSE 8000

# the slim image has no curl, so check /health with Python
HEALTHCHECK --interval=30s --timeout=3s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
