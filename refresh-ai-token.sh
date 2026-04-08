#!/usr/bin/env bash
# Refresh the Azure AI Foundry bearer token in .env and restart the backend.
# Tokens expire after ~1 hour. Run this if AI chat returns auth errors.
#
# Usage: ./refresh-ai-token.sh

set -euo pipefail

TOKEN=$(az account get-access-token \
  --resource "https://cognitiveservices.azure.com" \
  --query accessToken -o tsv)

if [ -z "$TOKEN" ]; then
  echo "ERROR: Failed to get token. Run 'az login' first."
  exit 1
fi

sed -i '' "s|^AZURE_AI_FOUNDRY_API_KEY=.*|AZURE_AI_FOUNDRY_API_KEY=${TOKEN}|" .env
echo "Token refreshed (length: ${#TOKEN})"

docker compose --profile dev up -d --no-build backend
echo "Backend restarted with new token."
