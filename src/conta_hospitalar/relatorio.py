"""Relatório em Markdown e medição contra o gabarito."""

from __future__ import annotations

import sqlite3
from collections import Counter
from datetime import date

from .operacao import alertas, funil
from .regras import PERDIDA, REGRAS, RISCO, Achado


def reais(centavos: int) -> str:
    inteiro, resto = divmod(abs(centavos), 100)
    return f"{'-' if centavos < 0 else ''}R$ {inteiro:,}".replace(",", ".") + f",{resto:02d}"


def medir(con: sqlite3.Connection, achados: list[Achado]) -> tuple[int, int, int]:
    """(acertos, perdidos, falsos alarmes), comparando conta + código + regra + valor."""
    esperado = Counter(con.execute("SELECT conta_id, codigo, regra, valor_centavos FROM gabarito"))
    obtido = Counter((a.conta_id, a.codigo, a.regra, a.valor_centavos) for a in achados)
    return (esperado & obtido).total(), (esperado - obtido).total(), (obtido - esperado).total()


def montar(con: sqlite3.Connection, achados: list[Achado], hoje: date, limite: int = 10) -> str:
    total = {n: sum(a.valor_centavos for a in achados if a.natureza == n) for n in (RISCO, PERDIDA)}
    contas = con.execute("SELECT COUNT(*) FROM conta").fetchone()[0]
    linhas = [
        f"# Auditoria de contas — {hoje:%d/%m/%Y}",
        "",
        f"{contas} contas lidas, {len({a.conta_id for a in achados})} com pelo menos um achado.",
        "",
        f"- **Risco de glosa:** {reais(total[RISCO])}",
        f"- **Receita não cobrada:** {reais(total[PERDIDA])}",
        "",
        "## Por regra",
        "",
        "| Regra | O que significa | Achados | Valor |",
        "|---|---|---:|---:|",
    ]
    for regra in REGRAS:
        seus = [a for a in achados if a.regra == regra.id]
        linhas.append(f"| `{regra.id}` | {regra.titulo} | {len(seus)} | {reais(sum(a.valor_centavos for a in seus))} |")
    linhas += [
        "",
        f"## {limite} maiores achados",
        "",
        "| Conta | Item | Regra | Valor | Motivo |",
        "|---:|---|---|---:|---|",
    ]
    linhas += [
        f"| {a.conta_id} | {a.codigo} | `{a.regra}` | {reais(a.valor_centavos)} | {a.motivo} |"
        for a in achados[:limite]
    ]
    linhas += ["", "## Funil", "", "| Etapa | Contas | Valor | Atrasadas |", "|---|---:|---:|---:|"]
    linhas += [f"| {e.nome} | {e.contas} | {reais(e.valor_centavos)} | {e.atrasadas} |" for e in funil(con, hoje)]
    parados = alertas(con, hoje)
    linhas += ["", f"## Contas paradas além do prazo ({len(parados)})", ""]
    linhas += [
        f"- Conta {a.conta_id}: {a.dias} dias em *{a.etapa}* (prazo {a.prazo}), {reais(a.valor_centavos)}"
        for a in parados[:limite]
    ]
    return "\n".join(linhas) + "\n"
