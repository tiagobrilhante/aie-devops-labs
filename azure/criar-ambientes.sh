#!/usr/bin/env bash
# Cria os dois ambientes do agente no Azure (staging e produção) e liga o GitHub para o deploy da esteira.
#
#   azure/criar-ambientes.sh                       # cria tudo e cadastra secrets, variáveis e environments
#   REGIOES="brazilsouth eastus" azure/criar-ambientes.sh   # força as regiões a tentar
#   BASE=agente-quantum-123 azure/criar-ambientes.sh        # força o nome (os apps viram BASE-staging e BASE)
#   SEM_APROVACAO=1 azure/criar-ambientes.sh       # produção sem aprovação manual no GitHub
#
# O que ele cria:
#   - um grupo de recursos e UM plano B1 Linux (os dois Web Apps dividem o mesmo plano, então o custo é um só);
#   - dois Web Apps Python 3.12: <BASE>-staging e <BASE>;
#   - no GitHub: os secrets AZURE_WEBAPP_PUBLISH_PROFILE_STAGING e AZURE_WEBAPP_PUBLISH_PROFILE_PRODUCAO,
#     as variáveis AZURE_WEBAPP_NAME_STAGING e AZURE_WEBAPP_NAME_PRODUCAO, e os environments "staging" e
#     "producao" (este com você como revisor obrigatório: o deploy de produção espera a sua aprovação).
#
# Chave do LLM: se ANTHROPIC_API_KEY estiver no ambiente ou no .env da raiz, ela vai para as configurações dos
# dois Web Apps. A chave nunca é impressa. Sem ela, os apps sobem com o provedor simulado.
#
# Pré-requisitos: `az login` numa conta com assinatura ativa e `gh auth login`.
# A lógica de regiões é a mesma de azure/criar-webapp.sh (política "Allowed locations" do Azure for Students).
set -uo pipefail

RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
GRUPO_BASE="${GRUPO:-rg-aie-capstone}"
BASE="${BASE:-agente-quantum-$RANDOM}"
APP_STAGING="${BASE}-staging"
APP_PRODUCAO="${BASE}"
PLANO="plano-aie"
SKU="${SKU:-B1}"
limpa() { tr -d '\r'; }

command -v az >/dev/null 2>&1 || { echo "ERRO: o az (Azure CLI) não está instalado."; exit 1; }
command -v gh >/dev/null 2>&1 || { echo "ERRO: o gh (GitHub CLI) não está instalado."; exit 1; }
az account show >/dev/null 2>&1 || { echo "ERRO: você não está logado no Azure. Rode 'az login' antes."; exit 1; }
gh auth status >/dev/null 2>&1 || { echo "ERRO: você não está logado no GitHub. Rode 'gh auth login' antes."; exit 1; }

# Com mais de um remote o gh não sabe qual repositório usar: pegamos o do origin.
REPO="${REPO:-$(git -C "$RAIZ" remote get-url origin | sed -E 's#(git@github.com:|https://github.com/)##; s#\.git$##')}"
echo "Repositório do GitHub: $REPO"
echo "Conta do Azure:        $(az account show --query user.name -o tsv | limpa)"
echo "Assinatura:            $(az account show --query name -o tsv | limpa)"

# 1. Regiões candidatas
if [ -n "${REGIOES:-}" ]; then
  CANDIDATAS="$REGIOES"
else
  CANDIDATAS=$(az policy assignment list --query "[].parameters.listOfAllowedLocations.value[]" -o tsv 2>/dev/null | limpa | sort -u | grep -v '^global$' | tr '\n' ' ' || true)
  [ -n "${CANDIDATAS// /}" ] || CANDIDATAS="brazilsouth eastus canadacentral northcentralus eastus2"
fi
echo "Regiões a tentar: $CANDIDATAS"

# 2. Grupo de recursos e plano, região por região
REGIAO=""; GRUPO=""
for loc in $CANDIDATAS; do
  g="${GRUPO_BASE}-${loc}"
  printf '%s ... ' "$loc"
  if ! az group create -n "$g" -l "$loc" -o none 2>/dev/null; then echo "não consegui criar o grupo"; continue; fi
  if az appservice plan create -g "$g" -n "$PLANO" -l "$loc" --is-linux --sku "$SKU" -o none 2>/dev/null; then
    echo "ok"; REGIAO="$loc"; GRUPO="$g"; break
  fi
  echo "sem cota ou proibida pela política"
  az group delete -n "$g" --yes --no-wait >/dev/null 2>&1
