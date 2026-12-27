"""Regras de negócio: a terceira camada de validação (Encontro 2, bloco 2.1).

O esquema garante o formato; estas regras conferem se os valores fazem sentido juntos.
Uma nota com qualquer problema vai para revisão humana.
"""
from datetime import datetime

from src.esquemas import NotaFiscal

LIMITE_REVISAO = 5000.00     # acima deste valor, alguém confere mesmo que tudo pareça certo
TOLERANCIA = 0.05            # diferença aceitável entre o total e a soma dos itens (arredondamentos)


def conferir(nota: NotaFiscal) -> list[str]:
    """Devolve a lista de problemas encontrados; lista vazia = a nota pode seguir automaticamente."""
    problemas = []
    if not nota.emitente:
        problemas.append("emitente não encontrado")
    if nota.valor_total is None:
        problemas.append("total não encontrado")
    try:
        data = datetime.strptime(nota.data or "", "%d/%m/%Y")
        if data > datetime.now():
            problemas.append("data no futuro")
        if data.weekday() >= 5:              # 5 = sábado, 6 = domingo
            problemas.append("nota de fim de semana: revisar")
    except ValueError:
        problemas.append("data ausente ou inválida")
    valores = [i.valor for i in nota.itens if i.valor is not None]
    if nota.valor_total is not None and valores and abs(sum(valores) - nota.valor_total) > TOLERANCIA:
        problemas.append(f"total ({nota.valor_total:.2f}) diferente da soma dos itens ({sum(valores):.2f})")
    if nota.valor_total is not None and nota.valor_total > LIMITE_REVISAO:
        problemas.append("valor alto: revisar")
    return problemas


# ---------------------------------------------------------------------------
# Trabalho Orientado · regras para rótulos de fitoterápicos
# ---------------------------------------------------------------------------
import calendar  # noqa: E402
from datetime import date  # noqa: E402

from src.esquemas import RotuloFitoterapico  # noqa: E402

DIAS_ALERTA_VENCIMENTO = 30      # vence em até 30 dias: segue, mas com aviso


def fim_da_validade(validade: str | None) -> date | None:
    """Converte "MM/AAAA" (último dia do mês) ou "DD/MM/AAAA" em date. Devolve None se não der para ler."""
    if not validade:
        return None
    partes = validade.split("/")
    try:
        if len(partes) == 2:
            mes, ano = int(partes[0]), int(partes[1])
            return date(ano, mes, calendar.monthrange(ano, mes)[1])
        if len(partes) == 3:
            return date(int(partes[2]), int(partes[1]), int(partes[0]))
    except ValueError:
        return None
    return None


def conferir_rotulo(r: RotuloFitoterapico, hoje: date | None = None) -> tuple[list[str], list[str]]:
    """Devolve (problemas, avisos). Qualquer problema manda o rótulo para revisão humana; aviso só informa."""
    hoje = hoje or date.today()
    problemas, avisos = [], []
    for campo in ("nome_produto", "lote", "validade"):
        if campo in r.campos_ilegiveis:
            problemas.append(f"{campo.replace('_', ' ')} ilegível: pedir outra foto")
        elif not getattr(r, campo):
            problemas.append(f"{campo.replace('_', ' ')} não encontrado")
    if "composicao" in r.campos_ilegiveis:
        problemas.append("composição ilegível: pedir outra foto")
    elif not r.composicao:
        problemas.append("composição não encontrada")
    elif any(not a.quantidade for a in r.composicao):
        avisos.append("há ativo sem quantidade no rótulo")
    fim = fim_da_validade(r.validade)
    if r.validade and fim is None:
        problemas.append("validade em formato inválido")
    elif fim is not None:
        if fim < hoje:
            problemas.append(f"produto vencido (validade {r.validade})")
        elif (fim - hoje).days <= DIAS_ALERTA_VENCIMENTO:
            avisos.append(f"vence em {(fim - hoje).days} dias")
    return problemas, avisos
