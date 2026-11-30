# ADR-0006: Persistência durável dos pedidos com SQLite

- **Status:** Aceito — **substitui o [ADR-0002](0002-armazenamento-em-memoria.md)**
- **Data:** 2026-11-30
- **Responsável:** Alex Leandro Soares Torres
- **PR que implementou:** [PR #15 — persistência em SQLite](https://github.com/CesarAugustoNeves/Motor_de_Checkout_e_Precificao/pull/15)

## Contexto

O [ADR-0002](0002-armazenamento-em-memoria.md) guardava os pedidos em memória para destravar o
desenvolvimento. Com a entidade `Pedido` estável (PR #5) e a API REST a caminho, essa decisão
passou a ser um problema: **um pedido pago some quando a aplicação reinicia**. Um motor de
checkout precisa manter o registro dos pedidos, dos valores cobrados e do histórico de status
para consulta, cancelamento, estorno e auditoria.

## Decisão

Implementar a porta `RepositorioPedido` com **SQLite**, usando o módulo `sqlite3` da biblioteca
padrão do Python, na classe `RepositorioPedidoSQLite`
(`src/checkout/infrastructure/persistencia/repositorio_sqlite.py`).

- **Esquema:** tabelas `pedidos`, `itens_pedido`, `descontos_pedido` e `historico_status`,
  criadas automaticamente na primeira conexão (`CREATE TABLE IF NOT EXISTS`).
- **Precisão monetária:** valores gravados em **centavos inteiros** (`Dinheiro.para_centavos`)
  e lidos com `Dinheiro.de_centavos`, mantendo a decisão do ADR-0005 (nada de `float`).
- **Atomicidade:** cada `salvar` roda numa transação; o pedido é gravado inteiro ou nada muda.
- **Histórico de status:** cada transição fica numa linha de `historico_status`, na ordem.

O `RepositorioPedidoEmMemoria` continua no projeto como dublê rápido nos testes. Como os dois
implementam a mesma porta, **nenhum caso de uso precisa mudar** para trocar um pelo outro.

## Alternativas consideradas

1. **Manter o armazenamento em memória (ADR-0002) (descartada):** perde todos os pedidos a cada
   reinício; inaceitável para pedidos já pagos.
2. **PostgreSQL (descartada):** mais robusto para muitos acessos simultâneos, mas exige um servidor
   separado, credenciais, driver externo e mais um contêiner para rodar o projeto. O volume de um
   motor de checkout acadêmico não justifica esse custo operacional.
3. **ORM, como SQLAlchemy (descartada):** reduziria o SQL escrito à mão, mas adiciona uma
   dependência e uma camada de abstração para apenas quatro tabelas simples.

## Consequências

### Positivas
- Os pedidos sobrevivem a reinícios da aplicação (testado em
  `test_pedidos_continuam_salvos_depois_de_reabrir_o_banco`).
- Nenhuma dependência nova: `sqlite3` já vem com o Python, e o banco é um único arquivo.
- Valores monetários voltam exatos do banco, sem erro de arredondamento.
- Os testes usam um banco temporário (`tmp_path` do pytest) e continuam rápidos.

### Negativas
- SQLite aceita **um escritor por vez**; com muitos pedidos simultâneos, as gravações entram em
  fila. O repositório usa um `threading.Lock` para compartilhar a conexão entre as threads da API.
- O arquivo do banco fica no disco do contêiner: na implantação com Docker é preciso montar um
  volume para não perder os dados ao recriar o contêiner.
- O SQL é escrito à mão: mudanças no `Pedido` exigem ajustar o esquema e o mapeamento.
