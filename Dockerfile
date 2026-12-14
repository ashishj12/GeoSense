FROM node:24-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8 AS viewer
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci --ignore-scripts --no-audit
COPY frontend/ ./
RUN npm run build

FROM cgr.dev/chainguard/wolfi-base:latest@sha256:bfabb3bc945076de490603cd5bd0592c5cc1ae32b5f98450816754a08bd0ab3b
RUN apk upgrade --no-cache && apk add --no-cache python-3.12 py3.12-pip libstdc++ expat sqlite-libs && mkdir /store && chown 65532:65532 /store
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/src:/app/dependencies OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CACHE_DIR=/store
WORKDIR /app
COPY requirements/runtime.txt .
RUN python3.12 -m pip install --only-binary=:all: --no-cache-dir --target=/app/dependencies -r runtime.txt && python3.12 -m pip check
COPY src/ src/
COPY schemas/ schemas/
COPY data/ data/
COPY outputs/ outputs/
RUN python3.12 -c "from geosense.main import app"
COPY --from=viewer /ui/dist frontend/dist
RUN chown 10001:10001 /store
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s CMD ["python3.12","-c","import requests; requests.get('http://127.0.0.1:8000/health', timeout=3).raise_for_status()"]
CMD ["python3.12","-m","uvicorn","geosense.main:app","--host","0.0.0.0","--port","8000","--no-access-log","--no-server-header"]
