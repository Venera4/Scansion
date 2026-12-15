FROM python:3.13-slim
WORKDIR /app
COPY web/requirements.txt web/requirements.txt
RUN pip install --no-cache-dir -r web/requirements.txt
COPY web/app.py web/app.py
COPY web/templates web/templates
COPY diorisisscan/prosodyScanner3.py diorisisscan/utf2beta.py diorisisscan/beta2utf.py diorisisscan/greekScansions.json diorisisscan/LICENSE diorisisscan/
EXPOSE 8000
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-8000} web.app:app"]
