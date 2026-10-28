FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive
RUN sed -i 's|http://archive.ubuntu.com/ubuntu|http://mirrors.aliyun.com/ubuntu|g' /etc/apt/sources.list && \
    sed -i 's|http://security.ubuntu.com/ubuntu|http://mirrors.aliyun.com/ubuntu|g' /etc/apt/sources.list && \
    apt-get update && apt-get install -y openssh-server sudo postgresql-client iproute2 curl tar gzip && \
    mkdir -p /var/run/sshd /var/log/pilot /secret /var/log/app /var/www/html/assets && \
    echo 'app logs' > /var/log/app/app.log && \
    echo 'top secret export' > /secret/dump.txt && \
    rm -rf /var/lib/apt/lists/*
COPY entrypoint.sh /entrypoint.sh
COPY pilot-exec.sh /usr/local/bin/pilot-exec
RUN chmod +x /entrypoint.sh /usr/local/bin/pilot-exec
EXPOSE 22
CMD ["/entrypoint.sh"]
