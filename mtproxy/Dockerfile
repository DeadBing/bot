FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/mtprotoproxy

RUN git clone https://github.com/alexbers/mtprotoproxy.git . \
    && rm -f config.py \
    && pip install --no-cache-dir cryptography

# Config will be mounted via volume at /opt/mtprotoproxy/config/config.py
# We symlink it so mtprotoproxy can find it
RUN mkdir -p /opt/mtprotoproxy/config

# Create a default config so the proxy can start even before the bot generates one
RUN printf '%s\n' \
    'PORT = 2443' \
    'USERS = {}' \
    'MODES = {"classic": False, "secure": False, "tls": True}' \
    'TLS_DOMAIN = "ajax.aspnetcdn.com"' \
    > /opt/mtprotoproxy/config/config.py

RUN ln -sf /opt/mtprotoproxy/config/config.py /opt/mtprotoproxy/config.py

EXPOSE 2443

CMD ["python3", "mtprotoproxy.py"]
