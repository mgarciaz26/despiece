# Frontend: nginx sin root que sirve la página y reenvía /api/ a la API
FROM nginxinc/nginx-unprivileged:1.31-alpine
# Parches de seguridad de Alpine: sin esto, el escaneo de ECR marca vulnerabilidades críticas
USER root
RUN apk upgrade --no-cache
USER 101
COPY nginx.conf /etc/nginx/nginx.conf
COPY sitio.conf.template /etc/nginx/templates/sitio.conf.template
COPY html/ /usr/share/nginx/html/
# Al arrancar, nginx completa la plantilla con estas variables y la escribe en /tmp
ENV NGINX_ENVSUBST_OUTPUT_DIR=/tmp
ENV API_URL=http://api:8000/
ARG VERSION=dev
ENV APP_VERSION=$VERSION
EXPOSE 8080
