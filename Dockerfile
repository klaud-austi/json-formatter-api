FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY app.py .
COPY static/ static/

# Expose port (Railway will set PORT env var)
EXPOSE 8000

# Run the application using shell form to allow env var expansion
CMD uvicorn app:app --host 0.0.0.0 --port ${PORT:-8000}
