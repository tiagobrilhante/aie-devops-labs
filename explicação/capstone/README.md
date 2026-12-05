# Capstone: Quantum Commerce, capítulo Deploy and CI/CD

Esta pasta guarda o trabalho final do grupo **Tenho Medo de Grupos**. A entrega está em [`entrega/`](entrega/), e os
rascunhos que escrevemos durante as aulas continuam aqui, como histórico de como chegamos nela.

Os rascunhos são de 22/11/2026, antes do enunciado da Aula 6, e partem do que os laboratórios das Aulas 2 a 6
**mediram** nesta cópia (relatórios em `../aulaN/README.md`, com evidências em `../aulaN/evidencias/`). Onde um
rascunho diverge da entrega, vale a entrega.

## O que já se sabe

- **É em grupo:** "os mesmos grupos do capstone" (Aula 04, p. 20). O grupo é o **Tenho Medo de Grupos**, o mesmo do
  trabalho final de *Agents, Multi-Agents & Interoperability* (o multiagente "Quantum Atende"):
  - Tiago da Silva Brilhante
  - Gabriel Moreira do Nascimento
  - Andrew Augusto Jungers da Silva
  - Getter Benedito de Matos Fernandes
- **É um capítulo do projeto integrador Quantum Commerce** (Aula 00, p. 15). A missão desta disciplina: o pipeline que
  testa o comportamento dos agentes antes de cada atualização no site da Quantum (Aula 05, p. 42).
- **Os entregáveis e onde cada um ficou:**

| # | Entregável | Onde está |
| --- | --- | --- |
| 1 | Esteira de CI/CD rodando, com o agente publicado | `.github/workflows/agent-gate.yml` e `cd-agente.yml`. Staging e produção no Azure Web Apps, com os links em [`entrega/links-da-entrega.txt`](entrega/links-da-entrega.txt) |
| 2 | Golden dataset e critérios do agent gate | `agente/golden/` (72 dúvidas de política, 180 reclamações reais e 20 chamados fora do escopo), `agente/limites.yaml` e `agente/agent_gate.py`. O gate reprovando está nos PRs #19 e #20 |
| 3 | GitOps | `gitops/staging/agents.yaml` e `gitops/producao/agents.yaml`, com as políticas em `gitops/politicas/` |
| 4 | Estratégia de rollout | Canary por sessão, na seção 3 do [documento](entrega/Quantum-Commerce-Deploy-e-CICD.pdf) |
| 5 | Book de métricas | Seção 4 do [documento](entrega/Quantum-Commerce-Deploy-e-CICD.pdf) |
| 6 | Pitch de 5 minutos | Roteiro em [`entrega/roteiro-do-pitch.md`](entrega/roteiro-do-pitch.md). O link da gravação entra no arquivo de links |

- **Os slides mandam guardar três exercícios para o capstone:**
  - o diagrama da esteira (Aula 02, p. 20) → [`aula2-diagrama-da-esteira.md`](aula2-diagrama-da-esteira.md);
  - a proposta de rollout dos dois cenários (Aula 04, p. 20 e 24) → [`aula4-propostas-de-rollout.md`](aula4-propostas-de-rollout.md);
  - o desenho de registro e promoção (Aula 05, p. 20) → [`aula5-desenho-do-registry.md`](aula5-desenho-do-registry.md).

## Arquivos

| Arquivo | Conteúdo |
| --- | --- |
| [`aula2-diagrama-da-esteira.md`](aula2-diagrama-da-esteira.md) | As sete etapas, as etapas 3 e 5 detalhadas com os limites reais, e a decisão sobre o `lote-novo.csv` |
| [`aula4-propostas-de-rollout.md`](aula4-propostas-de-rollout.md) | Os dois cenários da Aula 4 (modelo de fraude no checkout e prompt do agente de reembolso) |
| [`aula5-desenho-do-registry.md`](aula5-desenho-do-registry.md) | Os quatro itens do desenho de registry da Aula 5 |
| [`entregaveis-3-a-6-esqueleto.md`](entregaveis-3-a-6-esqueleto.md) | Esqueleto de `gitops/`, rollout, book de métricas e pitch |
| [`entrega/`](entrega/) | O documento com GitOps, rollout e book de métricas, o roteiro do pitch e os links da entrega |
| [`plano-de-testes/`](plano-de-testes/) | O plano de testes unitários e de comportamento, e os prompts usados para gerá-lo |
| [`evidencias/`](evidencias/) | Prints e logs das execuções da esteira |
| [`integracao-quantum-atende/`](integracao-quantum-atende/) | As medições da integração do roteador e da busca do Quantum Atende |

## Como fechamos os pontos que estavam em aberto

1. **O enunciado da Aula 6:** seis entregáveis, com documento em PDF, repositório com a esteira rodando e pitch
   gravado de 5 minutos. Prazo de entrega no portal: 09/01/2027.
2. **Qual agente vai para o gate:** a integração leve do Quantum Atende, com o roteador, a busca BM25 e um
   especialista por categoria. São duas chamadas de LLM por chamado, e o gate inteiro roda em cerca de 5 minutos. O
   grafo completo ficou de fora, e isso está nas limitações do documento.
3. **Qual base de políticas vale:** a do template, em `agente/politicas/`. O golden de dúvidas foi escrito em cima
   dela, com 12 casos por categoria.
4. **Onde o agente roda em produção:** Azure Web Apps, região brazilsouth, com um Web App para staging e outro para
   produção. O staging usa o Claude Haiku 5.5, que é o modelo avaliado pelo gate. A produção usou o Claude durante
   a coleta das evidências e depois voltou para o provedor `simulado`, para não gerar custo.
5. **Governança do repositório:** o agent gate virou check obrigatório da `main` (PR #21) e os quatro integrantes são
   code owners (PR #25). Os pull requests até o #25 foram mesclados com *bypass* da regra de revisão, porque só havia
   um mantenedor com permissão de escrita. Com o grupo no repositório, a revisão passa a ser de outra pessoa.
