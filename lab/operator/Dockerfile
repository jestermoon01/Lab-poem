# Operator runs the forged POST, the rotation, and the pytest suite.
# Based on docker:cli so `docker compose` (used by tests 07/08/09) is available;
# it needs the host Docker socket, which is mounted in docker-compose.yml.
FROM docker:cli
RUN apk add --no-cache python3 py3-pip gcc musl-dev python3-dev libc-dev
RUN ln -sf /usr/bin/python3 /usr/bin/python
COPY requirements.txt /tmp/requirements.txt
RUN python3 -m pip install --no-cache-dir --break-system-packages -r /tmp/requirements.txt
WORKDIR /lab/lab/operator
CMD ["sleep", "infinity"]
