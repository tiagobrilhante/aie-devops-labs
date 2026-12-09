# Contribuições ao capstone (Getter)

Revisão das seções 2 (GitOps) e 3 (rollout) do documento `explicação/capstone/entrega/Quantum-Commerce-Deploy-e-CICD.pdf`,
mais apontamentos de observabilidade e de qualidade de dados sobre o código e os goldens.
Este arquivo só propõe alterações. Nada no PDF, no código, nos dados ou na configuração foi mudado.
Os pontos que o Andrew já levantou em `contribuicoes_andrew.md` não foram repetidos.

| # | Bloco | Assunto | Prioridade |
| --- | --- | --- | --- |
| 1 | Observabilidade | O agente não registra nada do que atende | Alta |
| 2 | Rollout + observabilidade | Os critérios do canary dependem de métricas que ninguém coleta | Alta |
| 3 | Qualidade de dados | O roteador v3 foi ajustado e aprovado com o mesmo golden | Alta |
| 4 | Qualidade de dados | Origem e rotulagem dos goldens não estão documentadas | Alta |
| 5 | Observabilidade | Sem monitoramento depois do deploy | Média |
| 6 | Observabilidade | O erro do LLM chega ao cliente com detalhes internos | Média |
| 7 | Qualidade de dados | As dúvidas de política são bem mais curtas que os chamados reais | Média |
| 8 | Qualidade de dados | O golden não se atualiza com o tráfego real | Média |
| 9 | GitOps (p. 2) | Duas estruturas de GitOps convivem sem explicação | Média |
| 10 | Rollout (p. 3) | Quem decide o canary enquanto ele não é automático | Média |
| 11 | Métricas (p. 4) | O book mede a esteira, não o agente em produção | Média |
| 12 | Métricas (p. 4) | Tempo de rollback sem plano de medição | Baixa |
| 13 | Qualidade de dados | O plano de testes ainda fala em 36 dúvidas | Baixa |

---

## Observabilidade

### 1. O agente não registra nada do que atende

**O que vimos.** `agente/app.py` não tem nenhum log. Um chamado entra em `POST /chamado`, é respondido e nada fica
registrado: nem a categoria escolhida, nem se foi encaminhado para humano, nem o tempo de resposta, nem o modelo e a versão
de prompt que responderam. O `GET /` mostra a configuração no ar, não o que aconteceu. Também não há Application Insights
configurado em `azure/criar-ambientes.sh` ou nos workflows.

**Proposta.** Um log estruturado (JSON) por chamado, sem o texto do cliente:

```json
{"ts": "...", "ambiente": "producao", "commit": "...", "modelo": "anthropic:claude-haiku-5-5",
 "prompt_versao": {"roteador": "v3"}, "categoria": "entrega", "encaminhado_humano": false,
 "latencia_ms": 1830, "status": 200, "sessao": "<id anônimo>"}
```

Enviar para o Application Insights do próprio Azure, que lê os logs do Web App sem mudar a arquitetura.

**Motivo.** Sem esse registro não dá para saber como o agente se comporta com clientes de verdade. Hoje a qualidade só
é medida antes do merge, no gate.

### 2. Os critérios do canary dependem de métricas que ninguém coleta (p. 3, tabela de fases)

**O que vimos.** A fase 2 volta atrás se, em qualquer categoria, o escalonamento para humano subir mais de 5 p.p., os
erros 5xx passarem de 2% ou o p95 de latência passar de 1,5 vez a versão estável. O diagrama também cita reabertura
(ponto 4 do Andrew). Nenhum desses números é coletado hoje (ponto 1).

**Proposta.** Adicionar ao fim de "O que está implementado e o que é proposta":

> Além da divisão de tráfego, o canary depende de telemetria por chamado (categoria, encaminhamento, status e latência,
> marcados com a versão que respondeu). Ela ainda não existe e é pré-requisito das fases 2 e 3.

**Motivo.** O documento cita só o plano do Azure (B1 x S1) como bloqueio. Mesmo com o plano S1, a decisão de avançar ou
voltar não teria dados.

### 5. Sem monitoramento depois do deploy

**O que vimos.** `azure/smoke.sh` roda uma vez, logo depois de publicar. Não há workflow agendado nem teste de
disponibilidade. Se o Web App cair, a chave do LLM expirar ou o crédito da API acabar, ninguém fica sabendo.

