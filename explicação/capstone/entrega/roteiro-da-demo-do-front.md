# Roteiro da gravação: o agente no ar (demo do front)

Passo a passo para gravar o trecho em que o agente aparece funcionando. No pitch, ele entra no fim do bloco do Getter, logo depois do slide 8 (canary), e dura cerca de 25 segundos. Com o segundo chamado, que é opcional, vai a 40 segundos.

## Antes de gravar

- Abrir o Chrome em uma janela limpa, só com uma aba, e fechar notificações.
- Abrir https://agente-quantum-5786-staging.azurewebsites.net/front e esperar a página carregar. O primeiro acesso depois de um tempo parado pode levar alguns segundos, então vale abrir um ou dois minutos antes.
- Conferir a linha cinza abaixo do título. Ela deve mostrar `ambiente STAGING`, o commit, `anthropic:claude-haiku-5-5` e `roteador-v3@v3`.
- Enviar um chamado de teste para "acordar" o agente e depois recarregar a página (F5), para a tela começar vazia na gravação.
- Aumentar o zoom do navegador para 125% ou 150% (Ctrl e +, ou Cmd e + no Mac), para o texto ficar legível no vídeo.
- Deixar o gravador de tela pronto, capturando só a janela do navegador.

## O que fazer e o que falar

| Passo | Na tela | O que falar |
| --- | --- | --- |
| 1 | Começar a gravar com a página do front aberta e vazia. Passar o mouse sobre a linha cinza abaixo do título. | "Este é o agente no ar, em staging. A própria página mostra o ambiente, o commit, o modelo e a versão do prompt que está publicada." |
| 2 | Clicar no botão de exemplo "O vendedor pediu Pix por fora da plataforma e sumiu". O texto aparece na caixa "Seu chamado". | "Vou mandar um chamado de fraude do vendedor." |
| 3 | Clicar no botão escuro "Enviar chamado" e esperar a resposta, que leva de 2 a 3 segundos. | (esperar em silêncio ou dizer "ele classifica, consulta a política e responde") |
| 4 | Passar o mouse sobre o bloco "Resposta do agente" e depois sobre as linhas `categoria`, `política`, `prompts` e `modelo`. | "Ele classificou como fraude do vendedor, consultou a política certa e respondeu. Aqui embaixo aparecem a categoria, a política usada, a versão dos prompts e o modelo." |
| 5 | Parar a gravação, ou seguir para o chamado opcional. | "É exatamente o que o arquivo de staging no Git declara." |

## Chamado opcional: fora do escopo

Mostra a feature flag que encaminha para um atendente humano o que o agente não deve responder.

| Passo | Na tela | O que falar |
| --- | --- | --- |
| 6 | Clicar na caixa "Seu chamado", apagar o texto e digitar: Preciso da segunda via da nota fiscal do meu pedido | "Agora um chamado que não é de nenhuma das seis categorias." |
| 7 | Clicar em "Enviar chamado". A resposta sai em cerca de 1 segundo. | "Ele não inventa resposta: encaminha para um atendente humano." |
| 8 | Passar o mouse sobre a linha `categoria`, que mostra `indefinida`. Parar a gravação. | "A categoria fica como indefinida e nenhum especialista é chamado." |

## O que deve aparecer

- No chamado de fraude: `categoria fraude_vendedor`, `política fraude_vendedor.md`, `prompts roteador-v3@v3+especialista@v1`, `modelo anthropic:claude-haiku-5-5`. O texto da resposta pode variar um pouco a cada envio, porque é o modelo que escreve.
- No chamado fora do escopo: a frase "Vou encaminhar o seu chamado para um atendente humano", `categoria indefinida` e `política -`.
- Testamos os dois chamados em 08/12/2026 e os dois responderam assim.

## Se algo der errado

- A página não abre ou demora muito: esperar um minuto e recarregar. O Web App pode estar "dormindo".
- Aparece uma mensagem de erro no lugar da resposta: enviar de novo. Se continuar, gravar no front de produção, https://agente-quantum-5786.azurewebsites.net/front, e dizer que ali o provedor é o simulado. Nesse caso a linha cinza mostra `simulado:regras-v1`.
- Errou a fala: não precisa recomeçar tudo. Recarregar a página e regravar só este trecho.
