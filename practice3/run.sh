#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"
BUILD_DIR="build"

run_spec() {
  "$PYTHON" -m src.asm tests/spec_test.yaml "$BUILD_DIR/spec.bin" --test
}

run_copy() {
  "$PYTHON" -m src.asm tests/copy_array.yaml "$BUILD_DIR/copy.bin"
  "$PYTHON" -m src.vm "$BUILD_DIR/copy.bin" "$BUILD_DIR/dump_copy.csv" 2000:2102
  cat "$BUILD_DIR/dump_copy.csv"
}

run_alu() {
  "$PYTHON" -m src.asm tests/alu_not.yaml "$BUILD_DIR/alu_not.bin"
  "$PYTHON" -m src.vm "$BUILD_DIR/alu_not.bin" "$BUILD_DIR/dump_alu_not.csv" 624:624
  cat "$BUILD_DIR/dump_alu_not.csv"
}

run_vec() {
  "$PYTHON" -m src.asm tests/vec9_not_1.yaml "$BUILD_DIR/vec9_1.bin"
  "$PYTHON" -m src.vm "$BUILD_DIR/vec9_1.bin" "$BUILD_DIR/dump_vec9_1.csv" 3000:3008
  cat "$BUILD_DIR/dump_vec9_1.csv"

  "$PYTHON" -m src.asm tests/vec9_not_2.yaml "$BUILD_DIR/vec9_2.bin"
  "$PYTHON" -m src.vm "$BUILD_DIR/vec9_2.bin" "$BUILD_DIR/dump_vec9_2.csv" 4000:4008
  cat "$BUILD_DIR/dump_vec9_2.csv"

  "$PYTHON" -m src.asm tests/vec9_not_3.yaml "$BUILD_DIR/vec9_3.bin"
  "$PYTHON" -m src.vm "$BUILD_DIR/vec9_3.bin" "$BUILD_DIR/dump_vec9_3.csv" 5000:5008
  cat "$BUILD_DIR/dump_vec9_3.csv"
}

case "${1:-vec}" in
  spec)
    run_spec
    ;;
  copy)
    run_copy
    ;;
  alu)
    run_alu
    ;;
  vec)
    run_vec
    ;;
  clean)
    rm -rf "$BUILD_DIR"
    ;;
  *)
    echo "Использование: $0 {spec|copy|alu|vec|clean}" >&2
    exit 1
    ;;
esac
