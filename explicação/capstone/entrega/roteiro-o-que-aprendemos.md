# Roteiro adicional: o que aprendemos na disciplina (2 minutos)

Bloco separado do pitch de 5 minutos. Pode ser gravado logo depois dele ou em um vídeo à parte. Cada integrante fala
cerca de 30 segundos sobre um aprendizado da disciplina, sempre amarrado a algo que aconteceu no nosso trabalho. O
texto é uma sugestão: cada um deve trocar pelo que realmente marcou, com as próprias palavras.

| Tempo | Quem | Tema | Aulas |
| --- | --- | --- | --- |
| 0:00 a 0:30 | Gabriel | Pipeline de IA tem um gate a mais | 2 e 6 |
| 0:30 a 1:00 | Andrew | Teste de comportamento não é teste unitário | 6 |
| 1:00 a 1:30 | Getter | Configuração no Git e entrega aos poucos | 3 e 4 |
| 1:30 a 2:00 | Tiago | DevOps é cultura antes de ferramenta | 1 |

## 0:00 a 0:30, Gabriel: pipeline de IA tem um gate a mais

Eu achava que CI/CD para IA era o mesmo pipeline de sempre, com lint, teste e deploy. Aprendi que falta uma etapa: o
gate de qualidade do modelo ou do agente. Na aula 2 fizemos isso com o classificador, e no capstone com o agente. O
nosso gate roda o agente de verdade contra 272 casos em cerca de 5 minutos, e só depois disso o merge é liberado.

## 0:30 a 1:00, Andrew: teste de comportamento não é teste unitário

O que mais me marcou foi ver os 165 testes unitários passando enquanto o agente errava. Tirar uma linha do prompt
derrubou uma categoria de 92% para zero, e nenhum teste unitário percebeu. Aprendi também que olhar só a média
engana: ela ainda estava em 83%. Por isso o nosso critério é por categoria. E aprendi que o golden precisa ter
tamanho: com 6 casos por categoria não víamos um problema que apareceu com 12.

## 1:00 a 1:30, Getter: configuração no Git e entrega aos poucos

Aprendi que o que está no ar tem que estar escrito no Git. No nosso trabalho, o modelo, a versão de cada prompt e as
feature flags ficam em um arquivo por ambiente, e promover uma versão é um pull request de duas linhas. Voltar atrás é
reverter esse pull request. Das aulas de rollout ficou a ideia de expor pouca gente primeiro: escolhemos canary por
sessão, e fomos honestos ao dizer que a divisão de tráfego ficou como proposta.

## 1:30 a 2:00, Tiago: DevOps é cultura antes de ferramenta

A primeira aula falava de cultura, com CODEOWNERS e revisão, e eu só entendi de verdade no final. Durante quase
todo o trabalho eu fiz o merge sozinho, usando o bypass da regra de revisão. Quando colocamos os quatro como code
owners, o último pull request só entrou depois da aprovação do Gabriel e do Andrew. A ferramenta já estava lá desde
o começo. O que mudou foi o grupo passar a revisar o trabalho um do outro.

## Para a gravação

- Falar olhando para a câmera, sem ler. Trinta segundos são mais ou menos 70 palavras.
- Cada um pode citar um número ou um momento do trabalho, que é o que dá credibilidade à fala.
- Se o tempo apertar, este bloco pode virar uma frase de cada um no fecho do pitch.
