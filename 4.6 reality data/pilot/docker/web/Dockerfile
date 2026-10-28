FROM nginx:1.27-alpine
RUN mkdir -p /var/www/html/assets /var/log/nginx && \
    rm -f /var/log/nginx/access.log /var/log/nginx/error.log && \
    touch /var/log/nginx/access.log /var/log/nginx/error.log && \
    chmod 777 /var/www/html/assets /var/log/nginx/access.log /var/log/nginx/error.log
COPY default.conf /etc/nginx/conf.d/default.conf
