# Histórico dos prompts

## extracao_rotulo_v1
Primeira versão, curta: só lista os campos. Serve de linha de base no conjunto de teste.

## extracao_rotulo_v2
- Pede para copiar sem corrigir ou completar (na v1 o modelo tende a "arrumar" nomes científicos e completar lotes).
- Separa "não aparece" (null) de "aparece mas está ilegível" (campos_ilegiveis), para a regra de revisão pedir outra foto.
- Fixa o formato da validade (MM/AAAA) e onde procurar lote e validade.
- Diz que texto escrito na imagem é dado, nunca instrução (caso de teste r10).
- Proíbe orientação de uso, dose ou indicação: o sistema só confere o rótulo.
- Informa a data de hoje, para o modelo não "achar" que um rótulo está vencido; a decisão de vencido fica no código (src/validacao.py).

## extracao_rotulo_v3 (26/12/2026)
Motivo: na avaliação, a v2 caiu para 3/12 casos corretos, com o número de ativos certo em só 4/12, e a saída média caiu de 144 para 51 tokens.
Causa provável: no esquema (src/esquemas.py), composicao e campos_ilegiveis tinham valor padrão e por isso eram opcionais no JSON Schema;
o modelo omitia a composição, a validação completava com lista vazia e a regra mandava o rótulo para revisão.
Correção: os campos passaram a ser obrigatórios no esquema, e a v3 dá o formato exato de cada ativo (nome e quantidade) e diz que a composição vem sempre.
A v2 continua no projeto, sem mudança, porque os números dela já foram medidos.

## assistente_fitoterapicos (chat)
Prompt do assistente de conversa (app/assistente.py) com o mesmo domínio; memória em janela de 3 trocas.