**Proposta.** Um teste de disponibilidade periódico (Availability test do Application Insights, ou um workflow com
`schedule` chamando o mesmo `smoke.sh` sem a checagem de commit), com alerta para o grupo.

**Motivo.** O SLI "disponibilidade do CD" mede a esteira. Nenhum indicador mede se o agente continua no ar.

### 6. O erro do LLM chega ao cliente com detalhes internos

**O que vimos.** Em `agente/app.py` e `agente/lambda_handler.py`, a falha do LLM vira 502 com
`f"falha ao atender: {type(erro).__name__}: {erro}"`. A mensagem da exceção do SDK vai para o navegador, e o front é
público.

**Proposta.** Registrar o detalhe no log (ponto 1) com um id de correlação e devolver ao cliente uma mensagem genérica
com esse id.

**Motivo.** A mensagem pode expor o provedor, o modelo, limites de cota ou trechos da requisição. Além disso, hoje o
detalhe só existe na resposta ao cliente e se perde.

### 11. O book mede a esteira, não o agente em produção (p. 4)

**O que vimos.** Os SLIs do book são do pipeline (disponibilidade do CD e do gate, latências, rollback) e as métricas
de qualidade são do gate, medidas sobre os goldens.

**Proposta.** Uma terceira tabela, "Métricas do agente em produção", que depende do ponto 1:

| Métrica | Fórmula | Uso |
| --- | --- | --- |
| Volume por categoria | Chamados por categoria por dia | Perceber mudança no tipo de chamado |
| Taxa de encaminhamento para humano | Encaminhados / total, por categoria | Comparar com a taxa de "não sei" do gate |
| Taxa de erro | Respostas 5xx / total | Base do critério de 2% do canary |
| Latência p95 | Por ambiente e versão | Base do critério de 1,5x do canary |
| Custo de LLM por chamado | Tokens x preço, por versão de prompt | Detectar prompt que ficou caro |

**Motivo.** São os números que o canary e a operação usariam. Hoje o book não diz como acompanhar o agente depois do deploy.

---

## Qualidade de dados

### 3. O roteador v3 foi ajustado e aprovado com o mesmo golden

**O que vimos.** No PR #19, o golden de 72 dúvidas reprovou o roteador v2 em `artigo_proibido`. O prompt foi corrigido
até essa categoria passar, e a baseline do v3 (run 47379167723) foi medida com o mesmo golden. Não há um conjunto
separado que nunca seja usado para ajustar prompt.

**Proposta.** Separar um conjunto de validação (holdout), por exemplo 2 ou 3 casos por categoria, que o gate roda mas que
ninguém consulta ao escrever prompt. Ou, no mínimo, registrar no `limites.yaml` que a baseline do v3 foi medida com os
casos usados no ajuste.

**Motivo.** Um prompt ajustado olhando os casos de teste tende a ir melhor nesses casos do que em chamados novos. Os
100% em quatro categorias podem estar otimistas.

### 4. Origem e rotulagem dos goldens não estão documentadas

**O que vimos.** A origem aparece só em comentários espalhados. O `limites.yaml` diz que as 180 reclamações vêm de
`dados/chamados-200.csv` do grupo, e o PR #19 diz que os 20 casos fora do escopo são a classe `outros` dessa base. Não
há registro de como as 72 dúvidas de política foram escritas, quem rotulou cada categoria e trecho esperado, nem se
houve conferência por uma segunda pessoa.

**Proposta.** Um `agente/golden/README.md` (ficha dos dados) com, para cada arquivo: origem, data, quem escreveu e quem
rotulou, critério de rotulagem, se houve revisão dupla, se os dados são reais ou sintéticos e como foram anonimizados.

**Motivo.** O gate bloqueia merge com base nesses rótulos. Um rótulo errado vira um piso errado, e sem a ficha ninguém
consegue auditar isso.

**Conferido.** Os três arquivos estão limpos: sem duplicatas exatas, sem textos vazios, categorias balanceadas (12 por
categoria nas dúvidas, 30 nas reclamações), sem ids repetidos entre roteamento e fora do escopo, sem CPF, e-mail ou
telefone aparentes, e nenhum trecho de 6 palavras de um caso aparece no prompt do roteador v3.

### 7. As dúvidas de política são bem mais curtas que os chamados reais

**O que vimos.** Tamanho dos textos em caracteres:

