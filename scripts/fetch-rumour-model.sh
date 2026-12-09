#!/usr/bin/env bash
# Download the LaBSE sentence encoder used by the rumour check and verify every file's hash.
#
#   scripts/fetch-rumour-model.sh /srv/electraguard/rumour-model
#   export RUMOUR_MODEL_DIR=/srv/electraguard/rumour-model
#
# About 485 MB. Source: Xenova/LaBSE, an int8 ONNX export of sentence-transformers/LaBSE
# (Apache License 2.0), pinned to one revision so the hashes below stay valid.
set -euo pipefail

target="${1:?usage: $0 <target directory>}"
revision=147002d501fc76ecd313c631999ea796520fea74
base="https://huggingface.co/Xenova/LaBSE/resolve/${revision}"

files=(
  "09216b42d2697b7b4a26ac05ff09ba8bf52dc19b896c5ceee8bbff9f39055322  tokenizer.json"
  "bab57c9b7a4956c5105dd94f49606da285e346ad744d54e73126f6a97a19958e  config.json"
  "2d209704455c8e5718dbef9c46ca22c823eb35256b74b4122d90845310c7ef82  onnx/model_quantized.onnx"
)

mkdir -p "${target}/onnx"
for entry in "${files[@]}"; do
  name="${entry##* }"
  if [[ ! -f "${target}/${name}" ]]; then
    curl --fail --location --retry 4 --silent --show-error \
      --output "${target}/${name}.part" "${base}/${name}"
    mv "${target}/${name}.part" "${target}/${name}"
  fi
done

(cd "${target}" && printf '%s\n' "${files[@]}" | sha256sum --check --strict)
echo "Rumour model ready in ${target}. Set RUMOUR_MODEL_DIR=${target}."
