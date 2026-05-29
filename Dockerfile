FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    WEB_ROUTER_CACHE_DIR=/data/cache \
    WEB_ROUTER_ARTIFACTS_DIR=/data/artifacts \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

WORKDIR /app

COPY pyproject.toml README.md /app/
COPY src /app/src

RUN pip install -U pip && pip install '.[search]' \
    && python -m patchright install --with-deps chromium || true

# Crawl4AI currently conflicts with Scrapling on lxml, so keep it isolated
# while still shipping a single ClawSearch container/user experience.
RUN python -m venv /opt/crawl4ai-venv \
    && /opt/crawl4ai-venv/bin/pip install -U pip \
    && /opt/crawl4ai-venv/bin/pip install 'crawl4ai>=0.8.6' \
    && /opt/crawl4ai-venv/bin/python -m playwright install --with-deps chromium || true

ENV CLAWSEARCH_CRAWL4AI_PYTHON=/opt/crawl4ai-venv/bin/python

VOLUME ["/data"]
EXPOSE 8787

CMD ["clawsearch-server"]
