#!/usr/bin/env bash
# Smoke test de um ambiente depois do deploy: confere se a versão no ar é a que a esteira acabou de publicar.
#
#   azure/smoke.sh https://<app>.azurewebsites.net staging <commit>
#
# Espera até 6 minutos o Web App reiniciar com o commit novo, depois abre um chamado e carrega o front.
set -uo pipefail
URL="${1%/}"; AMBIENTE="$2"; COMMIT="$3"

for tentativa in $(seq 1 36); do
  SAUDE="$(curl -sf --max-time 20 "$URL/" || true)"
  if echo "$SAUDE" | grep -q "\"commit\":\"$COMMIT\"" && echo "$SAUDE" | grep -q "\"ambiente\":\"$AMBIENTE\""; then
    break
  fi
  [ "$tentativa" = 36 ] && { echo "::error::$URL não subiu com o commit $COMMIT em $AMBIENTE. Última resposta: $SAUDE"; exit 1; }
  sleep 10
done
echo "Saúde: $SAUDE"

CHAMADO="$(curl -sf --max-time 90 -X POST "$URL/chamado" -H 'content-type: application/json' \
  -d '{"texto": "Meu pedido está atrasado há 6 dias úteis, o que eu faço?"}')" \
  || { echo "::error::POST /chamado falhou em $URL"; exit 1; }
echo "Chamado: $CHAMADO"
echo "$CHAMADO" | grep -q '"categoria":"entrega"' || { echo "::error::o chamado de entrega não foi roteado para entrega"; exit 1; }

curl -sf --max-time 20 "$URL/front" | grep -q "Atendimento Quantum Commerce" \
  || { echo "::error::o front não carregou em $URL/front"; exit 1; }

if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  {
    echo "### Agente no ar em $AMBIENTE"
    echo
    echo "- Front: $URL/front"
    echo "- Saúde: \`$SAUDE\`"
    echo "- Chamado de teste: \`$CHAMADO\`"
  } >> "$GITHUB_STEP_SUMMARY"
fi
