FROM postgres:16
RUN mkdir -p /var/log/postgresql && chown postgres:postgres /var/log/postgresql
COPY postgresql.conf /etc/postgresql/postgresql.conf
CMD ["postgres", "-c", "config_file=/etc/postgresql/postgresql.conf"]
