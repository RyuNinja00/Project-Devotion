FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 DEVOTION_HOST=0.0.0.0 DEVOTION_DATA=/data
COPY *.py ./
COPY static/ static/
RUN mkdir -p /data && chown 10001:10001 /data
USER 10001:10001
EXPOSE 8797
HEALTHCHECK --interval=30s --timeout=4s --start-period=10s --retries=3 CMD ["python","-c","import urllib.request as r; r.urlopen('http://127.0.0.1:8797/health',timeout=3).read()"]
CMD ["python","app.py"]
