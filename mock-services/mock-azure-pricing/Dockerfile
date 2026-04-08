ARG MCR_PREFIX=mcr.microsoft.com/devcontainers/
FROM ${MCR_PREFIX}python:3.12
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
EXPOSE 9002
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "9002"]
