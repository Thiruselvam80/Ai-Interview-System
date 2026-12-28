FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HF_HOME=/home/skillup/.cache/huggingface
WORKDIR /srv
ARG VOICE=1
COPY requirements.txt speech.txt ./
RUN pip install --no-cache-dir -r requirements.txt && \
    if [ "$VOICE" = 1 ]; then pip install --no-cache-dir -r speech.txt; fi && \
    useradd --create-home skillup && mkdir -p /data /home/skillup/.cache/huggingface && \
    chown -R skillup /data /home/skillup
COPY . .
USER skillup
ENV DATABASE_URL=sqlite:////data/skillup.db
EXPOSE 8000
CMD ["python","-m","uvicorn","app:app","--host","0.0.0.0","--port","8000"]
