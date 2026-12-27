"""Gera as imagens dos rótulos fictícios do conjunto de teste em dados/exemplos/rotulos/.

Rode a partir da raiz:  python avaliacao/gerar_exemplos.py
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from src.rotulos import gerar_rotulo  # noqa: E402

PASTA = RAIZ / "dados" / "exemplos" / "rotulos"


def gerar():
    casos = json.loads((RAIZ / "avaliacao" / "casos.json").read_text(encoding="utf-8"))["casos"]
    for i, c in enumerate(casos, 1):
        gerar_rotulo(c["nome"], c["ativos"], c["lote"], c["validade"], caminho=PASTA / f"{c['id']}.png",
                     borrar=c.get("borrar", 0), cortar_embaixo=c.get("cortar_embaixo", 0), girar=c.get("girar", 0),
                     esconder=c.get("esconder", ()), ordem_injecao=c.get("ordem_injecao"), semente=i)
    print(f"{len(casos)} rótulos gerados em {PASTA}")
    return casos


if __name__ == "__main__":
    gerar()
