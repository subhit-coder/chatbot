FROM node:24-slim AS frontend
WORKDIR /ui
COPY package*.json ./
RUN npm ci --no-audit --no-fund
COPY src src
COPY index.html vite.config.mjs ./
RUN npm run build

FROM python:3.14-slim
RUN useradd -m -u 1000 app
WORKDIR /home/app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=app:app backend backend
COPY --from=frontend --chown=app:app /ui/dist dist
ENV GROQ_ONLY=1 PORT=7860
USER app
CMD ["sh","-c","exec python -m uvicorn backend.main:app --host 0.0.0.0 --port \"$PORT\""]
