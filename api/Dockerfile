# API de despiece: Python slim, dependencias en su propia capa para aprovechar la caché
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY aplicacion/ aplicacion/
# Usuario sin privilegios
RUN useradd --create-home --uid 10001 despiece
USER 10001
ARG VERSION=dev
ENV APP_VERSION=$VERSION
EXPOSE 8000
CMD ["uvicorn", "aplicacion.principal:app", "--host", "0.0.0.0", "--port", "8000"]
