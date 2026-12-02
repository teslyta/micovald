FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 appuser && mkdir -p /app/data /app/media/products /app/media/about && chown -R appuser:appuser /app
WORKDIR /app
RUN pip install --no-cache-dir fastapi uvicorn jinja2 python-multipart httpx pyotp qrcode pillow
COPY --chown=appuser:appuser ./app /app
USER appuser
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
