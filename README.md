# pyharness — Harness de Práticas de Engenharia de Software

[![CI](https://github.com/ricardofalcao2007/PES-Projeto/actions/workflows/ci.yml/badge.svg)](https://github.com/ricardofalcao2007/PES-Projeto/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-%E2%89%A53.11-blue)
![Tipagem](https://img.shields.io/badge/mypy-strict-success)
![Commits](https://img.shields.io/badge/commits-conventional-informational)

CLI em Python que automatiza a **criação**, a **validação da qualidade** e a **execução isolada** de projetos de software, pensada para programadores e para **agentes de IA** (Cursor, Claude Code, Codex, OpenCode, etc.).

A ideia central: dar a um agente (ou a uma pessoa) um "harness" determinístico — um conjunto de comandos e regras que dizem, sem ambiguidade, se o código está correto — e um local seguro onde o executar.

---

## Índice

- [Porquê o pyharness?](#porquê-o-pyharness)
- [Funcionalidades](#funcionalidades)
- [Requisitos](#requisitos)
- [Instalação](#instalação)
- [Início rápido](#início-rápido)
- [Referência de comandos](#referência-de-comandos)
- [O que é gerado pelo `init`](#o-que-é-gerado-pelo-init)
- [Pipeline de qualidade](#pipeline-de-qualidade)
- [Utilização com agentes de IA](#utilização-com-agentes-de-ia)
- [Sandbox Docker](#sandbox-docker)
- [Alvos do Makefile](#alvos-do-makefile)
- [Integração contínua](#integração-contínua)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Desenvolvimento do próprio pyharness](#desenvolvimento-do-próprio-pyharness)
- [Benchmark](#benchmark)
- [Decisões de arquitetura](#decisões-de-arquitetura)
- [Limitações conhecidas](#limitações-conhecidas)
- [Contribuir](#contribuir)

---

## Porquê o pyharness?

Agentes de IA escrevem código depressa, mas sem *feedback* fiável tendem a introduzir erros subtis de tipos, complexidade excessiva ou regressões. Além disso, executam código recém-gerado diretamente na máquina do utilizador, o que levanta riscos de segurança.

O `pyharness` responde a estes dois problemas:

1. **Verificação híbrida** — análise estática (Ruff, Mypy `--strict`), métricas de complexidade (Radon) e *Design by Contract* (`icontract`) validado por testes (Pytest). As mensagens de erro são deterministas, o que permite a um agente corrigi-las de forma autónoma.
2. **Execução isolada** — os testes podem correr num contentor Docker sem rede e sem privilégios de `root`.
3. **Zero fricção de arranque** — usa apenas ferramentas nativas de Python (`venv`, `pip`, `pyproject.toml`) e Git.

## Funcionalidades

- **Scaffolding** de projetos Python prontos a usar (venv, Git, contratos, testes, Docker, Makefile, CI/CD).
- **`doctor`** — diagnóstico completo com saída legível ou em **JSON estruturado** para agentes.
- **`fix`** — formatação automática e sincronização do `requirements.lock`.
- **`commit`** — só cria o commit se o `doctor` passar e se a mensagem seguir *Conventional Commits*.
- **`sandbox`** — constrói a imagem Docker e corre comandos com `--network none`.
- **`profile`** — profiling determinístico com `cProfile`.
- **`adr`** — cria *Architecture Decision Records* numerados.
- **`AGENTS.md`** incluído em cada projeto, com regras operacionais para agentes.

## Requisitos

| Ferramenta | Versão | Notas |
| :--- | :--- | :--- |
| Python | >= 3.11 | Obrigatório |
| Git | qualquer recente | Obrigatório (`init`, `commit`) |
| Docker | qualquer recente | Opcional — só para `sandbox` / `make sandbox-check` |

Dependências de execução do `pyharness`: `typer`, `jinja2`, `rich`.

## Instalação

```bash
git clone https://github.com/ricardofalcao2007/PES-Projeto.git
cd PES-Projeto
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install --upgrade pip
pip install -e ".[dev]"
pyharness --help
```

O extra `[dev]` instala as ferramentas de qualidade usadas pelo `doctor` (Ruff, Mypy, Pytest, pytest-cov, pytest-benchmark, Radon, icontract e pre-commit).

## Início rápido

```bash
# 1. Criar um novo projeto
pyharness init meu-servico --target-dir /tmp

# 2. Entrar no projeto e ativar o ambiente
cd /tmp/meu-servico
source .venv/bin/activate

# 3. Validar a qualidade
pyharness doctor

# 4. Formatar, validar e fazer commit
pyharness fix
pyharness commit "feat: adicionar primeira funcionalidade"

# 5. Correr os testes numa sandbox isolada (requer Docker)
make sandbox-check
```

## Referência de comandos

| Comando | Descrição |
| :--- | :--- |
| `pyharness init <nome> [--target-dir DIR]` | Cria um novo projeto. Falha se a pasta já existir. |
| `pyharness doctor [--project-dir DIR] [--json]` | Corre Ruff, Mypy, Radon e Pytest. Devolve código de saída `1` se algum falhar. |
| `pyharness fix [--project-dir DIR]` | Executa `ruff format`, `ruff check --fix` e atualiza `requirements.lock`. |
| `pyharness commit "<mensagem>" [--project-dir DIR]` | Valida a mensagem, corre o `doctor` e, se passar, faz `git add -A` + `git commit`. |
| `pyharness sandbox [--project-dir DIR] [--cmd "pytest"]` | Constrói a imagem Docker e corre o comando com `--network none`. |
| `pyharness profile [--project-dir DIR]` | Corre `cProfile` sobre `tests/unit` e guarda `profile_report.txt`. |
| `pyharness adr "<título>" [--project-dir DIR]` | Cria `docs/adr/NNNN-titulo.md` a partir de um modelo. |

Quando `--project-dir` / `--target-dir` não é indicado, é usada a pasta atual.

### `init`

Copia o template base, gera `pyproject.toml`, um módulo de exemplo com contratos e testes, cria o `.venv`, instala `.[dev]`, gera o `requirements.lock` e faz o primeiro commit (`chore: inicializar projeto configurado via pyharness`) numa branch `main`.

### `doctor`

Executa, por ordem, e **pára à primeira falha**:

1. Ruff — `ruff check src tests`
2. Mypy — `mypy --strict src`
3. Radon — `radon cc src -n C` (reporta funções com complexidade ciclomática > 10)
4. Pytest — `pytest --cov=src`

Se existir um `.venv` na pasta do projeto, as ferramentas desse ambiente são usadas automaticamente.

### `commit`

A mensagem tem de seguir o padrão:

```
<tipo>(<escopo opcional>): <descrição>
```

Tipos aceites: `feat`, `fix`, `test`, `refactor`, `docs`, `chore`, `ci`, `build`.

```bash
pyharness commit "feat(api): adicionar endpoint de saúde"   # OK
pyharness commit "mensagem sem prefixo"                     # rejeitada
```

### `adr`

```bash
pyharness adr "Usar FastAPI"
# -> docs/adr/0001-usar-fastapi.md
```

## O que é gerado pelo `init`

```text
meu-servico/
├── .github/workflows/ci.yml      # CI/CD (lint, tipos, testes, build Docker)
├── .pre-commit-config.yaml       # hooks: ruff, ruff-format, higiene de ficheiros
├── .gitignore
├── AGENTS.md                     # regras operacionais para agentes de IA
├── Dockerfile                    # sandbox (python:3.12-slim, utilizador não-root)
├── Makefile                      # atalhos: check, test, sandbox-check, profile...
├── pyproject.toml                # Ruff (linha 100, C901 <= 10), dependências
├── requirements.lock             # versões fixadas (pip freeze)
├── src/app/
│   ├── __init__.py
│   └── core.py                   # exemplo com contratos icontract
└── tests/unit/
    ├── __init__.py
    └── test_core.py
```

O ficheiro `core.py` gerado demonstra *Design by Contract*:

```python
import icontract


@icontract.require(lambda b: b != 0, "O divisor não pode ser zero")
@icontract.ensure(lambda a, b, result: abs(result * b - a) < 1e-9)
def safe_divide(a: float, b: float) -> float:
    return a / b
```

## Pipeline de qualidade

| Camada | Ferramenta | O que garante |
| :--- | :--- | :--- |
| Estilo e *lint* | Ruff (`E`, `F`, `I`, `C90`, `B`) | Código consistente e sem erros comuns |
| Tipos | Mypy `--strict` | Anotações de tipos completas e coerentes |
| Complexidade | Radon (CC <= 10) | Funções pequenas e fáceis de rever |
| Contratos | `icontract` | Pré/pós-condições verificadas em execução |
| Testes | Pytest + pytest-cov | Comportamento correto e cobertura |

## Utilização com agentes de IA

O comando `doctor --json` devolve um relatório estruturado, ideal para ser lido por um agente:

```bash
pyharness doctor --json
```

```json
{
  "passed": false,
  "checks": [
    { "check": "Linter e Estilo (Ruff)", "passed": true, "output": "All checks passed!" },
    { "check": "Análise Estática de Tipos (Mypy)", "passed": false, "output": "src/app/core.py:3: error: ..." },
    { "check": "Complexidade Ciclomática (Radon)", "passed": true, "output": "" },
    { "check": "Testes e Cobertura (Pytest)", "passed": true, "output": "..." }
  ]
}
```

Cada projeto gerado inclui um `AGENTS.md` com o fluxo que o agente deve seguir:

1. Usar apenas o `.venv` do projeto ou a sandbox Docker — nunca instalar pacotes globalmente.
2. Correr `make check` antes de dar uma tarefa por concluída.
3. Manter a complexidade ciclomática abaixo de 10.
4. Definir pré e pós-condições (`icontract`) em funções críticas.
5. Escrever testes em `tests/unit/` e `tests/integration/`.
6. Fazer commits atómicos seguindo *Conventional Commits*.

## Sandbox Docker

O `Dockerfile` do template:

- parte de `python:3.12-slim`;
- cria o utilizador não-privilegiado `agentuser` (UID 1000);
- instala as dependências num ambiente virtual dentro do contentor, copiando primeiro `pyproject.toml` e `requirements.lock` para aproveitar a cache de *layers*;
- executa `pytest` por omissão.

```bash
pyharness sandbox                       # corre "pytest" sem rede
pyharness sandbox --cmd "pytest -q"     # comando personalizado
make sandbox-check                      # equivalente dentro de um projeto gerado
```

> A imagem é construída com a etiqueta `pyharness-sandbox:latest` (comando `pyharness sandbox`) ou `project-sandbox` (`make sandbox-build`). A execução usa sempre `--network none`.

## Alvos do Makefile

Disponíveis em cada projeto gerado:

| Alvo | Ação |
| :--- | :--- |
| `make setup` | Cria o venv, instala `.[dev]` e ativa o `pre-commit` |
| `make format` | `ruff format src tests` |
| `make lint` | `ruff check src tests` |
| `make typecheck` | `mypy --strict src` |
| `make complexity` | `radon cc src -a -nb` |
| `make test` | `pytest tests/unit tests/integration --cov=src` |
| `make profile` | Profiling com `cProfile`, guardado em `profile_report.txt` |
| `make check` | `lint` + `typecheck` + `complexity` + `test` |
| `make sandbox-build` | Constrói a imagem Docker |
| `make sandbox-check` | Corre `pytest` no contentor, sem rede |

> **Nota:** `make test` referencia `tests/integration`, pasta que o `init` ainda não cria. Crie-a (por exemplo com um `__init__.py`) antes de usar este alvo.

## Integração contínua

**Neste repositório** (`.github/workflows/ci.yml`): em cada *push* ou *pull request* para `main`, em Python 3.11 e 3.12, corre Ruff, Mypy `--strict`, Radon e Pytest com cobertura.

**Nos projetos gerados**: pipeline com dois jobs — `quality-and-tests` (Ruff, Mypy, Pytest em 3.11 e 3.12) e `build-container` (build da imagem Docker, depende do primeiro). É também acionado por *tags* `v*`.

## Estrutura do repositório

```text
PES-Projeto/
├── .github/workflows/ci.yml          # CI do próprio pyharness
├── docs/
│   ├── architecture.md               # visão técnica da arquitetura
│   └── adr/                          # decisões de arquitetura (001–003)
├── scripts/
│   └── benchmark_harness.py          # medição de tempos dos comandos
├── src/pyharness/
│   ├── cli.py                        # comandos Typer
│   └── templates/base/               # template copiado pelo `init`
├── tests/
│   └── test_cli.py                   # testes da CLI (subprocess simulado)
├── pyproject.toml
├── requirements.lock
└── README.md
```

## Desenvolvimento do próprio pyharness

```bash
pip install -e ".[dev]"

ruff check src tests
mypy --strict src
radon cc src -n C -s
pytest --cov=pyharness --cov-report=term-missing
```

Os testes em `tests/test_cli.py` usam `typer.testing.CliRunner` e `unittest.mock.patch` para simular `subprocess.run`, pelo que não precisam de Docker nem de rede. Cobrem `init`, `doctor` (incluindo `--json`), `fix`, `commit`, `sandbox`, `profile` e `adr`.

## Benchmark

O script `scripts/benchmark_harness.py` cria um projeto temporário e mede o tempo de cada operação, imprimindo uma tabela em Markdown:

```bash
python scripts/benchmark_harness.py
```

| Operação | O que mede |
| :--- | :--- |
| `pyharness init` | Scaffolding + venv + Git |
| `pyharness doctor` | Validação completa |
| `make profile` | Profiling de desempenho |
| `make sandbox-check` | Sandbox isolada (ignorada se o Docker não existir) |

Os valores dependem da máquina e da ligação à rede (a instalação de dependências no `init` domina o tempo).

## Decisões de arquitetura

As decisões principais estão documentadas em [`docs/adr/`](docs/adr):

| ADR | Decisão |
| :--- | :--- |
| [001](docs/adr/001-uso-de-contentores-docker-para-sandbox.md) | Docker como sandbox (em vez de VMs ou apenas `venv`) |
| [002](docs/adr/002-verificacao-hibrida-estatica-e-contratos.md) | Verificação híbrida: análise estática + contratos |
| [003](docs/adr/003-gestao-de-dependencias-nativa-e-git.md) | Ferramentas nativas (`venv`, `pip`) em vez de Poetry/UV |

A visão geral está em [`docs/architecture.md`](docs/architecture.md): um **plano de controlo** (a CLI) e um **plano de execução** (o template injetado em cada projeto).

## Limitações conhecidas

- Os contratos `icontract` só são verificados nos caminhos exercitados pelos testes.
- O isolamento requer Docker (ou Podman) ativo na máquina anfitriã.
- Focado exclusivamente no ecossistema Python (>= 3.11).
- O comando `doctor` pára à primeira verificação que falhar, em vez de reportar todas.

## Contribuir

1. Faça *fork* e crie uma branch a partir de `main`.
2. Garanta que `ruff`, `mypy --strict`, `radon` e `pytest` passam.
3. Use *Conventional Commits* (`feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `chore:`, `ci:`, `build:`).
4. Registe decisões relevantes com `pyharness adr "<título>"`.
5. Abra um *pull request* para `main`.

---

*Projeto desenvolvido no âmbito da unidade curricular de Práticas de Engenharia de Software.*
