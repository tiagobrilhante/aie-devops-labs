# Prompts usados para gerar o plano de testes

O enunciado pede que o plano de testes (unitários e de eval) seja gerado com IA e que os prompts sejam apresentados.
Usamos o Claude, da Anthropic, em 04/12/2026, numa sessão com acesso de leitura ao repositório. Foram três prompts, na
ordem abaixo. O resultado dos dois primeiros está em [`README.md`](README.md), e o do terceiro são os testes em
`agente/tests/`.

Em todos eles o modelo recebeu como contexto o enunciado do trabalho (`atividade-capstone-aula-06.pdf`) e os arquivos
de `agente/`: o código (`atendimento.py`, `busca.py`, `llm.py`, `agent_gate.py`, `app.py`, `lambda_handler.py`, os
provedores do promptfoo), os prompts, as políticas, os dois goldens, o `limites.yaml`, as configurações do promptfoo e
os testes que já existiam.

## Prompt 1: plano de testes unitários

```text
Você é um engenheiro de qualidade revisando a esteira de CI/CD de um agente de atendimento (roteador com LLM,
recuperação BM25 sobre as políticas e especialista com LLM). O código e os testes atuais estão no contexto.

Monte um plano de testes unitários para a pasta agente/. Regras:

1. Os testes rodam em todo pull request, então precisam ser determinísticos: sem rede, sem chave e sem LLM de
   verdade. Use o provedor "simulado" ou um cliente falso.
2. Organize por módulo. Para cada módulo, liste o que ele promete (o contrato) e os modos de falha que quebrariam
   a esteira ou o atendimento sem ninguém perceber.
3. Para cada caso de teste informe: identificador, o que verifica, por que importa para o cenário da Quantum
   Commerce e se já está coberto pelos testes atuais (cite o teste) ou se é uma lacuna.
4. Dê atenção a: entradas inválidas ou vazias, falha do provedor de LLM, saída do LLM fora do formato, texto do
   cliente tentando agir como instrução, troca de provedor por variável de ambiente, integridade dos goldens
   (o trecho anotado existe no documento de referência?) e o código de saída do agent gate, que é o que bloqueia
   o merge.
5. Não proponha teste que dependa da qualidade do modelo. Isso fica para o plano de evals.
6. Se encontrar comportamento que parece defeito, aponte separado, com a linha do código.

Responda em tabelas, uma por módulo, e termine com a lista de lacunas em ordem de prioridade.
```

## Prompt 2: plano de evals (testes de comportamento)

```text
Agora monte o plano de evals do mesmo agente, isto é, os testes de comportamento que rodam com o LLM de verdade
e alimentam o agent gate. O que já existe está no contexto: o golden de políticas (36 dúvidas, 6 por categoria,
com categoria, documento e trecho literal da resposta), o golden de roteamento (180 reclamações reais, 30 por
categoria), as três camadas medidas pelo promptfoo (roteamento, recuperação e resposta), o juiz de fidelidade
opcional e os critérios do limites.yaml.

Regras:

1. Separe por camada: roteamento, recuperação, resposta e fidelidade. Para cada uma diga o que é medido hoje,
   como é medido (asserção determinística ou LLM como juiz) e o que fica de fora.
2. O critério de aprovação tem que ser por categoria de chamado, nunca só pela média. Explique o que acontece
   quando uma categoria piora e a média melhora.
3. Proponha os casos que faltam no golden, em famílias: variações de escrita (erros de digitação, caixa alta,
   texto longo), chamado com dois assuntos, chamado fora do escopo que deveria ir para um atendente humano,
   dúvida que a política não responde, texto do cliente com instrução embutida e resposta que contradiz a
   política. Para cada família diga quantos casos por categoria e qual asserção usar.
4. Proponha pelo menos duas métricas de regressão além da taxa de acerto, entre elas a taxa de respostas
   "não sei" (encaminhar para humano) quando a política responde.
5. Leve em conta o ruído: com 6 casos por categoria cada caso vale 17 pontos percentuais. Diga quantos casos por
   categoria são necessários para sustentar um piso entre 70% e 80% e como calibrar a tolerância a partir de
   execuções repetidas do mesmo código.
6. Diga quando cada eval roda (em todo PR, só no merge, sob demanda) e quanto custa em chamadas de LLM.

Marque cada item como "existe", "ajustar" ou "novo".
```

## Prompt 3: implementação das lacunas dos testes unitários

```text
Implemente em pytest as lacunas de prioridade alta e média do plano de testes unitários. Regras:

1. Siga o estilo dos testes atuais: nomes em português que descrevem o comportamento, monkeypatch no lugar de
   mocks elaborados, uma verificação principal por teste.
2. Coloque cada teste no arquivo do módulo correspondente. Crie arquivo novo só para o que ainda não tem
   (integridade dos goldens e provedores do promptfoo).
3. Nada de rede, chave ou LLM de verdade.
4. O código precisa passar em "ruff check agente", "ruff format --check agente" e "pytest agente/tests".
5. Se um teste falhar por defeito do código, e não do teste, corrija o código com a menor mudança possível e
   avise qual foi.
```

## O que revisamos na saída

- O plano apontou um defeito: na API (`agente/app.py`), uma falha do provedor de LLM virava erro 500 sem explicação,
  enquanto o handler do Lambda já devolvia 502 com o motivo. Corrigimos junto com o teste (caso A4 do plano).
- Um teste gerado saiu errado na primeira versão: ele exigia que o prompt do roteador terminasse exatamente no texto
  do chamado, mas o arquivo do prompt termina com uma quebra de linha. Ajustamos o teste, não o prompt.
- As famílias de casos novos do plano de evals ainda não estão no golden. Elas entram na ampliação do golden e na
  recalibração dos pisos, numa mudança separada, porque alteram o critério do gate.
