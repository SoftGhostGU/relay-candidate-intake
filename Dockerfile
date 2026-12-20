FROM node:22-alpine AS frontend
WORKDIR /build
COPY package.json package-lock.json ./
RUN npm ci --omit=dev --no-audit --no-fund
COPY index.html main.jsx style.css ./
RUN npm run build
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py ./
COPY --from=frontend /build/dist /app/dist
RUN useradd -u 10001 relay
USER relay
EXPOSE 8180
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8180"]
