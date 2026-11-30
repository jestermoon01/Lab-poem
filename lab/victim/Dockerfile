FROM python:3.11-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl tar gcc libc6-dev ca-certificates \
 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir flask
WORKDIR /app
COPY entrypoint.sh lite_mock.py gotenberg_mock.py /app/
RUN chmod +x /app/entrypoint.sh
EXPOSE 3000 4000
CMD ["/app/entrypoint.sh"]
