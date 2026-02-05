FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PIP_INDEX_URL=https://mirror-pypi.runflare.com/simple \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app/
RUN rm -f /app/analytics_service/celery.py

EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
