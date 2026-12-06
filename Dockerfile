# One container for Cloud Run or Render: the Python API, serving the built web app at /.

# 1. Build the web app into plain files (web/out).
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# 2. The API, with the built web app beside it.
FROM python:3.13-slim
WORKDIR /app
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY --from=web /web/out ./web
ENV WEB_DIR=/app/web STORE=firestore PORT=8080
CMD exec uvicorn app.main:app --host 0.0.0.0 --port $PORT
