"""Gera uma base 100% fictícia com erros plantados e gabarito, para medir se a auditoria acha o que deveria."""

from __future__ import annotations

import random
import sqlite3
from datetime import date, timedelta
from importlib.resources import files

HOJE = date(2026, 12, 15)
OPERADORAS = ("Operadora Alfa", "Operadora Beta", "Operadora Gama")

# código interno fictício, descrição, preço base em centavos, limite por dia, exige autorização
CATALOGO = (
    ("DIARIA-ENF", "Diária de enfermaria", 48_000, 1, 0),
    ("RX-TORAX", "Radiografia de tórax", 6_500, 2, 0),
    ("TC-CRANIO", "Tomografia de crânio", 38_000, 1, 1),
    ("RM-COLUNA", "Ressonância de coluna", 72_000, 1, 1),
    ("US-ABDOME", "Ultrassonografia de abdome", 14_000, 1, 0),
    ("HEMOGRAMA", "Hemograma completo", 1_800, 3, 0),
    ("DIPIRONA-AMP", "Dipirona, ampola", 350, 8, 0),
    ("CURATIVO", "Curativo simples", 2_200, 4, 0),
)
PACOTE = ("PCT-CIRURGIA", "Pacote de cirurgia eletiva", 520_000, 1, 1)
INCLUSOS = ("CURATIVO", "DIPIRONA-AMP")
ERROS = (
    "DUPLICIDADE",
    "FORA_DO_PERIODO",
    "SEM_REGISTRO",
    "NAO_COBRADO",
    "PRECO_ACIMA",
    "PRECO_ABAIXO",
    "INCLUSO_NO_PACOTE",
    "SEM_AUTORIZACAO",
    "ACIMA_DO_LIMITE",
    "FORA_DO_CONTRATO",
)


def criar_base(caminho: str = ":memory:") -> sqlite3.Connection:
    con = sqlite3.connect(caminho)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(files("conta_hospitalar").joinpath("esquema.sql").read_text(encoding="utf-8"))
    return con


def gerar(con: sqlite3.Connection, contas: int = 120, semente: int = 7) -> None:
    """Cria as contas; a cada três, duas saem com exatamente um erro plantado, em rodízio."""
    rng = random.Random(semente)
    precos: dict[tuple[str, str], int] = {}
    for n, operadora in enumerate(OPERADORAS):
        for codigo, descricao, base, limite, autoriza in (*CATALOGO, PACOTE):
            preco = base + base * n * 4 // 100
            precos[operadora, codigo] = preco
            con.execute(
                "INSERT INTO contrato_item VALUES (?,?,?,?,?,?)",
                (operadora, codigo, descricao, preco, limite, autoriza),
            )
        con.executemany("INSERT INTO pacote_item VALUES (?,?,?)", [(operadora, PACOTE[0], c) for c in INCLUSOS])

    plantados = 0
    for conta_id in range(1, contas + 1):
        erro = None
        if conta_id % 3:
            erro = ERROS[plantados % len(ERROS)]
            plantados += 1
        _gerar_conta(con, rng, precos, conta_id, erro)
    con.commit()


def _gerar_conta(con, rng: random.Random, precos: dict, conta_id: int, erro: str | None) -> None:
    operadora = rng.choice(OPERADORAS)
    alta = HOJE - timedelta(days=rng.randint(4, 40))
    dias = rng.randint(3, 6)
    internacao = alta - timedelta(days=dias - 1)
    etapa = rng.choice(("fechamento", "auditoria", "envio", "enviada"))
    desde = min(HOJE, alta + timedelta(days=rng.randint(0, 25)))
    con.execute(
        "INSERT INTO conta VALUES (?,?,?,?,?,?)",
        (conta_id, operadora, internacao.isoformat(), alta.isoformat(), etapa, desde.isoformat()),
    )

    def preco(codigo: str) -> int:
        return precos[operadora, codigo]

    def cobrar(codigo: str, dia: date, qtd: int, valor: int) -> None:
        con.execute(
            "INSERT INTO conta_item (conta_id, codigo, data, quantidade, preco_centavos) VALUES (?,?,?,?,?)",
            (conta_id, codigo, dia.isoformat(), qtd, valor),
        )

    def registrar(codigo: str, dia: date, qtd: int) -> None:
        con.execute(
            "INSERT INTO prontuario_evento (conta_id, codigo, data, quantidade) VALUES (?,?,?,?)",
            (conta_id, codigo, dia.isoformat(), qtd),
        )

    def autorizar(codigo: str) -> None:
        con.execute("INSERT OR IGNORE INTO autorizacao VALUES (?,?)", (conta_id, codigo))

    def certo(codigo: str, dia: date, qtd: int) -> None:
        cobrar(codigo, dia, qtd, preco(codigo))
        registrar(codigo, dia, qtd)

    for n in range(dias):
        dia = internacao + timedelta(days=n)
        certo("DIARIA-ENF", dia, 1)
        certo("HEMOGRAMA", dia, rng.randint(1, 2))
    com_pacote = erro == "INCLUSO_NO_PACOTE" or rng.random() < 0.3
    if com_pacote:
        autorizar(PACOTE[0])
        certo(PACOTE[0], internacao, 1)
        registrar("CURATIVO", internacao, 2)  # incluso: registrado e, corretamente, não cobrado
    else:
        certo("CURATIVO", internacao, 2)
    if rng.random() < 0.5:
        autorizar("TC-CRANIO")
        certo("TC-CRANIO", internacao, 1)

    # Os erros usam códigos que a parte correta da conta não usa: um erro plantado = um achado esperado.
    dia = internacao + timedelta(days=1)
    rx, us, rm = preco("RX-TORAX"), preco("US-ABDOME"), preco("RM-COLUNA")
    alvo, valor = "RX-TORAX", rx
    match erro:
        case None:
            return
        case "DUPLICIDADE":
            certo("RX-TORAX", dia, 1)
            cobrar("RX-TORAX", dia, 1, rx)
        case "FORA_DO_PERIODO":
            cobrar("RX-TORAX", alta + timedelta(days=2), 1, rx)
        case "SEM_REGISTRO":
            cobrar("RX-TORAX", dia, 2, rx)
            registrar("RX-TORAX", dia, 1)
        case "NAO_COBRADO":
            registrar("US-ABDOME", dia, 1)
            alvo, valor = "US-ABDOME", us
        case "PRECO_ACIMA" | "PRECO_ABAIXO":
            diferenca = us // 10
            cobrar("US-ABDOME", dia, 1, us + (diferenca if erro == "PRECO_ACIMA" else -diferenca))
            registrar("US-ABDOME", dia, 1)
            alvo, valor = "US-ABDOME", diferenca
        case "INCLUSO_NO_PACOTE":
            certo("DIPIRONA-AMP", dia, 4)
            alvo, valor = "DIPIRONA-AMP", 4 * preco("DIPIRONA-AMP")
        case "SEM_AUTORIZACAO":
            certo("RM-COLUNA", dia, 1)
            alvo, valor = "RM-COLUNA", rm
        case "ACIMA_DO_LIMITE":
            certo("RX-TORAX", dia, 3)
        case "FORA_DO_CONTRATO":
            cobrar("TAXA-AVULSA", dia, 1, 9_900)
            registrar("TAXA-AVULSA", dia, 1)
            alvo, valor = "TAXA-AVULSA", 9_900
    con.execute("INSERT INTO gabarito VALUES (?,?,?,?)", (conta_id, alvo, erro, valor))
