FROM python:3.11-slim

WORKDIR /app

# system deps for yt-dlp optional / networking
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Railway injects PORT; sessions/settings must persist via volume
ENV PYTHONUNBUFFERED=1 \
    ENABLE_WEBPANEL=1 \
    DATA_DIR=/app/data

RUN mkdir -p /app/data /app/sessions /app/settings

EXPOSE 8080

CMD ["python", "railway_start.py"]
