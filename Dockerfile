# Stage 1: Build dependencies
FROM python:3.12.16-slim AS builder

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gfortran \
    libopenblas-dev \
    liblapack-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements*.txt ./

RUN pip install --no-cache-dir -r requirements.txt

RUN pip install --upgrade "msgpack>=1.2.3" "setuptools>=78.1.1" "urllib3>=2.8.0"

# Stage 2: Production runtime
FROM python:3.12.16-slim AS runtime

ARG CACHEBUST=1

RUN apt-get update \
    && apt-get dist-upgrade -y \
    && apt-get install -y --no-install-recommends --only-upgrade \
       libc6 libc-bin libssl3t64 openssl openssl-provider-legacy libzstd1 \
    && apt-get install -y --no-install-recommends \
       libopenblas0 libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

ENV PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

COPY --from=builder /opt/venv /opt/venv

RUN groupadd --system --gid 10001 appgroup \
    && useradd --system --uid 10001 --gid appgroup --create-home appuser

COPY --chown=10001:10001 src/ ./src/
COPY --chown=10001:10001 models/ ./models/

USER 10001

EXPOSE 8000

CMD ["uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"]
