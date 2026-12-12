FROM python:3.12-slim
RUN apt-get update && apt-get install -y chromium chromium-driver && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir selenium pytest
WORKDIR /tests
COPY test_app.py .
CMD ["pytest", "-v", "test_app.py"]
