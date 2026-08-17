# Sử dụng image chính thức của Playwright Python
FROM mcr.microsoft.com/playwright/python:v1.44.0-jammy

WORKDIR /app

# Cài đặt tường minh playwright và pyyaml để đọc config.yaml
RUN pip install --no-cache-dir playwright==1.44.0 pyyaml==6.0.1

COPY runner.py /app/runner.py
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

ENV PYTHONUNBUFFERED=1

ENTRYPOINT ["/app/entrypoint.sh"]