| Arquivo | Casos | Mínimo | Mediana | Máximo |
| --- | --- | --- | --- | --- |
| `chamados.csv` (dúvidas de política) | 72 | 35 | 71 | 213 |
| `roteamento.csv` (reclamações reais) | 180 | 133 | 288 | 1064 |
| `fora_do_escopo.csv` | 20 | 126 | 201 | 317 |

**Proposta.** Registrar a diferença na ficha dos dados (ponto 4) e, numa próxima ampliação, incluir dúvidas de política
escritas como o cliente escreve: mais longas, com contexto, erros de digitação e mais de um assunto.

**Motivo.** As camadas de recuperação, resposta e resolução só rodam nas dúvidas de política. O gate mede essas camadas
num texto mais limpo e curto que o do cliente real.

### 8. O golden não se atualiza com o tráfego real

**O que vimos.** Não há processo para levar chamados de produção ao golden, nem para perceber quando o tipo de chamado
muda com o tempo (nova categoria, novo produto, nova política).

**Proposta.** Com o log do ponto 1: revisar periodicamente uma amostra anonimizada dos chamados, principalmente os
encaminhados para humano e os de categoria `indefinida`, e incorporar os casos novos ao golden por pull request,
com rótulo revisado.

**Motivo.** O golden de hoje representa os chamados de quando foi montado. Sem atualização, o gate continua aprovando
mesmo quando o tráfego real muda.

### 13. O plano de testes ainda fala em 36 dúvidas

**O que vimos.** `explicação/capstone/plano-de-testes/README.md` cita "36 dúvidas" (linhas 43 e 114 a 117). O golden
passou para 72 no PR #19, depois do plano (PR #17).

**Proposta.** Uma nota no topo do plano: "Escrito antes do PR #19; o golden de políticas hoje tem 72 dúvidas."

**Motivo.** O plano foi entregue como evidência, e quem lê junto com o PDF encontra dois números.

---

## Revisão das seções 2 e 3 do documento

### 9. Duas estruturas de GitOps convivem sem explicação (p. 2, árvore de `gitops/`)

**O que vimos.** A árvore do documento mostra só `staging/`, `producao/` e `politicas/`. A pasta também tem
`base/`, `overlays/`, `apps/` e `scripts/`, da Aula 3: Kustomize e Argo CD, com `repoURL: REPO_URL` ainda como
marcador. O `CODEOWNERS` protege as duas (`/gitops/overlays/producao/` e `/gitops/producao/`).

**Proposta.** Adicionar abaixo da árvore:

> A pasta também guarda o laboratório da Aula 3 (`base/`, `overlays/`, `apps/`, com Argo CD em kind). Ele não
> participa do capstone: o agente publicado no Azure lê só `staging/agents.yaml` e `producao/agents.yaml`.

**Motivo.** Quem abre o repositório encontra duas formas de GitOps e pode achar que o Argo CD publica o agente.

### 10. Quem decide o canary enquanto ele não é automático (p. 3)

**O que vimos.** O diagrama mostra "Rollback automático" e a tabela define critérios de avanço e de volta, mas as fases
2 e 3 são proposta. O texto não diz quem acompanha os números, com que frequência, nem quem pode mandar voltar.

**Proposta.** Adicionar às "Decisões de desenho":

> Até a análise ser automatizada, cada fase do canary tem um responsável de plantão, que confere os números por
> categoria a cada N horas e pode reverter sozinho, sem esperar aprovação. Avançar de fase exige a aprovação de um code owner.

**Motivo.** A regra de voltar sem pedir permissão e a regra de avançar com aprovação são diferentes, e as duas precisam
estar escritas antes do primeiro canary.

### 12. Tempo de rollback sem plano de medição (p. 4, SLIs)

**O que vimos.** O SLI "tempo de rollback" (SLO de 20 min) está como "não medido", com uma estimativa de cerca de
15 min.

**Proposta.** Descrever como medir: num ensaio, reverter um PR de promoção só de configuração (como o #22) e cronometrar
do merge do revert até o smoke test verde em produção, contando a aprovação. Também vale registrar que esse rollback
passa pelo gate inteiro (cerca de 5 min) e que, numa emergência, a flag `multiagente_ativado` também exige o ciclo
completo (ponto 1 do Andrew).

**Motivo.** É o único SLI do book sem medição, e é o que mais importa num incidente.
