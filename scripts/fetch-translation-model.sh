#!/usr/bin/env bash
# Download the NLLB-200 translation model used by the optional rumour-check fallback and verify every file's hash.
#
#   scripts/fetch-translation-model.sh /srv/electraguard/translation-model
#   export RUMOUR_TRANSLATION_DIR=/srv/electraguard/translation-model
#
# About 645 MB. Source: JustFrederik/nllb-200-distilled-600M-ct2-int8, a CTranslate2 int8 conversion of
# facebook/nllb-200-distilled-600M, licensed CC BY-NC 4.0 (non-commercial use only). Pinned to one
# revision so the hashes below stay valid.
set -euo pipefail

target="${1:?usage: $0 <target directory>}"
revision=302d78f00e6fdb50a1064059df7c392b735e9d05
base="https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8/resolve/${revision}"

files=(
  "0c2f6fa2057c7264d052fb4a62ba3476eeae70487acddfa8e779a53a00cbf44c  config.json"
  "a132a83330f45514c2476eb81d1d69b3c41762264d16ce0a7ea982e5d6c728e5  shared_vocabulary.txt"
  "e316b82de11d0f951f370943b3c438311629547285129b0b81dadabd01bca665  tokenizer.json"
  "ed1beaf75134de7505315a5223162f56acff397eff6b50638a500d3936fe707b  model.bin"
)

mkdir -p "${target}"
for entry in "${files[@]}"; do
  name="${entry##* }"
  if [[ ! -f "${target}/${name}" ]]; then
    curl --fail --location --retry 4 --silent --show-error \
      --output "${target}/${name}.part" "${base}/${name}"
    mv "${target}/${name}.part" "${target}/${name}"
  fi
done

(cd "${target}" && printf '%s\n' "${files[@]}" | sha256sum --check --strict)
echo "Translation model ready in ${target}. Set RUMOUR_TRANSLATION_DIR=${target}."
