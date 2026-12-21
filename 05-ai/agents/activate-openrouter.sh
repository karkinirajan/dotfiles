#!/usr/bin/env bash
# Store one OpenRouter API key for OpenClaw and Hermes and point both at a model preset.
# Run it in your own terminal. Running it again replaces the key and the preset.
set -euo pipefail
umask 077

HERMES_DIR="${HERMES_HOME:-$HOME/.hermes}"
OPENCLAW_DIR="${OPENCLAW_STATE_DIR:-$HOME/.openclaw}"
API='https://openrouter.ai/api/v1'
# --free: one free model for text, a free vision model for images, and OpenRouter's
# free router as the fallback when the first choice is rate limited upstream.
# Works with no credits.
FREE='~z-ai/glm-latest:free'
FREE_FALLBACK='openrouter/free'
FREE_VISION='nvidia/nemotron-3.5-super-vl:free'
FREE_VISION_FALLBACK='google/gemma-4-31b-it:free'
# --paid: a stronger model with a cheaper fallback and helper. Needs credits.
PRIMARY='~anthropic/claude-sonnet-latest'
FALLBACK='~openai/gpt-terra-latest'
SMALL='~anthropic/claude-haiku-latest'

die() { printf 'error: %s\n' "$*" >&2; exit 1; }

usage() {
    cat <<'TEXT'
usage: openrouter-activate [--free | --paid] [--key-file FILE]

  --free          (default) GLM, a free model, for text; a free vision model for
                  images; OpenRouter's free router as the fallback. Needs no
                  credits. OpenRouter allows 20 requests a minute, and 50 a day
                  until you have bought $10 of credits (then 1000 a day).
  --paid          Claude Sonnet, with a cheaper fallback and helper model, and
                  embeddings for OpenClaw's memory search. Needs credits.
  --key-file FILE read OPENROUTER_API_KEY=... from FILE instead of asking for it.
TEXT
}

preset=free
key_file=
while (($#)); do
    case $1 in
        --free) preset=free ;;
        --paid) preset=paid ;;
        --key-file)
            shift
            [[ -n ${1:-} ]] || die "--key-file needs a path"
            key_file=$1
            ;;
        -h | --help) usage; exit 0 ;;
        *) die "unknown option: $1 (see --help)" ;;
    esac
    shift
done

for cmd in curl python3 openclaw hermes systemctl; do
    command -v "$cmd" >/dev/null || die "$cmd is not installed"
done

if [[ -n $key_file ]]; then
    [[ -r $key_file ]] || die "cannot read $key_file"
    key=$(grep -m1 '^OPENROUTER_API_KEY=' "$key_file" | cut -d= -f2-) || true
else
    printf 'OpenRouter API key (input hidden): ' >&2
    IFS= read -rs key || true
    printf '\n' >&2
fi
[[ ${key:-} =~ ^sk-or-[A-Za-z0-9_-]+$ ]] || die "that is not an OpenRouter key (it should start with sk-or-)"

# The key reaches curl on stdin, so it never appears in the process list.
info=$(printf 'Authorization: Bearer %s\n' "$key" | curl -fsS -H @- "$API/key") \
    || die "OpenRouter did not accept the key (or the network is down); nothing was changed"
printf '%s' "$info" | python3 -I -c '
import json, sys
limit = json.load(sys.stdin).get("data", {}).get("limit")
if limit is None:
    print("Key accepted. WARNING: it has no spending limit. Set one at https://openrouter.ai/settings/keys")
else:
    print("Key accepted. Spending limit: $%s" % limit)
'

# Every question comes before the first change, so no later command can consume an answer.
printf 'Switch Hermes to OpenRouter too? [Y/n] ' >&2
IFS= read -r answer || true

store_key() {
    local file=$1 tmp
    mkdir -p "$(dirname "$file")"
    tmp=$(mktemp "$file.XXXXXX")
    if [[ -f $file ]]; then
        grep -v '^OPENROUTER_API_KEY=' "$file" >"$tmp" || [[ $? == 1 ]]
    fi
    printf 'OPENROUTER_API_KEY=%s\n' "$key" >>"$tmp"
    mv "$tmp" "$file"
}

store_key "$OPENCLAW_DIR/.env"
if [[ $preset == free ]]; then
    openclaw config patch --stdin <<JSON
{
  "agents": { "defaults": {
    "model": { "primary": "openrouter/$FREE", "fallbacks": ["openrouter/$FREE_FALLBACK"] },
    "utilityModel": "openrouter/$FREE",
    "imageModel": { "primary": "openrouter/$FREE_VISION", "fallbacks": ["openrouter/$FREE_VISION_FALLBACK"] }
  } }
}
JSON
else
    # Memory search needs embeddings. It is configured here and not in the seed file,
    # because OpenClaw refuses to start when a referenced variable is unset.
    openclaw config patch --stdin <<JSON
{
  "agents": { "defaults": {
    "model": { "primary": "openrouter/$PRIMARY", "fallbacks": ["openrouter/$FALLBACK"] },
    "utilityModel": "openrouter/$SMALL",
    "imageModel": { "primary": "openrouter/$PRIMARY", "fallbacks": ["openrouter/$FALLBACK"] }
  } },
  "memory": {
    "search": {
      "provider": "openai-compatible",
      "model": "openai/text-embedding-3-small",
      "remote": { "baseUrl": "https://openrouter.ai/api/v1", "apiKey": "\${OPENROUTER_API_KEY}" }
    }
  }
}
JSON
fi
systemctl --user restart openclaw-gateway.service
echo "OpenClaw: key stored, $preset preset applied, gateway restarted."

if [[ ${answer:-y} =~ ^[Yy] ]]; then
    store_key "$HERMES_DIR/.env"
    if [[ -f $HERMES_DIR/config.yaml ]]; then
        backup="$HERMES_DIR/config.yaml.bak-$(date +%Y%m%d-%H%M%S)"
        cp "$HERMES_DIR/config.yaml" "$backup"
        echo "Hermes: previous settings saved to $backup"
    fi
    # A custom endpoint left by the previous provider would still receive the requests.
    for stale in model.base_url model.api_mode; do
        hermes config unset "$stale" >/dev/null 2>&1 || true
    done
    hermes config set model.provider openrouter
    if [[ $preset == free ]]; then
        hermes config set model.default "$FREE"
        hermes config set fallback_providers "[{\"provider\":\"openrouter\",\"model\":\"$FREE_FALLBACK\"}]"
        hermes config set auxiliary.vision.provider openrouter
        hermes config set auxiliary.vision.model "$FREE_VISION"
    else
        hermes config set model.default "$PRIMARY"
        hermes config set fallback_providers "[{\"provider\":\"openrouter\",\"model\":\"$FALLBACK\"}]"
        for task in title_generation compression approval vision; do
            hermes config set "auxiliary.$task.provider" openrouter
            hermes config set "auxiliary.$task.model" "$SMALL"
        done
    fi
    echo "Hermes: now uses OpenRouter ($preset preset). Quit and reopen the Hermes app to pick it up."
else
    echo "Hermes: left unchanged."
fi

printf '\nCheck with:\n  openclaw models status\n  openclaw dashboard\n  hermes status\n'
