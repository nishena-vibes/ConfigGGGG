"""CLI-ассемблер УВМ (вариант №26): разбор YAML, IR и машинный код."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import yaml

INSTRUCTION_SIZE = 5
BITS_PER_BYTE = 8
HEX_WIDTH = 2

# (код операции A, ((имя_поля, младший_бит, ширина_бит), ...))
FIELD_LAYOUTS: dict[str, tuple[int, tuple[tuple[str, int, int], ...]]] = {
    "load_const": (
        1,
        (("B", 3, 6), ("C", 9, 20)),
    ),
    "load_mem": (
        0,
        (("B", 3, 10), ("C", 13, 6), ("D", 19, 6)),
    ),
    "store_mem": (
        3,
        (("B", 3, 6), ("C", 9, 6), ("D", 15, 10)),
    ),
    "bit_not": (
        7,
        (("B", 3, 6), ("C", 9, 27)),
    ),
}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Разбирает аргументы командной строки ассемблера."""
    parser = argparse.ArgumentParser(
        description="Ассемблер УВМ (вариант №26)"
    )
    parser.add_argument(
        "source", type=Path, help="Путь к исходному YAML-файлу"
    )
    parser.add_argument(
        "output", type=Path, help="Путь к двоичному файлу"
    )
    parser.add_argument(
        "-t",
        "--test",
        action="store_true",
        help="Режим тестирования (вывод IR и байтов)",
    )
    return parser.parse_args(argv)


def _parse_int(value: Any, field: str) -> int:
    """Проверяет и возвращает неотрицательное целое значение поля."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(
            f"Поле '{field}' должно быть неотрицательным целым числом"
        )
    return value


def parse_instruction(raw: Any, index: int) -> dict[str, int | str]:
    """Преобразует одну YAML-инструкцию во внутреннее представление."""
    if not isinstance(raw, dict) or "op" not in raw:
        raise ValueError(
            f"Инструкция #{index}: ожидался словарь с ключом 'op'"
        )
    op = raw["op"]
    if not isinstance(op, str) or op not in FIELD_LAYOUTS:
        raise ValueError(
            f"Инструкция #{index}: неизвестная операция '{op}'"
        )
    opcode, specs = FIELD_LAYOUTS[op]
    ir: dict[str, int | str] = {"op": op, "A": opcode}
    for field_name, _, _ in specs:
        key = field_name.lower()
        if key not in raw:
            raise ValueError(
                f"Инструкция #{index} ({op}): отсутствует поле '{key}'"
            )
        ir[field_name] = _parse_int(raw[key], key)
    return ir


def assemble_to_ir(source_path: Path) -> list[dict[str, int | str]]:
    """Читает YAML-программу и формирует список инструкций в IR."""
    data = yaml.safe_load(source_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("program"), list):
        raise ValueError("Корневой YAML должен содержать список 'program'")
    return [
        parse_instruction(item, idx)
        for idx, item in enumerate(data["program"], start=1)
    ]


def _pack_field(value: int, offset: int, width: int, op: str, field: str) -> int:
    """Проверяет ширину поля и возвращает сдвинутую битовую маску."""
    max_val = (1 << width) - 1
    if value > max_val:
        raise ValueError(
            f"Операция '{op}', поле '{field}': значение {value} "
            f"превышает максимум {max_val} ({width} бит)"
        )
    return value << offset


def encode_instruction(inst: dict[str, int | str]) -> bytes:
    """Упаковывает одну инструкцию из IR в 5 байт little-endian."""
    op = str(inst["op"])
    opcode, specs = FIELD_LAYOUTS[op]
    word = opcode
    for field_name, offset, width in specs:
        val = int(inst[field_name])
        word |= _pack_field(val, offset, width, op, field_name)
    return word.to_bytes(INSTRUCTION_SIZE, byteorder="little", signed=False)


def assemble_to_bytes(
    instructions: list[dict[str, int | str]]
) -> list[bytes]:
    """Переводит список инструкций IR в список 5-байтовых команд."""
    return [encode_instruction(inst) for inst in instructions]


def format_ir(instructions: list[dict[str, int | str]]) -> str:
    """Форматирует внутреннее представление в вид полей и значений."""
    lines: list[str] = []
    for idx, inst in enumerate(instructions, start=1):
        fields = ", ".join(
            f"{k}={v}" for k, v in inst.items() if k != "op"
        )
        lines.append(f"[{idx}] {inst['op']}: {fields}")
    return "\n".join(lines)


def format_bytes(chunks: list[bytes]) -> str:
    """Форматирует машинный код в виде байтовых последовательностей."""
    lines: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        hex_bytes = ", ".join(
            f"0x{b:0{HEX_WIDTH}X}" for b in chunk
        )
        lines.append(f"[{idx}] {hex_bytes}")
    return "\n".join(lines)


def write_binary(output_path: Path, chunks: list[bytes]) -> None:
    """Записывает машинный код в двоичный выходной файл."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(b"".join(chunks))


def main(argv: list[str] | None = None) -> int:
    """Точка входа CLI-ассемблера."""
    args = parse_args(argv)
    try:
        ir = assemble_to_ir(args.source)
        chunks = assemble_to_bytes(ir)
        write_binary(args.output, chunks)
    except (OSError, yaml.YAMLError, ValueError) as exc:
        print(f"Ошибка ассемблирования: {exc}", file=sys.stderr)
        return 1

    print(f"Ассемблировано команд: {len(chunks)}")
    if args.test:
        print(format_ir(ir))
        print(format_bytes(chunks))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
