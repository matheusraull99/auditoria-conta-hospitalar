"""As dez regras de auditoria. Cada uma é uma consulta SQL que devolve conta, código, data, valor e motivo."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

RISCO = "risco_de_glosa"
PERDIDA = "receita_perdida"


@dataclass(frozen=True)
class Regra:
    id: str
    natureza: str
    titulo: str
    sql: str


@dataclass(frozen=True)
class Achado:
    regra: str
    natureza: str
    conta_id: int
    codigo: str
    data: str
    valor_centavos: int
    motivo: str


REGRAS: tuple[Regra, ...] = (
    Regra(
        "DUPLICIDADE",
        RISCO,
        "Mesma cobrança lançada mais de uma vez",
        """SELECT conta_id, codigo, data, quantidade * preco_centavos,
                  'linha idêntica repetida (' || repeticao || 'ª vez) no mesmo dia'
           FROM item_numerado WHERE repeticao > 1""",
    ),
    Regra(
        "FORA_DO_PERIODO",
        RISCO,
        "Data fora da internação",
        """SELECT conta_id, codigo, data, quantidade * preco_centavos,
                  'cobrado em ' || data || ', internação de ' || internacao || ' a ' || alta
           FROM item_numerado WHERE repeticao = 1 AND data NOT BETWEEN internacao AND alta""",
    ),
    Regra(
        "SEM_REGISTRO",
        RISCO,
        "Cobrado sem registro correspondente no prontuário",
        """SELECT b.conta_id, b.codigo, b.data,
                  (b.quantidade - COALESCE(r.quantidade, 0)) * b.preco_centavos,
                  'cobrado ' || b.quantidade || ', prontuário registra ' || COALESCE(r.quantidade, 0)
           FROM cobrado_dia b
           LEFT JOIN registrado_dia r USING (conta_id, codigo, data)
           WHERE b.quantidade > COALESCE(r.quantidade, 0)""",
    ),
    Regra(
        "NAO_COBRADO",
        PERDIDA,
        "Registrado no prontuário e ausente da conta",
        """SELECT r.conta_id, r.codigo, r.data,
                  (r.quantidade - COALESCE(b.quantidade, 0)) * k.preco_centavos,
                  'prontuário registra ' || r.quantidade || ', cobrado ' || COALESCE(b.quantidade, 0)
           FROM registrado_dia r
           JOIN conta c ON c.id = r.conta_id
           JOIN contrato_item k ON k.operadora = c.operadora AND k.codigo = r.codigo
           LEFT JOIN cobrado_dia b USING (conta_id, codigo, data)
           LEFT JOIN coberto_por_pacote p ON p.conta_id = r.conta_id AND p.codigo = r.codigo
           WHERE r.quantidade > COALESCE(b.quantidade, 0) AND p.codigo IS NULL""",
    ),
    Regra(
        "PRECO_ACIMA",
        RISCO,
        "Preço acima do contratado",
        """SELECT v.conta_id, v.codigo, v.data, v.quantidade * (v.preco_centavos - k.preco_centavos),
                  printf('cobrado R$ %.2f, contrato R$ %.2f', v.preco_centavos / 100.0, k.preco_centavos / 100.0)
           FROM item_valido v JOIN contrato_item k USING (operadora, codigo)
           WHERE v.preco_centavos > k.preco_centavos""",
    ),
    Regra(
        "PRECO_ABAIXO",
        PERDIDA,
        "Preço abaixo do contratado",
        """SELECT v.conta_id, v.codigo, v.data, v.quantidade * (k.preco_centavos - v.preco_centavos),
                  printf('cobrado R$ %.2f, contrato R$ %.2f', v.preco_centavos / 100.0, k.preco_centavos / 100.0)
           FROM item_valido v JOIN contrato_item k USING (operadora, codigo)
           WHERE v.preco_centavos < k.preco_centavos""",
    ),
    Regra(
        "INCLUSO_NO_PACOTE",
        RISCO,
        "Item já pago dentro do pacote",
        """SELECT v.conta_id, v.codigo, v.data, v.quantidade * v.preco_centavos,
                  'incluso no pacote ' || p.codigo_pacote
           FROM item_valido v JOIN coberto_por_pacote p USING (conta_id, codigo)""",
    ),
    Regra(
        "SEM_AUTORIZACAO",
        RISCO,
        "Procedimento exige autorização prévia e não há registro dela",
        """SELECT v.conta_id, v.codigo, v.data, v.quantidade * v.preco_centavos,
                  'contrato exige autorização prévia para ' || k.descricao
           FROM item_valido v
           JOIN contrato_item k USING (operadora, codigo)
           LEFT JOIN autorizacao a USING (conta_id, codigo)
           WHERE k.exige_autorizacao = 1 AND a.codigo IS NULL""",
    ),
    Regra(
        "ACIMA_DO_LIMITE",
        RISCO,
        "Quantidade diária acima do limite contratual",
        """SELECT b.conta_id, b.codigo, b.data, (b.quantidade - k.limite_dia) * b.preco_centavos,
                  'cobrado ' || b.quantidade || ' no dia, limite ' || k.limite_dia
           FROM cobrado_dia b JOIN contrato_item k USING (operadora, codigo)
           WHERE k.limite_dia IS NOT NULL AND b.quantidade > k.limite_dia""",
    ),
    Regra(
        "FORA_DO_CONTRATO",
        RISCO,
        "Código que não existe no contrato da operadora",
        """SELECT v.conta_id, v.codigo, v.data, v.quantidade * v.preco_centavos,
                  'código sem preço negociado com ' || v.operadora
           FROM item_valido v LEFT JOIN contrato_item k USING (operadora, codigo)
           WHERE k.codigo IS NULL""",
    ),
)


def auditar(con: sqlite3.Connection, conta_id: int | None = None) -> list[Achado]:
    """Roda todas as regras e devolve os achados do maior valor para o menor."""
    achados = [
        Achado(regra.id, regra.natureza, *linha)
        for regra in REGRAS
        for linha in con.execute(regra.sql)
        if conta_id is None or linha[0] == conta_id
    ]
    return sorted(achados, key=lambda a: (-a.valor_centavos, a.conta_id, a.regra, a.codigo, a.data))
