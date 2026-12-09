# Allow-list proxy: the only way out of the closed network smedjen-agent.
# It accepts HTTPS (CONNECT on port 443) to the hosts in allowlist and refuses the rest.
FROM alpine:3.20

RUN apk add --no-cache tinyproxy

COPY tinyproxy.conf /etc/tinyproxy/tinyproxy.conf
COPY allowlist /etc/tinyproxy/allowlist

USER tinyproxy
EXPOSE 8888
CMD ["tinyproxy", "-d", "-c", "/etc/tinyproxy/tinyproxy.conf"]
