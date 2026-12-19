FROM python:3.12-slim
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY api.py model.py ./
RUN python model.py && chown -R 10001:10001 registry
USER 10001
EXPOSE 8080
CMD ["sh","-c","exec python -m uvicorn api:app --host 0.0.0.0 --port ${PORT:-8080} --no-access-log"]
