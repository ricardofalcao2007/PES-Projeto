# pyharness — Harness de Praticas de Engenharia de Software

CLI em Python para automatizar a criacao, validacao da qualidade e execucao isolada de projetos de software para programadores e agentes de IA (Cursor, Claude Code, Codex, OpenCode, etc...).

## Requisitos e Instalacao

* Python >= 3.11
* Git
* Docker

```bash
git clone [https://github.com/ricardofalcao2007/PES-Projeto.git](https://github.com/ricardofalcao2007/PES-Projeto.git)
cd PES-Projeto
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"
pyharness --help
```

## Comandos Principais

* `pyharness init <nome> --target-dir /tmp` — Cria um novo projeto com venv, Git, contratos `icontract`, testes, `AGENTS.md`, `Dockerfile`, `Makefile` e CI/CD.
* `pyharness doctor` — Executa Ruff, Mypy (`--strict`), Radon (CC <= 10) e Pytest (`--cov`).
* `make sandbox-check` — Corre os testes dentro de um contentor Docker isolado (`--network none`) sem privilegios de root.
* `make profile` — Executa profiling de desempenho com `cProfile`.
