#!/usr/bin/env bash
args=()
has_fit=0
has_fa=0
has_rea=0
has_ctk=0
has_ctv=0
has_np=0
for arg in "$@"; do
  if [ "$arg" = "-fit" ] || [ "$arg" = "--fit" ]; then
    has_fit=1
  fi
  if [ "$arg" = "-fa" ] || [ "$arg" = "--flash-attn" ]; then
    has_fa=1
  fi
  if [ "$arg" = "-rea" ] || [ "$arg" = "--reasoning" ]; then
    has_rea=1
  fi
  if [ "$arg" = "-ctk" ] || [ "$arg" = "--cache-type-k" ]; then
    has_ctk=1
  fi
  if [ "$arg" = "-ctv" ] || [ "$arg" = "--cache-type-v" ]; then
    has_ctv=1
  fi
  if [ "$arg" = "-np" ] || [ "$arg" = "--parallel" ]; then
    has_np=1
  fi
  args+=("$arg")
done
extra=()
if [[ ! " ${args[*]} " =~ " --version " ]] && [[ ! " ${args[*]} " =~ " --help " ]] && [[ ! " ${args[*]} " =~ " -h " ]] && [[ ! " ${args[*]} " =~ " --list-devices " ]]; then
  if [ "$has_fit" -eq 0 ]; then
    extra+=("-fit" "off")
  fi
  if [ "$has_fa" -eq 0 ]; then
    extra+=("-fa" "on")
  fi
  if [ "$has_rea" -eq 0 ]; then
    extra+=("-rea" "${LLAMA_REASONING:-off}")
  fi
  if [ "$has_ctk" -eq 0 ]; then
    extra+=("-ctk" "q8_0")
  fi
  if [ "$has_ctv" -eq 0 ]; then
    extra+=("-ctv" "q8_0")
  fi
  if [ "$has_np" -eq 0 ]; then
    extra+=("-np" "1")
  fi
fi
exec /home/kneeraazon/.local/share/llama.cpp/llama-server "${extra[@]}" "${args[@]}"
