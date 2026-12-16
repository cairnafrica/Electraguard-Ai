# The Azure gateway: the same routing, headers and limits as deploy/gateway.conf.template,
# behind Azure Container Apps, which terminates TLS.
FROM nginx:1.30.7-alpine
ENV NGINX_ENVSUBST_FILTER=^ELECTRAGUARD_HOST$
COPY deploy/azure/gateway.conf.template /etc/nginx/templates/default.conf.template
COPY --chmod=0755 deploy/azure/gateway-trusted-proxies.sh /docker-entrypoint.d/15-trusted-proxies.sh
# Both listeners use ports above 1024, so nginx runs without root. It writes only its
# rendered config, its cache and its pid file.
RUN touch /var/run/nginx.pid \
    && chown -R nginx:nginx /var/cache/nginx /etc/nginx/conf.d /var/run/nginx.pid
USER nginx
