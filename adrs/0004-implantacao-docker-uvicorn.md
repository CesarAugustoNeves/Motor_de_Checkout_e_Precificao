# ADR-0004: Implantação em Contêiner Docker com Uvicorn

- **Status:** Aceito
- **Data:** 2026-11-30
- **PR que implementou:** [PR #22 — Dockerfile, ADR-0004 e instruções de execução no README](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/22)

## Contexto

O Motor de Checkout e Precificação é uma API REST em Python/FastAPI que persiste pedidos em um arquivo local SQLite ([ADR-0006](0006-persistencia-sqlite.md)). Precisamos de uma forma reproduzível e simples de empacotar e executar o sistema em qualquer máquina (Windows, Linux ou macOS) sem depender da versão local de Python ou de configuração manual de ambiente.

## Decisão

Empacotar a aplicação em um contêiner **Docker** baseado em `python:3.12-slim` executando o servidor ASGI **Uvicorn** (`uvicorn checkout.api.main:app --host 0.0.0.0 --port 8000`) na porta `8000`, com volume montado em `/data` (`CHECKOUT_DB_PATH=/data/checkout.db`) para preservar o arquivo SQLite entre reinicializações do contêiner (`Dockerfile` e `.dockerignore` na raiz do repositório).

## Alternativas Consideradas

1. **Execução apenas manual com `venv` local (descartada como única opção):** Funciona para desenvolvimento rápido, mas depende da versão de Python e do sistema operacional de cada avaliador/integrante. Mantemos o `venv` como opção de desenvolvimento no `README.md`, complementado pelo Docker.
2. **Serverless / AWS Lambda (descartada):** Incompatível com a persistência local em arquivo SQLite ([ADR-0006](0006-persistencia-sqlite.md)) e adicionaria acoplamento a provedor de nuvem, cold starts e complexidade fora do escopo da disciplina.
3. **Kubernetes (descartada):** Overhead operacional desproporcional para um monolito modular com 1 contêiner.

## Consequências

### Positivas
- Ambiente 100% reproduzível em qualquer máquina com Docker instalado (`docker build` + `docker run`).
- Imagem enxuta (`python:3.12-slim` + `.dockerignore`) e persistência preservada via volume `/data`.
- Mantém a execução local simples via `uvicorn` para desenvolvimento e testes.

### Negativas
- Exige Docker instalado para quem optar pela execução em contêiner.
- Por usar SQLite em volume local, não suporta escalonamento horizontal com múltiplas réplicas simultâneas gravando no mesmo arquivo (trade-off já assumido em `docs/2-qualidade.md`).
