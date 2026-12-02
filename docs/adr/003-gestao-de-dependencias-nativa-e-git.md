# ADR 003: Gestao de Dependencias Nativa e Git

* **Estado:** Aceite
* **Contexto:** Gestores externos como Poetry ou UV exigem instalacao adicional.
* **Decisao:** Usar exclusivamente ferramentas nativas Python (`venv`, `pip`, `pyproject.toml`, `requirements.lock`) e Git.
* **Consequencias:** Zero dependencias externas de bootstrapping em qualquer maquina com Python >= 3.11 e Git.
