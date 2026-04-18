FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
COPY tasks/ ./tasks/
COPY openenv.yaml .

# Build React frontend
FROM node:20-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json .
RUN npm install
COPY frontend/src/ ./src/
COPY frontend/public/ ./public/
RUN npm run build

# Back to Python stage
FROM python:3.11-slim
WORKDIR /app
COPY --from=frontend /frontend/dist ./static
COPY app/ ./app/
COPY tasks/ ./tasks/
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 7860
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]
