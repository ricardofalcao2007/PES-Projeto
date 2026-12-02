# ADR 001: Uso de Contentores Docker para Sandbox

* **Estado:** Aceite
* **Contexto:** Agentes de IA executam codigo recem-gerado com risco de alterar ficheiros locais ou aceder indevidamente a rede.
* **Decisao:** Usar contentores Docker (`python:3.12-slim`) com utilizador nao-`root` (`agentuser`) e `--network none` via `make sandbox-check`.
* **Alternativas:** VMs (arranque lento e pesado) ou apenas `venv` (partilha sistema de ficheiros e rede do anfitriao).
* **Consequencias:** Arranque sub-segundo e paridade com o CI.
