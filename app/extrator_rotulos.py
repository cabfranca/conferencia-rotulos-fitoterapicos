"""Trabalho Orientado · Conferência de rótulos de fitoterápicos (interface em Gradio).

A interface só orquestra: a extração está em src/rotulos.py (que usa cliente, esquemas e validação).

Como rodar, a partir da pasta raiz do projeto:
    python avaliacao/gerar_exemplos.py      # uma vez, para criar os rótulos de exemplo
    python app/extrator_rotulos.py
e abra o endereço que aparecer no terminal (normalmente http://127.0.0.1:7860).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import gradio as gr  # noqa: E402
from PIL import Image  # noqa: E402
from pydantic import ValidationError  # noqa: E402

from src.contexto import eh_imagem, eh_pdf  # noqa: E402
from src.documentos import preparar_pdf  # noqa: E402
from src.rotulos import extrair_rotulo  # noqa: E402
from src.uso import custo  # noqa: E402

EXEMPLOS = Path(__file__).resolve().parents[1] / "dados" / "exemplos" / "rotulos"


def conferir(arquivo, lado_max, versao):
    """Recebe o caminho do arquivo e devolve as 4 saídas da tela: imagem enviada, decisão, JSON e consumo."""
    lado_max = int(lado_max)
    if not arquivo:
        raise gr.Error("Envie a foto de um rótulo (ou o PDF da ficha) antes de clicar em Conferir.", title="Erro")
    texto = ""
    if eh_pdf(arquivo):
        texto, imagens = preparar_pdf(arquivo, max_paginas=2)
    elif eh_imagem(arquivo):
        imagens = [arquivo]
    else:
        raise gr.Error("Formato não suportado. Use PNG, JPG, WEBP ou PDF.", title="Erro")
    vista = None
    if imagens:
        vista = Image.open(imagens[0]).convert("RGB")
        vista.thumbnail((lado_max, lado_max))
    try:
        res = extrair_rotulo(imagens, texto_extra=texto, versao_prompt=versao, lado_max=lado_max, etiqueta="app")
    except ValidationError:
        raise gr.Error("O modelo respondeu fora do formato esperado. Tente de novo ou envie outra foto.", title="Erro")
    except RuntimeError as erro:
        raise gr.Error(f"Não foi possível falar com o modelo agora. {erro}", title="Erro")

    if res.problemas:
        decisao = "### ⚠ Revisão humana\n" + "\n".join(f"- {p}" for p in res.problemas)
        gr.Warning("Este rótulo precisa de revisão humana.", title="Atenção")
    else:
        decisao = "### ✔ Rótulo conferido\nNome, composição, lote e validade encontrados, e dentro da validade."
    if res.avisos:
        decisao += "\n\n**Avisos:** " + "; ".join(res.avisos)
    r = res.resposta
    lado = f"{vista.width} x {vista.height} px" if vista else "só texto"
    consumo = (f"**{r.provedor}** · `{r.modelo}` · prompt {versao} · imagem enviada: {lado}  \n"
               f"{r.tok_entrada} tokens de entrada · {r.tok_saida} de saída · {r.latencia:.1f} s · "
               f"US$ {custo(r.provedor, r.tok_entrada, r.tok_saida):.5f}" + (" · resposta do cache" if r.do_cache else ""))
    return vista, decisao, res.rotulo.model_dump(), consumo


with gr.Blocks(title="Conferência de rótulos de fitoterápicos") as demo:
    gr.Markdown("# Conferência de rótulos de fitoterápicos\n"
                "Envie a foto do rótulo. O sistema lê nome, composição, lote e validade e diz se o rótulo segue "
                "ou vai para revisão humana. **Não dá orientação de uso.** Não envie fotos com dados pessoais.")
    with gr.Row():
        with gr.Column(scale=1):
            arquivo = gr.File(label="Rótulo (imagem ou PDF da ficha)", file_types=["image", ".pdf"], type="filepath")
            lado_max = gr.Radio([512, 768, 1024], value=1024, label="Lado maior da imagem enviada (px)")
            versao = gr.Radio(["v1", "v2", "v3"], value="v3", label="Versão do prompt")
            botao = gr.Button("Conferir rótulo", variant="primary")
            if EXEMPLOS.exists():
                gr.Examples([[str(p)] for p in sorted(EXEMPLOS.glob("*.png"))[:6]], inputs=[arquivo],
                            label="Exemplos (rótulos fictícios)")
        with gr.Column(scale=1):
            vista = gr.Image(label="O que o modelo recebeu", height=280, interactive=False)
            decisao = gr.Markdown()
            dados = gr.JSON(label="Campos lidos (validados pelo Pydantic)")
            consumo = gr.Markdown()
    botao.click(conferir, inputs=[arquivo, lado_max, versao], outputs=[vista, decisao, dados, consumo], api_name="conferir")


if __name__ == "__main__":
    demo.launch(theme=gr.themes.Soft(primary_hue="green"))
