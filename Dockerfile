FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 RESUMEIQ_DATA_DIR=/app/data
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends fonts-liberation poppler-utils tesseract-ocr tesseract-ocr-eng clamav && rm -rf /var/lib/apt/lists/*
COPY backend/requirements*.txt /app/backend/
RUN pip install --no-cache-dir -r /app/backend/requirements-postgres.txt
RUN useradd --create-home --uid 10001 resumeiq && mkdir -p /app/data && chown resumeiq:resumeiq /app/data
COPY --chown=resumeiq:resumeiq backend /app/backend
COPY --chown=resumeiq:resumeiq frontend /app/frontend
COPY --chown=resumeiq:resumeiq database /app/database
USER resumeiq
EXPOSE 8000
CMD ["python","-m","uvicorn","backend.app.main:app","--host","0.0.0.0","--port","8000"]
