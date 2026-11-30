# Registros de Decisão Arquitetural (ADRs)

Formato adotado (Capítulo 4): **Título, Status, Contexto, Decisão, Alternativas consideradas (com motivo do descarte), Consequências (positivas e negativas) e PR que implementou**.

> **Regra:** ADR aceito não se edita — substitui-se por um novo ADR com status `Substitui o ADR X`.

| ADR | Título | Tema Obrigatório | Status | Responsável |
| :--- | :--- | :--- | :--- | :--- |
| [0001](0001-monolito-modular.md) | Adoção de Monolito Modular | Estrutura geral | Aceito | Cesar |
| `0002` | Armazenamento inicial em memória | Dados (inicial) | Planejado *(será substituído pelo 0006)* | Integrante 3 |
| [0003](0003-arquitetura-hexagonal.md)| Organização interna em Arquitetura Hexagonal | Organização interna | Planejado | Integrante 2 |
| `0004` | Implantação com Docker e Uvicorn | Implantação | Planejado | Integrante 4 |
| [0005](0005-precisao-monetaria-decimal.md) | Precisão monetária com `Decimal` e Value Object `Dinheiro` | Decisão livre | Aceito | Cesar |
| `0006` | Persistência durável com SQLite | Dados (evolução) | Planejado *(substitui o ADR-0002)* | Integrante 3 |
