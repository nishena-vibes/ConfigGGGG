"""CLI-интерпретатор УВМ (вариант №26): цикл исполнения и CSV-дамп."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from src.asm import FIELD_LAYOUTS, INSTRUCTION_SIZE

REG_COUNT = 64
MEM_SIZE = 65536
AMOUNT_OF_PARTS = 2
OPCODE_TO_SPEC: dict[int, tuple[str, tuple[tuple[str, int, int], ...]]] = {
    opcode: (op, specs) for op, (opcode, specs) in FIELD_LAYOUTS.items()
}


def parse_range(raw: str) -> tuple[int, int]:
    """Разбирает диапазон адресов вида 'start:end'."""
    parts = raw.split(":")
    if len(parts) != AMOUNT_OF_PARTS:
        raise ValueError("Диапазон адресов должен быть в формате 'start:end'")
    start, end = int(parts[0]), int(parts[1])
    if start < 0 or end < start or end >= MEM_SIZE:
        raise ValueError(f"Некорректный диапазон адресов: {raw}")
    return start, end


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Разбирает аргументы командной строки интерпретатора."""
    parser = argparse.ArgumentParser(
        description="Интерпретатор УВМ (вариант №26)"
    )
    parser.add_argument("binary", type=Path, help="Путь к бинарному файлу")
    parser.add_argument("dump", type=Path, help="Путь к CSV-файлу дампа")
    parser.add_argument(
        "mem_range", type=str, help="Диапазон адресов памяти 'start:end'"
    )
    return parser.parse_args(argv)


def decode_instruction(chunk: bytes) -> dict[str, int | str]:
    """Декодирует 5-байтную команду little-endian в IR."""
    if len(chunk) != INSTRUCTION_SIZE:
        raise ValueError(f"Ожидалась команда длиной {INSTRUCTION_SIZE} байт")
    word = int.from_bytes(chunk, byteorder="little", signed=False)
    opcode = word & 0b111
    if opcode not in OPCODE_TO_SPEC:
        raise ValueError(f"Неизвестный код операции A={opcode}")
    op_name, specs = OPCODE_TO_SPEC[opcode]
    inst: dict[str, int | str] = {"op": op_name, "A": opcode}
    for field_name, offset, width in specs:
        mask = (1 << width) - 1
        inst[field_name] = (word >> offset) & mask
    return inst


class VirtualMachine:
    """Модель УВМ с объединённым массивом памяти и банком регистров."""

    def __init__(self, mem_size: int = MEM_SIZE) -> None:
        """Инициализирует память, регистры и счётчик команд."""
        self.memory: list[int] = [0] * mem_size
        self.regs: list[int] = [0] * REG_COUNT
        self.pc: int = 0

    def load_program(self, data: bytes) -> None:
        """Загружает байтовый код программы в начало объединённой памяти."""
        if len(data) % INSTRUCTION_SIZE != 0:
            raise ValueError("Размер бинарного файла не кратен 5 байтам")
        if len(data) > len(self.memory):
            raise ValueError("Программа не помещается в память УВМ")
        for idx, byte in enumerate(data):
            self.memory[idx] = byte

    def _check_addr(self, addr: int) -> None:
        """Проверяет допустимость адреса памяти."""
        if addr < 0 or addr >= len(self.memory):
            raise IndexError(f"Выход за пределы памяти: адрес {addr}")

    def _exec_bit_not(self, inst: dict[str, int | str]) -> None:
        """Выполняет унарную операцию побитового НЕ: mem[C] = ~reg[B]."""
        reg_b = int(inst["B"])
        mem_c = int(inst["C"])
        self._check_reg(reg_b)
        self._check_addr(mem_c)
        self.memory[mem_c] = ~self.regs[reg_b]

    def _check_reg(self, reg: int) -> None:
        """Проверяет допустимость номера регистра."""
        if reg < 0 or reg >= len(self.regs):
            raise IndexError(f"Неверный номер регистра: {reg}")

    def step(self, inst: dict[str, int | str]) -> None:
        """Выполняет одну декодированную инструкцию."""
        op = inst["op"]
        if op == "load_const":
            reg_b = int(inst["B"])
            const_c = int(inst["C"])
            self._check_reg(reg_b)
            self.regs[reg_b] = const_c
        elif op == "load_mem":
            offset_b = int(inst["B"])
            reg_c = int(inst["C"])
            reg_d = int(inst["D"])
            self._check_reg(reg_c)
            self._check_reg(reg_d)
            addr = self.regs[reg_c] + offset_b
            self._check_addr(addr)
            self.regs[reg_d] = self.memory[addr]
        elif op == "store_mem":
            reg_b = int(inst["B"])
            reg_c = int(inst["C"])
            offset_d = int(inst["D"])
            self._check_reg(reg_b)
            self._check_reg(reg_c)
            addr = self.regs[reg_c] + offset_d
            self._check_addr(addr)
            self.memory[addr] = self.regs[reg_b]
        elif op == "bit_not":
            self._exec_bit_not(inst)
        else:
            raise ValueError(f"Неподдерживаемая операция: {op}")

    def run(self, program_len: int) -> None:
        """Запускает цикл выборки-декодирования-исполнения."""
        self.pc = 0
        while self.pc + INSTRUCTION_SIZE <= program_len:
            raw = bytes(self.memory[self.pc : self.pc + INSTRUCTION_SIZE])
            self.pc += INSTRUCTION_SIZE
            inst = decode_instruction(raw)
            self.step(inst)


def write_dump_csv(
    dump_path: Path, memory: list[int], start: int, end: int
) -> None:
    """Сохраняет диапазон ячеек памяти в CSV-файл."""
    dump_path.parent.mkdir(parents=True, exist_ok=True)
    with dump_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["address", "value"])
        for addr in range(start, end + 1):
            writer.writerow([addr, memory[addr]])


def main(argv: list[str] | None = None) -> int:
    """Точка входа CLI-интерпретатора."""
    args = parse_args(argv)
    try:
        start, end = parse_range(args.mem_range)
        program = args.binary.read_bytes()
        vm = VirtualMachine()
        vm.load_program(program)
        vm.run(len(program))
        write_dump_csv(args.dump, vm.memory, start, end)
    except (OSError, ValueError, IndexError, NotImplementedError) as exc:
        print(f"Ошибка выполнения: {exc}", file=sys.stderr)
        return 1
    return 0




if __name__ == "__main__":
    raise SystemExit(main())
