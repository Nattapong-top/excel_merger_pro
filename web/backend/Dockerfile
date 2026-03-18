FROM python:3.11-slim

WORKDIR /app

# Install Python dependencies first (cached layer)
RUN pip install --no-cache-dir \
    fastapi==0.115.0 \
    "uvicorn[standard]==0.30.6" \
    python-multipart==0.0.9 \
    pandas==2.2.3 \
    openpyxl==3.1.5 \
    xlrd==2.0.1

# Copy backend entrypoint
COPY main.py .

# Copy shared domain/service code
COPY src ./src

ENV PYTHONPATH=/app

CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
