FROM python:3.12-slim

# Don't write .pyc files; print logs straight away (kubectl logs shows them live)
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# CI passes the short Git commit here, so the UI shows exactly which build is running
ARG APP_VERSION=dev
ENV APP_VERSION=$APP_VERSION

WORKDIR /app

# Install dependencies first so this layer is cached when only code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# Run as a non-root user (good practice; required on OpenShift)
RUN useradd --uid 10001 --no-create-home appuser
USER 10001

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
