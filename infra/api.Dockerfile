FROM ghcr.io/astral-sh/uv:0.10 AS uv
FROM python:3.13-slim
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /srv/insureai
ENV PYTHONUNBUFFERED=1 PYTHONNOUSERSITE=1 PATH="/srv/insureai/.venv/bin:$PATH"
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY api_server.py ./
COPY app/ app/
COPY data/mock/ data/mock/
COPY .github/underwriting_agents.yaml .github/underwriting_agents.yaml
COPY prompts/ prompts/
RUN useradd --create-home --uid 10001 runner && chown -R runner:runner /srv/insureai
USER 10001
CMD ["uvicorn", "api_server:app", "--host", "127.0.0.1", "--port", "8000", "--no-proxy-headers"]
