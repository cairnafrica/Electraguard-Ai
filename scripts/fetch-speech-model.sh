#!/usr/bin/env bash
# Download the MMS-TTS voices used to read approved rumour answers aloud and verify every file's hash.
#
#   scripts/fetch-speech-model.sh /srv/electraguard/speech-model
#   export RUMOUR_SPEECH_DIR=/srv/electraguard/speech-model
#
# About 77 MB (two voices, English and Yoruba). Source: Xenova/mms-tts-eng and Xenova/mms-tts-yor, ONNX
# conversions (int8) of facebook/mms-tts-eng and facebook/mms-tts-yor, licensed CC BY-NC 4.0
# (non-commercial use only). Each is pinned to one revision so the hashes below stay valid.
set -euo pipefail

target="${1:?usage: $0 <target directory>}"

fetch_voice() {
  local folder="$1" repository="$2" revision="$3" model_hash="$4"
  shift 4
  local base="https://huggingface.co/${repository}/resolve/${revision}"
  local files=("$model_hash  model.onnx" "$@")
  mkdir -p "${target}/${folder}"
  for entry in "${files[@]}"; do
    name="${entry##* }"
    remote="${name}"
    [[ "${name}" == "model.onnx" ]] && remote="onnx/model_quantized.onnx"
    if [[ ! -f "${target}/${folder}/${name}" ]]; then
      curl --fail --location --retry 4 --silent --show-error \
        --output "${target}/${folder}/${name}.part" "${base}/${remote}"
      mv "${target}/${folder}/${name}.part" "${target}/${folder}/${name}"
    fi
  done
  (cd "${target}/${folder}" && printf '%s\n' "${files[@]}" | sha256sum --check --strict)
}

fetch_voice eng Xenova/mms-tts-eng 3f8955a2adbd6487ce57420620d4916de22b9dac \
  13cf610a20d9bec7d8948801ab073a65d85bf65b793927e3243f6fbf367cd0a5 \
  "57ec08764d2b37808462757cffc38125abdcc60ffc253aac30a36cc9ae63372e  config.json" \
  "304f7e71c40d601f9b89d81904609512eebe96b2a941f0a251fc0c9f397bcc45  vocab.json" \
  "f0b81ebfd014d109e4467fc3cfa15adab2bf1c09052313ad1b2d2771b3ddf287  tokenizer_config.json"

fetch_voice yor Xenova/mms-tts-yor f6e0fa5aa1e68fb3537e1e2cd2dc5a34b64717a8 \
  054b5410d61aaf9709b782ede793d55c23c8ed90311ad26946b0a727fcc0b7f8 \
  "b0b83796361e96fb6ead926f2ad03a9fe0019b1485c0aee237ccb08d6eef8886  config.json" \
  "2f95ef547f1aec1cabb7afd18c4a991c6dd4d504211fb86e5cca02decec996cf  vocab.json" \
  "bacb83ca59b09e464c15ca36dbe1dad16ebe1aa7dde5aa44f5a7b95d3dbbac71  tokenizer_config.json"

echo "Speech voices ready in ${target}. Set RUMOUR_SPEECH_DIR=${target}."
