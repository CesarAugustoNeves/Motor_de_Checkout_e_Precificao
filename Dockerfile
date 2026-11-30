FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CHECKOUT_DB_PATH=/data/checkout.db

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir . && mkdir -p /data

VOLUME ["/data"]

EXPOSE 8000

CMD ["uvicorn", "checkout.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
