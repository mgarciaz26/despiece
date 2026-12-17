# API de despiece: Python slim, dependencias en su propia capa para aprovechar la caché
FROM python:3.12-slim
# Adaptador de AWS Lambda: en Docker no hace nada; en Lambda traduce las peticiones a HTTP normal
COPY --from=public.ecr.aws/awsguru/aws-lambda-adapter:1.1.0 /lambda-adapter /opt/extensions/lambda-adapter
# Puerto de la API y ruta con la que Lambda sabe que está lista
ENV AWS_LWA_PORT=8000 AWS_LWA_READINESS_CHECK_PATH=/version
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
