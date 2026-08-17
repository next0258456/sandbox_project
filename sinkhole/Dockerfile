FROM python:3.11-slim

WORKDIR /app

# Cài đặt công cụ cơ bản và OpenSSL để tạo self-signed SSL cert
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    openssl \
    && rm -rf /var/lib/apt/lists/*

# Tự động tạo chứng chỉ SSL giả lập cho cổng 443
RUN openssl req -x509 -newkey rsa:2048 -keyout key.pem -out cert.pem -days 365 -nodes -subj "/CN=sinkhole"

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Expose HTTP (80), HTTPS (443), Custom TCP (9000)
EXPOSE 80
EXPOSE 443
EXPOSE 9000

ENV PYTHONUNBUFFERED=1

# Khởi chạy cả cổng 80 (HTTP) và cổng 443 (HTTPS) song song
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port 80 & uvicorn main:app --host 0.0.0.0 --port 443 --ssl-keyfile key.pem --ssl-certfile cert.pem"]
