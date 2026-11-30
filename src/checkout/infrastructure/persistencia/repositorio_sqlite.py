"""Repositório de pedidos em SQLite (ver ADR-0006, que substitui o ADR-0002).

Implementa a mesma porta ``RepositorioPedido`` do repositório em memória, então
trocar um pelo outro não exige mudar nenhum caso de uso. Valores monetários são
gravados em centavos inteiros, para não perder precisão no banco.
"""

from __future__ import annotations

import sqlite3
import threading
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from checkout.domain.dinheiro import Dinheiro
from checkout.domain.modelos import DescontoAplicado, ItemCarrinho, Pedido, ResultadoCotacao

ESQUEMA = """
CREATE TABLE IF NOT EXISTS pedidos (
    pedido_id TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    transacao_pagamento_id TEXT,
    criado_em TEXT NOT NULL,
    moeda TEXT NOT NULL,
    subtotal_centavos INTEGER NOT NULL,
    total_descontos_centavos INTEGER NOT NULL,
    frete_centavos INTEGER NOT NULL,
    total_centavos INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS itens_pedido (
    pedido_id TEXT NOT NULL REFERENCES pedidos(pedido_id) ON DELETE CASCADE,
    posicao INTEGER NOT NULL,
    sku TEXT NOT NULL,
    preco_unitario_centavos INTEGER NOT NULL,
    quantidade INTEGER NOT NULL,
    peso_kg TEXT NOT NULL,
    PRIMARY KEY (pedido_id, posicao)
);
CREATE TABLE IF NOT EXISTS descontos_pedido (
    pedido_id TEXT NOT NULL REFERENCES pedidos(pedido_id) ON DELETE CASCADE,
    posicao INTEGER NOT NULL,
    regra TEXT NOT NULL,
    valor_centavos INTEGER NOT NULL,
    PRIMARY KEY (pedido_id, posicao)
);
CREATE TABLE IF NOT EXISTS historico_status (
    pedido_id TEXT NOT NULL REFERENCES pedidos(pedido_id) ON DELETE CASCADE,
    posicao INTEGER NOT NULL,
    status TEXT NOT NULL,
    PRIMARY KEY (pedido_id, posicao)
);
"""

SALVAR_PEDIDO = """
INSERT INTO pedidos (
    pedido_id, status, transacao_pagamento_id, criado_em, moeda,
    subtotal_centavos, total_descontos_centavos, frete_centavos, total_centavos
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT(pedido_id) DO UPDATE SET
    status = excluded.status,
    transacao_pagamento_id = excluded.transacao_pagamento_id,
    subtotal_centavos = excluded.subtotal_centavos,
    total_descontos_centavos = excluded.total_descontos_centavos,
    frete_centavos = excluded.frete_centavos,
    total_centavos = excluded.total_centavos
"""

TABELAS_FILHAS = ("itens_pedido", "descontos_pedido", "historico_status")


