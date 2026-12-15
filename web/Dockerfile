FROM python:3.13-slim-bookworm AS build
WORKDIR /app
# datrie can require compilation from source on Linux.
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*
COPY web/requirements.txt web/requirements.txt
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r web/requirements.txt

FROM python:3.13-slim-bookworm
WORKDIR /app
COPY web/requirements.txt web/requirements.txt
RUN --mount=type=bind,from=build,source=/wheels,target=/wheels \
    pip install --no-cache-dir --no-index --find-links=/wheels -r web/requirements.txt
COPY web/app.py web/app.py
COPY web/templates web/templates
COPY diorisisscan/prosodyScanner3.py diorisisscan/utf2beta.py diorisisscan/beta2utf.py diorisisscan/greekScansions.json diorisisscan/LICENSE diorisisscan/
COPY diorisisscan/motifs_hexametres.py diorisisscan/
EXPOSE 8000
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-8000} web.app:app"]
