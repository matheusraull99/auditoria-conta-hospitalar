from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .gerador import HOJE, criar_base, gerar
from .regras import auditar
from .relatorio import medir, montar


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="conta-hospitalar", description="Demo: gera contas fictícias, audita e mede.")
    p.add_argument("--contas", type=int, default=120)
    p.add_argument("--semente", type=int, default=7)
    p.add_argument("--saida", type=Path, help="grava o relatório em Markdown neste arquivo")
    args = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    con = criar_base()
    gerar(con, args.contas, args.semente)
    achados = auditar(con)
    texto = montar(con, achados, HOJE)
    if args.saida:
        args.saida.write_text(texto, encoding="utf-8", newline="\n")
        print(f"Relatório em {args.saida}")
    else:
        print(texto)
    acertos, perdidos, falsos = medir(con, achados)
    print(f"Gabarito: {acertos} erros plantados encontrados, {perdidos} perdidos, {falsos} falsos alarmes.")
    return 0 if not perdidos and not falsos else 1


if __name__ == "__main__":
    raise SystemExit(main())
