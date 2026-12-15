"""Visão da operação: funil por etapa e alerta de conta parada além do prazo."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date

# etapa -> dias corridos que a conta pode ficar nela
PRAZOS: dict[str, int] = {"fechamento": 3, "auditoria": 5, "envio": 2, "enviada": 30}


@dataclass(frozen=True)
class Etapa:
    nome: str
    contas: int
    valor_centavos: int
    atrasadas: int


@dataclass(frozen=True)
class Alerta:
    conta_id: int
    etapa: str
    dias: int
    prazo: int
    valor_centavos: int


_BASE = """
SELECT c.id, c.etapa, CAST(julianday(?) - julianday(c.etapa_desde) AS INTEGER) AS dias,
       COALESCE((SELECT SUM(quantidade * preco_centavos) FROM conta_item WHERE conta_id = c.id), 0) AS valor
FROM conta c ORDER BY c.id
"""


def alertas(con: sqlite3.Connection, hoje: date) -> list[Alerta]:
    """Contas paradas além do prazo, com o maior valor primeiro."""
    achados = [
        Alerta(conta, etapa, dias, PRAZOS[etapa], valor)
        for conta, etapa, dias, valor in con.execute(_BASE, (hoje.isoformat(),))
        if dias > PRAZOS[etapa]
    ]
    return sorted(achados, key=lambda a: (-a.valor_centavos, a.conta_id))


def funil(con: sqlite3.Connection, hoje: date) -> list[Etapa]:
    linhas = con.execute(_BASE, (hoje.isoformat(),)).fetchall()
    return [
        Etapa(
            nome,
            sum(1 for x in linhas if x[1] == nome),
            sum(x[3] for x in linhas if x[1] == nome),
            sum(1 for x in linhas if x[1] == nome and x[2] > prazo),
        )
        for nome, prazo in PRAZOS.items()
    ]
