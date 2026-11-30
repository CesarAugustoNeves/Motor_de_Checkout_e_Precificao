# Motor de Checkout e Precificação

API REST em Python (**FastAPI**) para cálculo de precificação (descontos em cadeia, cupons, teto máximo e frete por modalidade) e orquestração de checkout com máquina de estados, persistência em **SQLite**, resiliência e observabilidade.

Projeto desenvolvido para a disciplina de **Arquitetura de Software**.

## Integrantes

- Alex Leandro Soares Torres 21937693
- Cesar Augusto Neves 24004118
- Enryco Sucoski Martins 24005483
- Vitor Eugênio Castelano Silva 24005464

## Como instalar e rodar

### Pré-requisitos
- Python 3.11+ (ou Docker)

### Instalação e execução local

```bash
python -m venv .venv
```

No Windows (PowerShell):
```powershell
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn checkout.api.main:app --reload
```

No Linux/macOS:
```bash
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn checkout.api.main:app --reload
```

Após subir o servidor:
- Documentação interativa (Swagger UI): `http://localhost:8000/docs`
- Health check: `GET http://localhost:8000/health`

### Execução com Docker

```bash
docker build -t motor-checkout .
docker run -p 8000:8000 -v checkout_data:/data motor-checkout
```

### Qualidade de código e testes

```bash
ruff check .
ruff format --check .
pytest
```

## Mapa da documentação

- [1. Contexto](docs/1-contexto.md)
- [2. Atributos de Qualidade](docs/2-qualidade.md)
- [3. Arquitetura](docs/3-arquitetura.md)
- [4. SOLID](docs/4-solid.md)
- [5. Clean Code](docs/5-clean-code.md)
- [6. Padrões GoF](docs/6-gof.md)
- [7. Padrão Transversal](docs/7-transversal.md)
- [8. Conclusão](docs/8-conclusao.md)
- [ADRs](adrs/)
- [Diagramas](diagrams/)
