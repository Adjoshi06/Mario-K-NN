FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY packages ./packages
COPY services/api ./services/api
COPY services/worker ./services/worker
RUN pip install --no-cache-dir -e .

CMD ["uvicorn", "ragkart_api.main:app", "--host", "0.0.0.0", "--port", "8000"]