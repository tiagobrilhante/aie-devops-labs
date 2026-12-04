# Roteiro do pitch (5 minutos)

Sugestão de divisão das falas entre os quatro integrantes. Os tempos somam 5 minutos e cada bloco indica o slide e
o que mostrar na tela. O texto é para ser falado com as nossas palavras, não lido.

| Tempo | Quem | Slide | Na tela |
| --- | --- | --- | --- |
| 0:00 a 0:40 | Tiago | 1 e 2 | Título e o problema |
| 0:40 a 1:45 | Gabriel | 3 e 4 | Diagrama da esteira e os três goldens |
| 1:45 a 2:55 | Andrew | 5 e 6 | O gate reprovando: PR #19 e PR #20 |
| 2:55 a 4:10 | Getter | 7 e 8 | GitOps, canary e o front no ar |
| 4:10 a 5:00 | Tiago | 9 e 10 | Métricas, limites e próximos passos |

## 0:00 a 0:40, Tiago: o problema

Somos o grupo Tenho Medo de Grupos. Nas outras disciplinas a Quantum Commerce ganhou um classificador de chamados, um
multiagente de suporte, o Quantum Atende, e um fluxo que responde o cliente sem intervenção humana. Faltava a parte que
ninguém vê: como colocar isso em produção sem quebrar o atendimento. O risco de um agente é diferente do risco de um
sistema comum. Quando alguém muda um prompt, nada dá erro. O agente continua respondendo, só que pior, e quem descobre
é o cliente. O nosso capítulo é a esteira que descobre antes.

## 0:40 a 1:45, Gabriel: a esteira

Toda mudança entra por pull request. Primeiro rodam o lint e 165 testes unitários, sem LLM. Depois vem o agent gate,
que roda o agente de verdade, com o Claude Haiku, contra três conjuntos de casos: 72 dúvidas sobre as políticas, 12 por
categoria, 180 reclamações reais da base do grupo e 20 chamados fora do escopo, que devem ir para um atendente humano.
O gate mede se o chamado foi para a categoria certa, se achou a política certa, se a resposta cita o fato da política
e se o agente não respondeu "não sei" quando devia saber. O critério é por categoria, nunca pela média. Se uma
categoria fica abaixo de 75%, o merge é bloqueado, e o check é obrigatório na main.

## 1:45 a 2:55, Andrew: o gate reprovando

O gate reprovou duas vezes, e a primeira não foi encenada. Quando ampliamos o golden, ele bloqueou o nosso próprio
pull request: a categoria artigo proibido estava em 67%. O roteador mandava dúvidas como "como denuncio um anúncio"
para a classe errada, e o golden antigo, com 6 casos por categoria, não mostrava isso. Corrigimos o prompt, a
categoria foi para 100% e o gate aprovou três vezes seguidas. A segunda reprovação foi de propósito: tiramos uma
linha do prompt, a que descreve fraude do vendedor. Os testes unitários passaram. O gate não: fraude do vendedor
caiu de 92% para zero. E reparem na média, que ainda ficou em 83%. Um critério só por média poderia ter deixado passar.

## 2:55 a 4:10, Getter: GitOps, rollout e o agente no ar

O que está ativo em cada ambiente fica declarado no Git: um arquivo para staging e um para produção, com o modelo, os
parâmetros de decodificação, a versão de prompt de cada sub-agente e as feature flags. O gate testa exatamente a
configuração de staging. Depois do merge, a esteira publica em staging no Azure, roda um smoke test e para, esperando
uma aprovação para publicar em produção. O roteador novo ficou primeiro só em staging e foi promovido para produção
por um pull request de duas linhas. Para o tráfego real escolhemos canary por sessão: a versão nova atende 5% das
conversas, a conversa não troca de versão no meio, e a decisão de avançar ou voltar é por categoria. Aqui está o
front de staging, servido pelo próprio agente: ele mostra o ambiente, o commit, o modelo e a versão dos prompts que
responderam.

## 4:10 a 5:00, Tiago: métricas, limites e próximos passos

Medimos o que prometemos. O gate leva cerca de 5 minutos, e do merge à produção são de 12 a 15, contando a aprovação. As
métricas de qualidade têm limite de alerta e de bloqueio por categoria. E somos honestos sobre o que falta: a divisão
de tráfego do canary está desenhada, não implementada, porque exige um plano do Azure acima do nosso. O golden tem 12
casos por categoria e pode crescer. E o juiz que pega contradição com a política ainda só informa. O que fica para a
Quantum é uma esteira em que nenhuma mudança de prompt chega ao cliente sem provar, por categoria, que não piorou o
atendimento. Obrigado.

## Para a gravação

- Slides: https://claude.ai/artifact/D19Q8rCtNKWRXWdriGZWGE
- Na hora de mostrar o agente, usar o front de staging, que responde com o Claude Haiku 5.5:
  https://agente-quantum-5786-staging.azurewebsites.net/front. A produção está no provedor simulado, que responde por
  regras e serve para mostrar que o ambiente está no ar sem gastar com LLM.
- O primeiro acesso depois de um tempo parado pode demorar alguns segundos. Vale abrir o front antes de gravar.
- Os quatro integrantes precisam aparecer no vídeo. O link da gravação entra no arquivo links-da-entrega.txt.