done
[ -n "$REGIAO" ] || { echo "ERRO: nenhuma região funcionou. Rode azure/criar-webapp.sh --diagnostico para ver o motivo."; exit 1; }

# 3. Chave do LLM (opcional), lida sem imprimir
if [ -z "${ANTHROPIC_API_KEY:-}" ] && [ -f "$RAIZ/.env" ]; then
  ANTHROPIC_API_KEY="$(grep -E '^ANTHROPIC_API_KEY=' "$RAIZ/.env" | tail -1 | cut -d= -f2- | tr -d '"'"'"'\r' || true)"
fi

# 4. Os dois Web Apps
criar_app() {
  local app="$1" ambiente="$2"
  echo; echo "Criando o Web App '$app' ($ambiente) em $REGIAO ..."
  az webapp create -g "$GRUPO" -p "$PLANO" -n "$app" --runtime "PYTHON:3.12" -o none 2>/dev/null \
    || { echo "ERRO: falha ao criar o Web App $app"; exit 1; }
  az webapp config set -g "$GRUPO" -n "$app" -o none --always-on true \
    --startup-file "gunicorn app:app -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000 --timeout 120"
  az webapp config appsettings set -g "$GRUPO" -n "$app" -o none --settings \
    SCM_DO_BUILD_DURING_DEPLOYMENT=true WEBSITES_PORT=8000 AMBIENTE="$ambiente" LLM_PROVEDOR=simulado
  if [ -n "${ANTHROPIC_API_KEY:-}" ]; then
    az webapp config appsettings set -g "$GRUPO" -n "$app" -o none --settings ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY"
    echo "  chave da Anthropic gravada nas configurações do app"
  fi
  # Web App novo vem com a autenticação básica do SCM desligada; sem ela o deploy por publish profile dá 401.
  az resource update -g "$GRUPO" --namespace Microsoft.Web --resource-type basicPublishingCredentialsPolicies \
    --parent "sites/$app" -n scm --set properties.allow=true -o none
}
criar_app "$APP_STAGING" staging
criar_app "$APP_PRODUCAO" producao

# 5. GitHub: environments, secrets e variáveis
echo; echo "Ligando o GitHub ($REPO) ..."
gh api -X PUT "repos/$REPO/environments/staging" >/dev/null && echo "  environment staging"
if [ -n "${SEM_APROVACAO:-}" ]; then
  gh api -X PUT "repos/$REPO/environments/producao" >/dev/null && echo "  environment producao (sem aprovação)"
else
  EU="$(gh api user -q .id)"
  printf '{"reviewers":[{"type":"User","id":%s}]}' "$EU" \
    | gh api -X PUT "repos/$REPO/environments/producao" --input - >/dev/null \
    && echo "  environment producao (com você como revisor obrigatório)"
fi

PERFIL="$(mktemp)"; trap 'rm -f "$PERFIL"' EXIT
az webapp deployment list-publishing-profiles -g "$GRUPO" -n "$APP_STAGING" --xml > "$PERFIL"
gh secret set AZURE_WEBAPP_PUBLISH_PROFILE_STAGING -R "$REPO" < "$PERFIL" && echo "  secret AZURE_WEBAPP_PUBLISH_PROFILE_STAGING"
az webapp deployment list-publishing-profiles -g "$GRUPO" -n "$APP_PRODUCAO" --xml > "$PERFIL"
gh secret set AZURE_WEBAPP_PUBLISH_PROFILE_PRODUCAO -R "$REPO" < "$PERFIL" && echo "  secret AZURE_WEBAPP_PUBLISH_PROFILE_PRODUCAO"
: > "$PERFIL"
gh variable set AZURE_WEBAPP_NAME_STAGING -R "$REPO" --body "$APP_STAGING" && echo "  variável AZURE_WEBAPP_NAME_STAGING"
gh variable set AZURE_WEBAPP_NAME_PRODUCAO -R "$REPO" --body "$APP_PRODUCAO" && echo "  variável AZURE_WEBAPP_NAME_PRODUCAO"

cat <<FIM

Ambientes criados
  Região:    $REGIAO
  Grupo:     $GRUPO
  Plano:     $PLANO ($SKU, dividido pelos dois apps)
  Staging:   https://$APP_STAGING.azurewebsites.net/
  Produção:  https://$APP_PRODUCAO.azurewebsites.net/
  Chave LLM: $([ -n "${ANTHROPIC_API_KEY:-}" ] && echo "gravada nos dois apps" || echo "não encontrada, os apps ficam no provedor simulado")

  Para apagar tudo no fim:  az group delete -n $GRUPO --yes
FIM
