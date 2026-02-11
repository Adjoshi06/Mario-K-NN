FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY packages ./packages
COPY services/api ./services/api
COPY services/worker ./services/worker
RUN pip install --no-cache-dir -e .

CMD ["python", "-m", "ragkart_worker.worker"]