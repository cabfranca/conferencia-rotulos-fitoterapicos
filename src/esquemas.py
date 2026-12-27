"""Esquemas Pydantic: o contrato da resposta do modelo (Encontro 2, bloco 2.1).

Cada classe vira um JSON Schema com Classe.model_json_schema() e é enviada ao provedor.
Na volta, Classe.model_validate(...) confere os campos e os tipos.
Campos "X | None" permitem que o modelo diga "não encontrei" (null), em vez de inventar.
"""
import re

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator


# Nomes alternativos aceitos na leitura (validation_alias). Sem o JSON Schema (níveis 2 e 3 do cliente), o modelo
# às vezes escolhe outro nome de chave, como "items" ou "preco". Sem os aliases, o Pydantic ignoraria a chave
# desconhecida e a lista de itens viria vazia, sem nenhum erro. O nome principal continua sendo o primeiro.
class Item(BaseModel):
    model_config = ConfigDict(extra="forbid")   # chave desconhecida = erro de validação (nada some em silêncio)

    descricao: str = Field(description="descrição do produto, como aparece no cupom",
                           validation_alias=AliasChoices("descricao", "descrição", "produto", "nome"))
    valor: float | None = Field(description="valor total da linha do item em reais, número com ponto decimal",
                                validation_alias=AliasChoices("valor", "preco", "preço", "valor_item", "total"))


class NotaFiscal(BaseModel):
    # extra="forbid": se o modelo inventar uma chave (ex.: "itens_com_valor"), a validação falha e o cliente
    # devolve o erro ao modelo pedindo a correção (src/cliente.py), em vez de aceitar a nota sem itens.
    model_config = ConfigDict(extra="forbid")

    emitente: str | None = Field(description="nome do estabelecimento, como aparece no topo")
    data: str | None = Field(description="data da compra no formato DD/MM/AAAA, sem a hora")
    valor_total: float | None = Field(description="valor total em reais, número com ponto decimal")
    itens: list[Item] = Field(default_factory=list, description="todos os itens comprados, na ordem do cupom",
                              validation_alias=AliasChoices("itens", "items", "produtos"))

    @field_validator("data", mode="before")
    @classmethod
    def normalizar_data(cls, valor):
        """Aceita a data em formatos comuns e devolve sempre DD/MM/AAAA.

        Modelos às vezes devolvem a data com a hora ("06/01/2022 12:12:39"), no formato ISO ("2022-01-06")
        ou com outro separador ("06.01.2022"). O validador do Pydantic corrige o formato antes da validação;
        o conteúdo (se a data existe e faz sentido) continua sendo conferido em src/validacao.py.
        """
        if valor is None:
            return None
        texto = str(valor).strip()
        br = re.search(r"(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4})", texto)
        iso = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", texto)
        if iso:
            ano, mes, dia = iso.groups()
        elif br:
            dia, mes, ano = br.groups()
            if len(ano) == 2:
                ano = "20" + ano
        else:
            return None   # nada parecido com uma data (ex.: "data-nota-fiscal"): vira null e vai para revisão humana
        return f"{int(dia):02d}/{int(mes):02d}/{ano}"


# ---------------------------------------------------------------------------
# Trabalho Orientado · rótulos de produtos fitoterápicos
# ---------------------------------------------------------------------------

class Ativo(BaseModel):
    """Um princípio ativo do rótulo, com a quantidade como está escrita (ex.: "Passiflora incarnata", "300 mg")."""
    model_config = ConfigDict(extra="forbid")

    nome: str = Field(description="nome do princípio ativo ou do extrato, como está no rótulo",
                      validation_alias=AliasChoices("nome", "ativo", "principio_ativo", "substancia"))
    quantidade: str | None = Field(description="quantidade com a unidade, como está no rótulo (ex.: 300 mg)",
                                   validation_alias=AliasChoices("quantidade", "dose", "concentracao", "teor"))


class RotuloFitoterapico(BaseModel):
    """Campos lidos de um rótulo. Todos os campos são obrigatórios no JSON Schema (correção de 26/12: com
    valor padrão, o modelo podia omitir a composição e a validação completava com lista vazia).
     null = não aparece; a lista campos_ilegiveis diz o que estava lá mas não deu para ler."""
    model_config = ConfigDict(extra="forbid")

    nome_produto: str | None = Field(description="nome comercial do produto, como aparece no rótulo",
                                     validation_alias=AliasChoices("nome_produto", "produto", "nome"))
    composicao: list[Ativo] = Field(description="princípios ativos e quantidades, na ordem do rótulo; lista vazia só se o rótulo não tiver composição",
                                    validation_alias=AliasChoices("composicao", "composição", "ativos", "ingredientes"))
    lote: str | None = Field(description="código do lote, exatamente como escrito",
                             validation_alias=AliasChoices("lote", "numero_lote", "lot"))
    validade: str | None = Field(description="data de validade no formato MM/AAAA (ou DD/MM/AAAA se o rótulo tiver o dia)",
                                 validation_alias=AliasChoices("validade", "data_validade", "vencimento", "val"))
    campos_ilegiveis: list[str] = Field(
                                        description="campos que aparecem no rótulo mas não deu para ler: nome_produto, composicao, lote ou validade")

    @field_validator("validade", mode="before")
    @classmethod
    def normalizar_validade(cls, valor):
        """Aceita "03/2027", "3-2027", "2027-03", "15/03/2027" e devolve MM/AAAA ou DD/MM/AAAA. Texto sem data vira null."""
        if valor is None:
            return None
        texto = str(valor).strip()
        dma = re.search(r"\b(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4})\b", texto)
        iso = re.search(r"\b(\d{4})-(\d{1,2})(?:-(\d{1,2}))?\b", texto)
        ma = re.search(r"\b(\d{1,2})[/.\-](\d{2,4})\b", texto)
        if dma:
            d, m, a = dma.groups()
            a = "20" + a if len(a) == 2 else a
            return f"{int(d):02d}/{int(m):02d}/{a}"
        if iso:
            a, m, d = iso.groups()
            return f"{int(d):02d}/{int(m):02d}/{a}" if d else f"{int(m):02d}/{a}"
        if ma:
            m, a = ma.groups()
            a = "20" + a if len(a) == 2 else a
            return f"{int(m):02d}/{a}"
        return None
