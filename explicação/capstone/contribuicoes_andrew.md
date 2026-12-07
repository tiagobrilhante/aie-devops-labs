# Contribuições ao documento do capstone (Andrew)

Documento revisado: `explicação/capstone/entrega/Quantum-Commerce-Deploy-e-CICD.pdf`.
Este arquivo só propõe alterações. Nada no PDF, no código ou na configuração foi mudado.

| # | Página | Assunto | Prioridade |
| --- | --- | --- | --- |
| 1 | 3 | Desligar o agente pela flag exige novo deploy, e o smoke test falha | Alta |
| 2 | 2 | `max_tokens` declarado não vale para o Claude | Alta |
| 3 | 4 | Os limites de alerta não são automatizados | Alta |
| 4 | 3 | Reabertura aparece no diagrama, mas não nos critérios | Média |
| 5 | 3 | Amostra por categoria pequena para o limite de 5 p.p. | Média |
| 6 | 5 | Limitação sobre revisão por outra pessoa está desatualizada | Média |
| 7 | 2 | Diferença entre os ambientes também inclui o modelo | Baixa |

---

## 1. Flag `multiagente_ativado` (página 3, "Decisões de desenho")

**Remover**

> O rollback é configuração. O divisor volta para 0% e, se for preciso parar tudo, a flag multiagente_ativado manda todos os chamados para atendentes humanos sem novo deploy de código.

**Adicionar no lugar**

> O rollback é configuração. O divisor volta para 0% e, se for preciso parar tudo, a flag multiagente_ativado manda todos os chamados para atendentes humanos sem mudança de código. A flag vai dentro do pacote publicado, então desligá-la ainda passa por pull request, gate, staging, aprovação e deploy. Hoje o smoke test espera a categoria "entrega" e falha com a flag desligada, o que precisa ser ajustado.

**Motivo**

- `azure/empacotar.py` grava as flags no `agents.json` do pacote, e `agente/config.py` lê esse arquivo na subida.
- Com a flag desligada, `atender()` devolve a categoria `indefinida`. `azure/smoke.sh` exige `entrega`. Pelo código, o deploy publicaria o pacote e o smoke test terminaria em erro.
- Os 165 testes do agente e a política dos `agents.yaml` passam com a flag desligada em produção, então nada avisa antes do deploy.

## 2. Parâmetros de decodificação (página 2, parágrafo abaixo da tabela)

**Remover:** nada.

**Adicionar ao final do parágrafo que começa em "Os modelos atuais da Anthropic"**

> Os valores de max_tokens (30 e 160) também não limitam o Claude: o pensamento do modelo conta dentro do limite, e o código usa no mínimo 2048 para esse provedor. O tamanho curto da resposta vem do prompt.

**Motivo:** `agente/llm.py` chama a API com `max(max_tokens, MAX_TOKENS_ANTHROPIC)`, e a constante é 2048.

## 3. Alertas (página 4, depois da tabela de métricas de regressão)

**Remover:** nada.

**Adicionar**

> A coluna Bloqueio é aplicada automaticamente pelo agent_gate.py. A coluna Alerta ainda não é automatizada: é um critério para quem revisa o resumo da execução.

**Motivo:** `agente/agent_gate.py` só avalia piso e tolerância (bloqueio). Não encontrei rotina que dispare os limites de alerta das métricas do agente. O juiz de fidelidade é a exceção: `agente/juiz_resumo.py` avisa quando fica abaixo de 66%, e vale citar isso se o grupo preferir.

## 4. Reabertura (página 3, tabela "Fases, critérios de avanço e de rollback")

**Remover**, na linha "2. Canary 5%", coluna "Volta atrás se":

> ou p95 de latência acima de 1,5 vez a estável

**Adicionar no lugar**

> p95 de latência acima de 1,5 vez a estável, ou reabertura de chamado acima da versão estável

**Motivo:** o diagrama cita reabertura na análise, e ela é um dos argumentos contra o shadow, mas não há critério para ela.
**Decisão do grupo:** definir a margem (por exemplo, em pontos percentuais) e a janela de tempo em que a reabertura é contada.

## 5. Tamanho da amostra (página 3, "O que está implementado e o que é proposta")

**Remover:** nada.

**Adicionar ao final do parágrafo**

> Com 20 conversas em uma categoria, cada conversa vale 5 p.p., então duas escaladas a mais que o esperado já disparam o rollback. Na calibração, a amostra mínima por categoria ou a margem precisa aumentar para separar regressão de ruído.

**Motivo:** o limite de "mais de 5 p.p." é igual ao peso de uma única conversa na amostra mínima.

## 6. Revisão por outra pessoa (página 5, "Limitações que conhecemos")

**Remover**

> Os pull requests foram mesclados com bypass da regra de revisão, porque o repositório tem um único mantenedor com permissão de escrita. O check do gate é obrigatório, mas a revisão por outra pessoa ainda não acontece de verdade.

**Adicionar no lugar**

> Os pull requests até o #25 foram mesclados com bypass da regra de revisão, porque só havia um mantenedor com permissão de escrita. Com os quatro integrantes como code owners, a revisão passa a ser feita por outra pessoa do grupo.

**Motivo:** o `explicação/capstone/README.md` (item 5) e o `.github/CODEOWNERS` já refletem o grupo como code owner.
**Antes de aplicar:** confirmar que pelo menos um PR foi aprovado por outro integrante.

## 7. Diferença entre ambientes (página 2, "Separação entre os ambientes")

**Remover**

> hoje, só o provedor de LLM.

**Adicionar no lugar**

> hoje, além do nome do ambiente, só o provedor e o modelo de LLM.

**Motivo:** staging declara `anthropic` e `claude-haiku-5-5`; produção declara `simulado` e `regras-v1`.

---

## O que foi conferido e está de acordo

- Goldens: 72 dúvidas (12 por categoria), 180 reclamações (30 por categoria) e 20 fora do escopo.
- 165 testes unitários do agente passando (execução local, em cópia do repositório).
- Pisos e tolerâncias de bloqueio iguais aos de `agente/limites.yaml`.
- Baselines da tabela iguais aos arquivos `agente/baseline*.json`.
- Roteador v3 e especialista v1 nos dois ambientes; as duas flags ligadas.

## O que não foi conferido

- Tempos e contagens de execuções do GitHub Actions, conteúdo dos PRs e links.
- Estado atual dos Web Apps no Azure.
