## O que muda
<!-- Descreva de forma objetiva o que este PR adiciona, altera ou remove. -->

## Por quê
<!-- Explique o motivo da mudança e, quando aplicável, o problema ou code smell resolvido. -->

## Arquitetura / Padrões / ADRs relacionados
<!-- Ex: Aplica Strategy no cálculo de frete (ver ADR-0003). Se não aplicável, escreva N/A. -->
- ADR:
- Padrão GoF / SOLID / Transversal:

## Como testar
<!-- Comandos ou passos para quem for revisar validar a mudança. -->
```bash
ruff check .
ruff format --check .
pytest
```

## Checklist antes de pedir revisão
- [ ] `ruff check .` passa sem erros
- [ ] `ruff format --check .` passa sem erros
- [ ] `pytest` passa sem erros
- [ ] Branch atualizada com `main` e PR focado em uma única mudança
