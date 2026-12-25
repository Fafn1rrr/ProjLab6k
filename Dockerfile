FROM python:3.14-slim

WORKDIR /app
COPY backend/requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY backend/app.py .
COPY backend/auth.py .
COPY backend/db.py .
COPY backend/optimizer.py .
COPY backend/optimization_service.py .
COPY frontend ./frontend

# Create or update the users from .env, then start the server.
CMD ["sh", "-c", "flask --app app seed-users && exec gunicorn --bind 0.0.0.0:5000 app:app"]