class RepositorioPedidoSQLite:
    """Guarda os pedidos num arquivo SQLite e cria as tabelas na primeira vez.

    Cada ``salvar`` roda numa transação: ou o pedido inteiro é gravado (com
    itens, descontos e histórico), ou nada muda.
    """

    def __init__(self, caminho_banco: str | Path) -> None:
        # check_same_thread=False porque a API atende requisições em várias
        # threads; o lock garante que só uma usa a conexão por vez.
        self._conexao = sqlite3.connect(str(caminho_banco), check_same_thread=False)
        self._conexao.execute("PRAGMA foreign_keys = ON")
        self._lock = threading.Lock()
        with self._conexao:
            self._conexao.executescript(ESQUEMA)

    def salvar(self, pedido: Pedido) -> None:
        with self._lock, self._conexao:
            self._conexao.execute(SALVAR_PEDIDO, _linha_do_pedido(pedido))
            self._substituir_filhos(pedido)

    def buscar_por_id(self, pedido_id: str) -> Pedido | None:
        with self._lock:
            linha = self._conexao.execute(
                "SELECT * FROM pedidos WHERE pedido_id = ?", (pedido_id,)
            ).fetchone()
            return self._montar_pedido(linha) if linha is not None else None

    def listar_todos(self) -> list[Pedido]:
        with self._lock:
            linhas = self._conexao.execute("SELECT * FROM pedidos ORDER BY rowid").fetchall()
            return [self._montar_pedido(linha) for linha in linhas]

    def verificar_conexao(self) -> bool:
        """Usado pelo health check da API: confirma que o banco responde."""
        with self._lock:
            return self._conexao.execute("SELECT 1").fetchone() == (1,)

    def fechar(self) -> None:
        self._conexao.close()

    def _substituir_filhos(self, pedido: Pedido) -> None:
        for tabela in TABELAS_FILHAS:
            self._conexao.execute(f"DELETE FROM {tabela} WHERE pedido_id = ?", (pedido.pedido_id,))
        self._conexao.executemany(
            "INSERT INTO itens_pedido VALUES (?, ?, ?, ?, ?, ?)",
            [_linha_do_item(pedido.pedido_id, pos, item) for pos, item in enumerate(pedido.itens)],
        )
        self._conexao.executemany(
            "INSERT INTO descontos_pedido VALUES (?, ?, ?, ?)",
            [
                (pedido.pedido_id, pos, desconto.regra, desconto.valor.para_centavos())
                for pos, desconto in enumerate(pedido.cotacao.descontos)
            ],
        )
        self._conexao.executemany(
            "INSERT INTO historico_status VALUES (?, ?, ?)",
            [(pedido.pedido_id, pos, status) for pos, status in enumerate(pedido.historico_status)],
        )

    def _montar_pedido(self, linha: tuple) -> Pedido:
        pedido_id, status, transacao_id, criado_em, moeda, *totais = linha
        return Pedido(
            pedido_id=pedido_id,
            itens=self._carregar_itens(pedido_id, moeda),
            cotacao=self._carregar_cotacao(pedido_id, moeda, totais),
            status=status,
            historico_status=self._carregar_historico(pedido_id),
            transacao_pagamento_id=transacao_id,
            criado_em=datetime.fromisoformat(criado_em),
        )

    def _carregar_itens(self, pedido_id: str, moeda: str) -> tuple[ItemCarrinho, ...]:
        linhas = self._conexao.execute(
            "SELECT sku, preco_unitario_centavos, quantidade, peso_kg FROM itens_pedido "
            "WHERE pedido_id = ? ORDER BY posicao",
            (pedido_id,),
        ).fetchall()
        return tuple(
            ItemCarrinho(sku, Dinheiro.de_centavos(preco, moeda), quantidade, Decimal(peso))
            for sku, preco, quantidade, peso in linhas
        )

    def _carregar_cotacao(
        self, pedido_id: str, moeda: str, totais_centavos: list[int]
    ) -> ResultadoCotacao:
        subtotal, total_descontos, frete, total = (
            Dinheiro.de_centavos(centavos, moeda) for centavos in totais_centavos
        )
        linhas = self._conexao.execute(
            "SELECT regra, valor_centavos FROM descontos_pedido "
            "WHERE pedido_id = ? ORDER BY posicao",
            (pedido_id,),
        ).fetchall()
        descontos = tuple(
            DescontoAplicado(regra, Dinheiro.de_centavos(valor, moeda)) for regra, valor in linhas
        )
        return ResultadoCotacao(subtotal, descontos, total_descontos, frete, total)

    def _carregar_historico(self, pedido_id: str) -> list[str]:
        linhas = self._conexao.execute(
            "SELECT status FROM historico_status WHERE pedido_id = ? ORDER BY posicao",
            (pedido_id,),
        ).fetchall()
        return [status for (status,) in linhas]


def _linha_do_pedido(pedido: Pedido) -> tuple:
    cotacao = pedido.cotacao
    return (
        pedido.pedido_id,
        pedido.status,
        pedido.transacao_pagamento_id,
        pedido.criado_em.isoformat(),
        cotacao.total.moeda,
        cotacao.subtotal.para_centavos(),
        cotacao.total_descontos.para_centavos(),
        cotacao.frete.para_centavos(),
        cotacao.total.para_centavos(),
    )


def _linha_do_item(pedido_id: str, posicao: int, item: ItemCarrinho) -> tuple:
    return (
        pedido_id,
        posicao,
        item.sku,
        item.preco_unitario.para_centavos(),
        item.quantidade,
        str(item.peso_kg),
    )
