#!/usr/bin/env bash
set -euo pipefail

# Usage:
#   scripts/asr_timestamp_workflow.sh cut_audio.wav workdir/asr/output_prefix [model_path]

AUDIO="${1:?cut audio wav required}"
OUT_PREFIX="${2:?output prefix required}"
MODEL="${3:-workdir/whisper_models/ggml-tiny.bin}"
WHISPER_BIN="${WHISPER_CPP_BIN:-/Users/nora_guo/Library/Python/3.9/bin/whisper-cpp}"

mkdir -p "$(dirname "$OUT_PREFIX")"
"$WHISPER_BIN" \
  -m "$MODEL" \
  -l zh -oj -ojf -osrt -otxt -ml 18 -sow \
  -of "$OUT_PREFIX" \
  "$AUDIO"

printf 'ASR SRT: %s.srt\n' "$OUT_PREFIX"
