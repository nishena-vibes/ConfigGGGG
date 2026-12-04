"""CLI-ассемблер УВМ (вариант №26): разбор YAML и перевод в IR."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import yaml

OP_SPECS: dict[str, tuple[int, tuple[str, ...]]] = {
    "load_const": (1, ("b", "c")),
    "load_mem": (0, ("b", "c", "d")),
    "store_mem": (3, ("b", "c", "d")),
    "bit_not": (7, ("b", "c")),
}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Разбирает аргументы командной строки ассемблера."""
    parser = argparse.ArgumentParser(
        description="Ассемблер УВМ (вариант №26)"
    )
    parser.add_argument("source", type=Path, help="Путь к исходному YAML-файлу")
    parser.add_argument("output", type=Path, help="Путь к двоичному файлу")
    parser.add_argument(
        "-t",
        "--test",
        action="store_true",
        help="Режим тестирования (вывод внутреннего представления)",
    )
    return parser.parse_args(argv)


def _parse_int(value: Any, field: str) -> int:
    """Проверяет и преобразует значение поля инструкции в целое число."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"Поле '{field}' должно быть целым числом")
    return value


def parse_instruction(raw: Any, index: int) -> dict[str, int | str]:
    """Преобразует одну YAML-инструкцию во внутреннее представление."""
    if not isinstance(raw, dict) or "op" not in raw:
        raise ValueError(f"Инструкция #{index}: ожидался словарь с ключом 'op'")
    op = raw["op"]
    if not isinstance(op, str) or op not in OP_SPECS:
        raise ValueError(f"Инструкция #{index}: неизвестная операция '{op}'")
    opcode, required_fields = OP_SPECS[op]
    ir: dict[str, int | str] = {"op": op, "A": opcode}
    for field in required_fields:
        if field not in raw:
            raise ValueError(
                f"Инструкция #{index} ({op}): отсутствует поле '{field}'"
            )
        ir[field.upper()] = _parse_int(raw[field], field)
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


def format_ir(instructions: list[dict[str, int | str]]) -> str:
    """Форматирует внутреннее представление в вид полей и значений."""
    lines: list[str] = []
    for idx, inst in enumerate(instructions, start=1):
        fields = ", ".join(
            f"{k}={v}" for k, v in inst.items() if k != "op"
        )
        lines.append(f"[{idx}] {inst['op']}: {fields}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Точка входа CLI-ассемблера."""
    args = parse_args(argv)
    try:
        ir = assemble_to_ir(args.source)
    except (OSError, yaml.YAMLError, ValueError) as exc:
        print(f"Ошибка ассемблирования: {exc}", file=sys.stderr)
        return 1
    if args.test:
        print(format_ir(ir))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
