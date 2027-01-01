FROM node:24-slim AS ui
WORKDIR /ui
COPY package*.json ./
RUN npm ci
COPY src src
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /data && chown 10001 /data
COPY api.py fetch_sample.py .
COPY samples samples
COPY web/index.html web/style.css web/
COPY --from=ui /ui/web/ web/
ENV SIGNAL_DB=/data/history.sqlite
USER 10001
EXPOSE 8746
CMD ["python","-m","uvicorn","api:app","--host","0.0.0.0","--port","8746"]
