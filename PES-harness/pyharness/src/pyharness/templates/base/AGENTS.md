# Regras Operacionais para Agentes de Desenvolvimento (Cursor, Claude Code, Codex, OpenCode)

## Ambiente e Execução
- Usa exclusivamente o ambiente virtual do projeto (`.venv/bin/python` e `.venv/bin/pytest`) ou a sandbox Docker (`make sandbox-check`).
- Nunca instales pacotes globalmente no sistema. Ao alterar dependências no `pyproject.toml`, atualiza `requirements.lock` com `.venv/bin/pip freeze > requirements.lock`.

## Fluxo Obrigatório Antes de Concluir Tarefas
1. Executa `make check` para validar formatação, linting, tipagem estrita, complexidade ciclomática e testes.
2. Mantém a complexidade ciclomática por função abaixo de 10 (`radon cc src -n C`).
3. Define pré-condições (`@icontract.require`) e pós-condições (`@icontract.ensure`) em funções críticas.
4. Escreve testes unitários em `tests/unit/` e testes de integração em `tests/integration/`.
5. Faz commits atómicos no Git seguindo Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`).
