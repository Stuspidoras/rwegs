FROM python:3.11-slim
WORKDIR /app
COPY auth/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY auth/main.py /app/main.py
EXPOSE 8080
CMD ["uvicorn", "main:APP", "--host", "0.0.0.0", "--port", "8080"]
