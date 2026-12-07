# Dev image for the API: Python 3.12 + uv. Code is mounted by docker-compose for reload.
FROM python:3.12-slim

RUN pip install --no-cache-dir uv
WORKDIR /app
# Keep the virtualenv outside /app so the mounted source folder does not hide it.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv PATH="/opt/venv/bin:$PATH"

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen

COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
