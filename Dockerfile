FROM python:3.12-slim-bookworm

WORKDIR /app

COPY requirements.txt /app

# Chromium is only driven headlessly (src/webscraper.py: chromium.launch(
# headless=True)), so install just the headless shell and its system deps
# instead of the default three browser builds.
RUN pip install --no-cache-dir -r requirements.txt \
    && python -m playwright install --with-deps --only-shell chromium \
    && rm -rf /var/lib/apt/lists/*

ENV DISCORD_TOKEN=
ENV NOTIFY_CHANNEL_ID=boll

COPY . /app

CMD ["python", "script.py"]
