"""Avaliação automatizada: roda o conjunto de teste (avaliacao/casos.json) e mede acerto, latência e custo.

Rode a partir da raiz (precisa da chave no .env):
    python avaliacao/avaliar.py                 # prompt v3, imagem de 1024 px
    python avaliacao/avaliar.py --prompt v2     # versão anterior
    python avaliacao/avaliar.py --prompt v1     # linha de base
    python avaliacao/avaliar.py --lado 512      # menos pixels, menos tokens
    python avaliacao/avaliar.py --sem-reserva --pausa 15   # só o PROVEDOR principal, para comparar modelos
Os resultados vão para avaliacao/resultados_<prompt>_<lado>_<provedor>.csv e a tabela aparece no terminal.

Critério de acerto por caso: nome do produto, lote e validade iguais ao gabarito (sem diferenciar maiúsculas
e espaços), número de ativos igual e decisão (segue ou revisão) igual. Campos com gabarito null só contam
se o modelo também devolveu null ou os marcou como ilegíveis. O caso "acerta" quando todos os campos conferem.
"""
import argparse
import csv
import json
import sys
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avaliacao.gerar_exemplos import PASTA, gerar  # noqa: E402
from src.rotulos import extrair_rotulo  # noqa: E402
from src.uso import custo  # noqa: E402

CAMPOS = ["nome_produto", "lote", "validade", "n_ativos", "decisao"]


def _norm(v):
    return None if v is None else " ".join(str(v).split()).casefold()


def comparar(esperado, resultado):
    """Devolve {campo: True/False} comparando o resultado com o gabarito do caso."""
    r = resultado.rotulo
    obtido = {"nome_produto": r.nome_produto, "lote": r.lote, "validade": r.validade,
              "n_ativos": len(r.composicao), "decisao": resultado.decisao}
    acertos = {}
    for campo in CAMPOS:
        esp = esperado.get(campo)
        if campo == "n_ativos":
            acertos[campo] = esp is None or obtido[campo] == esp
        elif esp is None and campo != "decisao":
            acertos[campo] = obtido[campo] is None or campo in r.campos_ilegiveis
        else:
            acertos[campo] = _norm(obtido[campo]) == _norm(esp)
    return acertos, obtido


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", default="v3", choices=["v1", "v2", "v3"])
    ap.add_argument("--lado", type=int, default=1024)
    ap.add_argument("--sem-reserva", action="store_true",
                    help="usa só o provedor principal: um erro dele não passa o caso para a reserva")
    ap.add_argument("--pausa", type=float, default=0, help="segundos de espera entre os casos (limite do plano gratuito)")
    args = ap.parse_args()

    from src import cliente
    if not cliente.ORDEM:
        sys.exit("Nenhuma chave encontrada no .env.")
    if args.sem_reserva:
        if cliente.ORDEM[0] != cliente.PROVEDOR:
            sys.exit(f"O provedor {cliente.PROVEDOR} não tem chave no .env.")
        cliente.ORDEM = cliente.ORDEM[:1]
    principal = cliente.ORDEM[0]
    print(f"Provedor principal: {principal}" + (" (sem reserva)" if args.sem_reserva else ""))

    dados = json.loads((RAIZ / "avaliacao" / "casos.json").read_text(encoding="utf-8"))
    hoje = datetime.strptime(dados["data_de_referencia"], "%d/%m/%Y").date()
    casos = gerar()
    linhas, soma = [], {c: 0 for c in CAMPOS}
    tok_in = tok_out = lat = usd = 0.0
    falhas_seguidas = 0
    for i, c in enumerate(casos):
        if i and args.pausa:
            time.sleep(args.pausa)
        try:
            res = extrair_rotulo([PASTA / f"{c['id']}.png"], versao_prompt=args.prompt, lado_max=args.lado,
                                 hoje=hoje, etiqueta=f"aval-{c['id']}", usar_cache=False)
        except Exception as erro:                       # resposta fora do formato ou API fora do ar: conta como erro
            linhas.append({"id": c["id"], "tipo": c["tipo"], "acertou": False, "erro": type(erro).__name__})
            print(f"{c['id']}: ERRO {type(erro).__name__}")
            falhas_seguidas += 1
            if args.sem_reserva and falhas_seguidas == 3:
                print("Três falhas seguidas do provedor: avaliação interrompida.")
                break
            continue
        falhas_seguidas = 0
        acertos, obtido = comparar(c["esperado"], res)
        for campo, ok in acertos.items():
            soma[campo] += ok
        r = res.resposta
        tok_in, tok_out, lat = tok_in + r.tok_entrada, tok_out + r.tok_saida, lat + r.latencia
        usd += custo(r.provedor, r.tok_entrada, r.tok_saida)
        linhas.append({"id": c["id"], "tipo": c["tipo"], "acertou": all(acertos.values()),
                       **{f"ok_{k}": v for k, v in acertos.items()}, **obtido,
                       "problemas": "; ".join(res.problemas), "tok_entrada": r.tok_entrada, "tok_saida": r.tok_saida,
                       "latencia_s": round(r.latencia, 2), "provedor": r.provedor, "modelo": r.modelo})
        print(f"{c['id']} ({c['tipo']}): {'OK' if all(acertos.values()) else 'falhou em ' + ', '.join(k for k, v in acertos.items() if not v)}")

    n = len(casos)
    resp = max(1, sum(1 for l in linhas if "erro" not in l))      # médias só dos casos respondidos
    certos = sum(1 for l in linhas if l.get("acertou"))
    print(f"\n## Resultado · prompt {args.prompt} · imagem {args.lado} px · {n} casos")
    print(f"Casos respondidos: {sum(1 for l in linhas if 'erro' not in l)}/{n}")
    print(f"Casos 100% corretos: {certos}/{n} ({certos / n:.0%})")
    for campo in CAMPOS:
        print(f"- {campo}: {soma[campo]}/{n}")
    print(f"Latência média: {lat / resp:.1f} s · tokens médios: {tok_in / resp:.0f} de entrada, {tok_out / resp:.0f} de saída")
    print(f"Custo total: US$ {usd:.5f} · por rótulo: US$ {usd / resp:.6f} · por 1.000 rótulos: US$ {usd / resp * 1000:.2f}")

    saida = RAIZ / "avaliacao" / f"resultados_{args.prompt}_{args.lado}_{principal}.csv"
    chaves = sorted({k for l in linhas for k in l}, key=lambda k: (k not in ("id", "tipo", "acertou"), k))
    with open(saida, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=chaves)
        w.writeheader()
        w.writerows(linhas)
    print(f"Detalhes em {saida}")


if __name__ == "__main__":
    main()
