FROM python:3.12-slim

# Criar utilizador não-privilegiado para isolar a execução do agente
RUN useradd -m -u 1000 agentuser
WORKDIR /workspace
RUN chown agentuser:agentuser /workspace

# Criar ambiente virtual isolado dentro do contentor
RUN python3 -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copiar definições primeiro para aproveitar cache de layers (Copy-on-Write)
COPY --chown=agentuser:agentuser pyproject.toml requirements.lock* ./
RUN mkdir -p src/app && touch src/app/__init__.py && \
    pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -e ".[dev]"

# Copiar o restante código-fonte e testes
COPY --chown=agentuser:agentuser . .
RUN pip install --no-cache-dir --no-deps -e .

USER agentuser
CMD ["pytest"]
