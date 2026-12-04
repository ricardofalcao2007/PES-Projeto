# Arquitetura Tecnica da pyharness

## 1. Visao Geral
* **Plano de Controlo (`pyharness` CLI):** comandos `init` (scaffolding deterministico), `doctor` (orquestracao de qualidade), `fix`, `commit`, `sandbox`, `profile` e `adr`.
* **Plano de Execucao (Template Base):** ficheiros `AGENTS.md`, `Dockerfile`, `Makefile`, `pyproject.toml` e workflows CI injetados em cada novo projeto.

## 2. Estrategia de Verificacao Hibrida
1. **Analise Sintatica e Estatica (`Ruff` + `Mypy --strict`):** deteta erros de tipos e estilo antes da execucao.
2. **Complexidade Estrutural (`Radon`):** impoe complexidade ciclomatica <= 10 por funcao.
3. **Design by Contract (`icontract`) + Testes (`Pytest`):** valida pre-condicoes (`@icontract.require`) e pos-condicoes (`@icontract.ensure`) em tempo de execucao.

## 3. Isolamento em Sandbox
O `Dockerfile` usa `python:3.12-slim` com utilizador nao-`root` (`agentuser`). O alvo `make sandbox-check` corre os testes com `--network none`, utilizando namespaces Linux, cgroups e OverlayFS.

## 4. Limitacoes Conhecidas
* Contratos `icontract` verificados apenas nos caminhos exercitados pelos testes.
* Isolamento em contentor requer Docker ou Podman ativo no sistema anfitriao.
* Focado exclusivamente no ecossistema Python (>= 3.11).

## 5. Entrega Contínua (CD)
O pyharness gera projetos genéricos, sem um destino de deployment conhecido. O pipeline
gerado valida a qualidade e constrói a imagem Docker em cada push, o que garante que
o artefacto é sempre construível. Não inclui publicação em registos nem deploy, porque
isso depende do contexto de cada projeto (cloud, registo, credenciais). O workflow
já reage a tags `v*`, pelo que pode ser estendido com um job de publicação.