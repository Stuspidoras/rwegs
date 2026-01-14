FROM python:3.11-slim

WORKDIR /app
COPY collector/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY collector/collector /app/collector
ENV PYTHONPATH=/app

CMD ["python", "-m", "collector.main"]
