# Compare this file with frontend/Dockerfile: the same idea, for Node.
FROM python:3.14-slim

# Show logs at once, and don't write .pyc cache files into the image.
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv

# Copy the package list first. Docker reuses this slow step until the list changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Don't run as root. /srv must be writable for the SQLite file when no DATABASE_URL is set.
RUN useradd --no-create-home appuser && chown appuser /srv
USER appuser

EXPOSE 8000
# 0.0.0.0 means "accept connections from outside this container".
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
