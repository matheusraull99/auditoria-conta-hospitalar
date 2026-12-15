from datetime import date

import pytest

from conta_hospitalar.cli import main
from conta_hospitalar.gerador import ERROS, criar_base, gerar
from conta_hospitalar.operacao import alertas, funil
from conta_hospitalar.regras import PERDIDA, REGRAS, auditar
from conta_hospitalar.relatorio import medir, reais


@pytest.fixture
def con():
    """Uma conta limpa: raio-x de R$ 65,00 (limite 2/dia) e ressonância de R$ 720,00 (exige autorização)."""
    c = criar_base()
    c.execute("INSERT INTO contrato_item VALUES ('Op','RX','Raio-x',6500,2,0)")
    c.execute("INSERT INTO contrato_item VALUES ('Op','RM','Ressonância',72000,1,1)")
    c.execute("INSERT INTO contrato_item VALUES ('Op','PCT','Pacote',500000,1,0)")
    c.execute("INSERT INTO pacote_item VALUES ('Op','PCT','RX')")
    c.execute("INSERT INTO conta VALUES (1,'Op','2026-12-01','2026-12-05','auditoria','2026-12-06')")
    return c


def cobrar(con, codigo="RX", data="2026-12-02", qtd=1, preco=6500):
    con.execute(
        "INSERT INTO conta_item (conta_id,codigo,data,quantidade,preco_centavos) VALUES (1,?,?,?,?)",
        (codigo, data, qtd, preco),
    )


def registrar(con, codigo="RX", data="2026-12-02", qtd=1):
    con.execute("INSERT INTO prontuario_evento (conta_id,codigo,data,quantidade) VALUES (1,?,?,?)", (codigo, data, qtd))


def resumo(con):
    return [(a.regra, a.valor_centavos) for a in auditar(con)]


def test_conta_correta_nao_gera_achado(con):
    cobrar(con)
    registrar(con)
    assert resumo(con) == []


def test_duplicidade_nao_vira_tambem_falta_de_registro(con):
    cobrar(con)
    cobrar(con)
    registrar(con)
    assert resumo(con) == [("DUPLICIDADE", 6500)]


def test_terceira_repeticao_tambem_conta(con):
    for _ in range(3):
        cobrar(con)
    registrar(con)
    assert resumo(con) == [("DUPLICIDADE", 6500), ("DUPLICIDADE", 6500)]


@pytest.mark.parametrize("dia", ["2026-11-30", "2026-12-06"])
def test_fora_do_periodo(con, dia):
    cobrar(con, data=dia)
    assert resumo(con) == [("FORA_DO_PERIODO", 6500)]


@pytest.mark.parametrize("dia", ["2026-12-01", "2026-12-05"])
def test_dia_da_internacao_e_da_alta_valem(con, dia):
    cobrar(con, data=dia)
    registrar(con, data=dia)
    assert resumo(con) == []


def test_sem_registro_cobra_so_a_diferenca(con):
    cobrar(con, qtd=2)
    registrar(con, qtd=1)
    assert resumo(con) == [("SEM_REGISTRO", 6500)]


def test_registro_em_outro_dia_nao_justifica(con):
    cobrar(con, data="2026-12-02")
    registrar(con, data="2026-12-03")
    assert sorted(resumo(con)) == [("NAO_COBRADO", 6500), ("SEM_REGISTRO", 6500)]


def test_quantidade_dividida_em_linhas_diferentes_e_somada(con):
    cobrar(con, qtd=2)
    registrar(con, qtd=1)
    registrar(con, qtd=1)
    assert resumo(con) == []


def test_nao_cobrado_e_receita_perdida(con):
    registrar(con)
    (achado,) = auditar(con)
    assert (achado.regra, achado.natureza, achado.valor_centavos) == ("NAO_COBRADO", PERDIDA, 6500)


def test_preco_acima_e_abaixo(con):
    cobrar(con, data="2026-12-02", preco=7000)
    cobrar(con, data="2026-12-03", preco=6000)
    registrar(con, data="2026-12-02")
    registrar(con, data="2026-12-03")
    assert sorted(resumo(con)) == [("PRECO_ABAIXO", 500), ("PRECO_ACIMA", 500)]


def test_item_incluso_no_pacote(con):
    cobrar(con, codigo="PCT", preco=500000)
    registrar(con, codigo="PCT")
    cobrar(con)
    registrar(con)
    assert resumo(con) == [("INCLUSO_NO_PACOTE", 6500)]


def test_incluso_no_pacote_e_nao_cobrado_esta_certo(con):
    cobrar(con, codigo="PCT", preco=500000)
    registrar(con, codigo="PCT")
    registrar(con)
    assert resumo(con) == []


def test_autorizacao(con):
    cobrar(con, codigo="RM", preco=72000)
    registrar(con, codigo="RM")
    assert resumo(con) == [("SEM_AUTORIZACAO", 72000)]
    con.execute("INSERT INTO autorizacao VALUES (1,'RM')")
    assert resumo(con) == []


def test_limite_diario(con):
    cobrar(con, qtd=3)
    registrar(con, qtd=3)
    assert resumo(con) == [("ACIMA_DO_LIMITE", 6500)]


def test_codigo_fora_do_contrato(con):
    cobrar(con, codigo="XPTO", preco=100)
    registrar(con, codigo="XPTO")
    assert resumo(con) == [("FORA_DO_CONTRATO", 100)]


def test_filtra_por_conta(con):
    registrar(con)
    assert len(auditar(con, 1)) == 1
    assert auditar(con, 2) == []


@pytest.mark.parametrize("semente", range(10))
def test_gabarito_sem_perda_e_sem_falso_alarme(semente):
    base = criar_base()
    gerar(base, 150, semente)
    assert medir(base, auditar(base)) == (100, 0, 0)


def test_gerador_planta_todas_as_regras():
    base = criar_base()
    gerar(base)
    assert {r for (r,) in base.execute("SELECT DISTINCT regra FROM gabarito")} == set(ERROS) == {r.id for r in REGRAS}


def test_medicao_acusa_perda_e_falso_alarme():
    base = criar_base()
    gerar(base)
    achados = auditar(base)
    assert medir(base, achados[1:])[1] == 1
    assert medir(base, [*achados, achados[0]])[2] == 1


def test_alerta_so_depois_do_prazo(con):
    assert alertas(con, date(2026, 12, 11)) == []  # 5 dias: no limite
    (alerta,) = alertas(con, date(2026, 12, 12))
    assert (alerta.dias, alerta.prazo) == (6, 5)


def test_funil_soma_valor_e_atrasadas(con):
    cobrar(con, qtd=2)
    etapa = next(e for e in funil(con, date(2026, 12, 12)) if e.nome == "auditoria")
    assert (etapa.contas, etapa.valor_centavos, etapa.atrasadas) == (1, 13000, 1)


@pytest.mark.parametrize(("valor", "texto"), [(0, "R$ 0,00"), (5, "R$ 0,05"), (123456789, "R$ 1.234.567,89")])
def test_reais(valor, texto):
    assert reais(valor) == texto


def test_cli_grava_relatorio(tmp_path, capsys):
    destino = tmp_path / "r.md"
    assert main(["--contas", "30", "--saida", str(destino)]) == 0
    assert "Risco de glosa" in destino.read_text(encoding="utf-8")
    assert "0 perdidos, 0 falsos alarmes" in capsys.readouterr().out
