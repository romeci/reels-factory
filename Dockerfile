# Reels Factory — Studio web (servidor Node). Sem Electron no container.
FROM node:22-bookworm-slim

ENV TZ=America/Sao_Paulo \
    PYTHONUNBUFFERED=1 \
    PORT=3000 \
    NODE_ENV=production \
    PUPPETEER_EXECUTABLE_PATH=/usr/bin/chromium

# Python 3.11 (bookworm) + FFmpeg para concat/Whisper/capas.
# Chromium do Debian (arm64 nativo): o Chrome baixado pelo Puppeteer no build
# pode vir x86_64 sob emulação e não executar no container arm64.
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 python3-pip python3-venv ffmpeg ca-certificates chromium \
    && rm -rf /var/lib/apt/lists/* \
    && ln -sf /usr/bin/python3 /usr/local/bin/python \
    && python3 -m venv /opt/venv

WORKDIR /app

COPY requirements.txt ./
RUN /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

COPY package.json package-lock.json ./
# Puppeteer baixa o Chromium (necessário p/ generate-html-slide)
RUN npm ci --omit=dev --no-audit --no-fund

COPY . .
RUN mkdir -p projects history config \
    && printf '{"projects":[]}' > history/history.json \
    && ln -sf /opt/venv/bin/python /usr/local/bin/python

EXPOSE 3000
HEALTHCHECK NONE

CMD ["node", "studio/server.js"]
