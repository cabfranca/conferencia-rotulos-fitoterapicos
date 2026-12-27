"""Entrega do Encontro 3: identificação, Trabalho Orientado, quiz e reflexão sobre a interface.

Preencha os campos abaixo e rode:
    python praticas/quiz_encontro3.py
As perguntas estão em praticas/QUIZ3.md.
"""

ALUNO = "Carlos Alberto Barbosa França"            # seu nome completo
MATRICULA = "261001"        # opcional

# Trabalho Orientado: o tema (pode ter mudado desde o Encontro 2) e a interface que você imagina.
TEMA_TRABALHO = "Assistente que lê fotos de rótulos de produtos fitoterápicos vendidos no comércio e extrai nome, composição, lote e validade em JSON validado, marcando para revisão os rótulos vencidos, ilegíveis ou com campos faltando."    # ex.: "assistente que lê laudos de vistoria de imóveis e resume os problemas"
INTERFACE = "Upload da foto do rótulo (ou do PDF da ficha do produto); a tela mostra a imagem como o modelo recebeu, o JSON com nome, composição, lote e validade, o aviso de revisão humana quando o rótulo está vencido, ilegível ou incompleto e o consumo da chamada; depois, um chat para perguntas sobre o rótulo."        # ex.: "upload de fotos e PDF do laudo; chat para perguntas; botão para gerar o resumo em voz"

RESPOSTAS = {
    1: "b",   # a, b, c ou d
    2: "c",
    3: "a",
    4: "a",
    5: "d",
    6: "c",
    7: "b",
    8: "a",
    9: "b",
    10: "c",
    11: "b",
}

# Prática 4: qual estratégia de memória você usaria no seu Trabalho Orientado, e por quê? (custo e o que precisa ser lembrado)
ESTRATEGIA_MEMORIA = (
    "Janela (últimas 3 trocas) no chat do assistente, e nenhuma no extrator. Cada rótulo é um caso "
    "independente: a extração de um rótulo não precisa lembrar do anterior, então o extrator não reenvia "
    "histórico e o custo por foto fica mínimo e fixo. No chat, a pessoa faz poucas perguntas seguidas sobre "
    "o mesmo rótulo (se o lote está vencido, qual é o princípio ativo), e os fatos importantes já ficam escritos "
    "na resposta com o JSON, por isso uma janela curta basta e mantém o custo estável. Reenvio só a imagem mais "
    "recente, menor, e marco as antigas. Não usei o resumo porque ele só guarda o que foi dito e gera chamadas "
    "extras, nem a completa, porque o custo cresce a cada turno com a imagem."
)


if __name__ == "__main__":
    faltando = [q for q, r in RESPOSTAS.items() if str(r).strip().lower() not in ("a", "b", "c", "d")]
    print("Aluno:", ALUNO or "NOME NÃO PREENCHIDO")
    print("Tema do Trabalho Orientado:", TEMA_TRABALHO or "AINDA NÃO DEFINIDO")
    print("Interface imaginada:", INTERFACE or "FALTANDO")
    print("Respostas:", {q: str(r).strip().lower() for q, r in RESPOSTAS.items()})
    print("Estratégia de memória:", "preenchida" if ESTRATEGIA_MEMORIA.strip() else "FALTANDO")
    if faltando:
        print("Atenção, perguntas sem resposta válida:", faltando)
    elif ALUNO and INTERFACE.strip() and ESTRATEGIA_MEMORIA.strip():
        print("Entrega completa. Envie o link do seu repositório (ou o .zip, sem .env e sem .venv) pelo portal.")
