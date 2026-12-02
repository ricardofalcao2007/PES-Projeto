# ADR 002: Verificacao Hibrida (Estatica + Contratos)

* **Estado:** Aceite
* **Contexto:** Python permite erros subtis de tipos e invariantes em execucao.
* **Decisao:** Combinar `Ruff`, `Mypy --strict` e `Radon` (CC <= 10) com contratos `icontract` validados pelo `Pytest`.
* **Alternativas:** Apenas testes unitarios ou verificacao formal estatica completa (LiquidJava).
* **Consequencias:** Mensagens de erro deterministicas corrigiveis autonomamente por agentes de IA.
