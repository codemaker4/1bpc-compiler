from emulator.onebpc_emulator import Onebpc_Emulator
from compiler.memory_map import Memory_Map, NoteType
from compiler.compiler import get_output
import sys
import os


class Emulator_UI:
    def __init__(self,
                 memory_map: Memory_Map,
                 display_width: int = 80,
                 bit_chars: tuple[str, str] = ("0", "1")):
        self._memory_map = memory_map
        self._display_width = display_width
        self._bit_chars = bit_chars

        self._emulator = Onebpc_Emulator()

        self._emulator_outputs: list[list[int]] = []
        self._emulator._on_output_trigger = \
            self._register_emulator_output

        self._rom_address_scroll_pos: int = 0

        self.load_memory_map(memory_map)

    def reset(self):
        self._emulator.reset()
        self._emulator_outputs = []
        self._rom_address_scroll_pos = 0

    def load_memory_map(self, memory_map: Memory_Map):
        self.reset()
        self._memory_map = memory_map
        self._emulator.rom.import_data(
            self._memory_map.export_binary_as_ints()
        )
        self._beautified_code: list[str] = get_output(
            self._memory_map,
            show_labels=True,
            note_level=NoteType.COMMENT,
            spread_notes=False,
            add_address_numbers=True,
            show_token_src=True,
            add_token_notes=True,
            use_hashtags=self._bit_chars == ("-", "#"),
        ).splitlines()

    def _register_emulator_output(self, output: list[int]):
        self._emulator_outputs.append(output)

    def _draw_ram(self) -> list[str]:
        assert self._emulator.ram._total_size == 256, \
            "Emulator UI memory drawing only supports 256 bytes of RAM."
        assert self._emulator.ram._io_bit_width == 16, \
            "Emulator UI memory drawing only supports 16-bit I/O values."
        left = [f"{i:02X}" for i in range(0, 256 - 16, 16)]
        left_width = len(left[0])

        lines = []

        lines.append(f"{" " * left_width} | FEDCBA9876543210")
        lines.append("-" * (left_width + 3 + 16))

        io_out_line = f"{" " * (left_width - 1)}^ | "
        for bit_index in range(16):
            bit_value = self._emulator.ram.read_io_output(bit_index)
            io_out_line += self._bit_chars[bit_value]
        lines.append(io_out_line)

        io_in_line = f"{" " * (left_width - 1)}v | "
        for bit_index in range(16):
            bit_value = self._emulator.ram.read_io_input(bit_index)
            io_in_line += self._bit_chars[bit_value]
        lines.append(io_in_line)

        lines.append("-" * (left_width + 3 + 16))

        for row in range(16):
            line = f"{left[row]} | "
            for col in range(16):
                address = row * 16 + col
                bit_value = self._emulator.ram.read_byte(address)
                line += self._bit_chars[bit_value]
            lines.append(line)

        return lines

    def _draw_registers(self) -> list[str]:
        assert self._emulator.register_a.bit_width == 8, \
            "Emulator UI register drawing only supports 8-bit registers."
        assert self._emulator.register_b.bit_width == 8, \
            "Emulator UI register drawing only supports 8-bit registers."
        assert self._emulator.register_c.bit_width == 8, \
            "Emulator UI register drawing only supports 8-bit registers."
        assert self._emulator.part_step_counter.bit_width == 4, \
            "Emulator UI register drawing only supports 4-bit step counter."
        assert self._emulator.program_counter.bit_width == 10, \
            "Emulator UI register drawing only supports 10-bit program counter."

        lines = []

        lines.append(f"A: 0x{self._emulator.register_a.value:02X} "
                     f"({self._emulator.register_a.value:03d})")
        lines.append(f"B: 0x{self._emulator.register_b.value:02X} "
                     f"({self._emulator.register_b.value:03d})")
        lines.append(f"C: 0x{self._emulator.register_c.value:02X} "
                     f"({self._emulator.register_c.value:03d})")
        lines.append(f"S: {self._emulator.part_step_counter:02d}")
        lines.append(f"PC: 0x{self._emulator.program_counter.value:03X} "
                     f"({self._emulator.program_counter.value:04d})")

        flags = f"C: {'1' if self._emulator.carry_flag else '0'}, "
        flags += f"I: {'1' if self._emulator.input_flag else '0'}, "
        flags += f"W: {'1' if self._emulator.waiting_for_input else '0'}, "
        flags += f"H: {'0' if self._emulator.running else '1'}"
        lines.append(f"Flags: {flags}")

        return lines

    def _draw_emulator_outputs(self, lines: int) -> list[str]:
        output_lines = []
        total_outputs = len(self._emulator_outputs)
        for output_index in range(total_outputs - lines, total_outputs):
            if output_index < 0:
                output_lines.append("")
            else:
                data = "".join(str(bit) for bit in
                               self._emulator_outputs[output_index])
                data_int = int(data, 2)
                data = data.replace('0', self._bit_chars[0])
                data = data.replace('1', self._bit_chars[1])
                output = f"{output_index:04d}: {data} 0x{data_int:04X} " \
                         f"({data_int:05d})"
                output_lines.append(output)
        return output_lines

    def _draw_rom_address(self, address: int) -> str | None:
        if address < 0 or address >= self._emulator.rom.total_size:
            return None

        return self._beautified_code[address]

    def _draw_rom(self,
                  height: int,
                  margin_top: int,
                  margin_bottom: int) -> list[str]:
        start_height = margin_top
        end_height = height - margin_bottom - 1

        if end_height - start_height + 1 <= 0:
            raise ValueError("Not enough height to draw ROM.")

        emulator_address = self._emulator.program_counter.value

        if emulator_address < self._rom_address_scroll_pos:
            self._rom_address_scroll_pos = emulator_address

        if emulator_address > self._rom_address_scroll_pos + (
                end_height - start_height):
            self._rom_address_scroll_pos = emulator_address - (
                end_height - start_height)

        if self._rom_address_scroll_pos + height > \
                self._emulator.rom.total_size:
            self._rom_address_scroll_pos = \
                self._emulator.rom.total_size - height

        if self._rom_address_scroll_pos < 0:
            self._rom_address_scroll_pos = 0

        lines = []

        for line_index in range(self._rom_address_scroll_pos,
                                self._rom_address_scroll_pos + height):
            rom_line = self._draw_rom_address(line_index)
            if rom_line is None:
                rom_line = ""
            if line_index == emulator_address:
                rom_line = "->" + rom_line
            else:
                rom_line = "  " + rom_line
            lines.append(rom_line)

        return lines

    @staticmethod
    def _draw_box(name: str, content_lines: list[str],
                  width: int | None = None,
                  left_border: bool = True,
                  right_border: bool = True,
                  bottom_border: bool = True) -> list[str]:
        if width is None:
            inner_width = max(len(line) for line in content_lines)
        else:
            inner_width = width
            inner_width -= 2 if left_border else 1
            inner_width -= 2 if right_border else 1

        lbc = '| ' if left_border else ' '
        rbc = ' |' if right_border else ' '

        lines = []
        title_line = f"-[ {name}: ]".ljust(inner_width + 2, '-')
        if left_border:
            title_line = '-' + title_line
        if right_border:
            title_line += '-'
        lines.append(title_line)

        for content_line in content_lines:
            if len(content_line) > inner_width:
                content_line = content_line[:inner_width - 3] + "..."
            line = f"{lbc}{content_line.ljust(inner_width)}{rbc}"
            lines.append(line)

        if bottom_border:
            bottom_line = '-' * (inner_width + 2)
            if left_border:
                bottom_line = '-' + bottom_line
            if right_border:
                bottom_line += '-'
            lines.append(bottom_line)

        return lines

    def _draw_emulator_view(self, bottom_border: bool = False) -> list[str]:
        ram = self._draw_ram()
        registers = self._draw_registers()
        outputs = self._draw_emulator_outputs(lines=8)

        max_width = max(len(line) for line in ram + registers + outputs)

        max_width += 4

        combined_lines = []
        combined_lines += self._draw_box(
            name="RAM",
            content_lines=ram,
            width=max_width,
            bottom_border=False,
        )
        combined_lines += self._draw_box(
            name="Registers",
            content_lines=registers,
            width=max_width,
            bottom_border=False,
        )
        combined_lines += self._draw_box(
            name="Outputs",
            content_lines=outputs,
            width=max_width,
            bottom_border=bottom_border,
        )

        rom_lines = self._draw_rom(
            height=len(combined_lines) - 2,
            margin_top=10,
            margin_bottom=10,
        )

        rom_box_lines = self._draw_box(
            name="ROM",
            content_lines=rom_lines,
            width=self._display_width - len(combined_lines[0]) - 3,
            left_border=False,
            bottom_border=bottom_border,
        )

        for i in range(1, len(combined_lines) - 1):
            combined_lines[i] += rom_box_lines[i]

        return combined_lines

    @staticmethod
    def _get_input_char_if_available() -> str | None:
        if os.name == 'nt':  # Windows
            import msvcrt
            if msvcrt.kbhit():
                return msvcrt.getch().decode('utf-8')
            else:
                return None
        else:  # Unix/Linux/Mac
            import select
            import tty
            import termios
            dr, dw, de = select.select([sys.stdin], [], [], 0)
            if dr:
                old_settings = termios.tcgetattr(sys.stdin)
                try:
                    tty.setraw(sys.stdin.fileno())
                    return sys.stdin.read(1)
                finally:
                    termios.tcsetattr(
                        sys.stdin, termios.TCSADRAIN, old_settings)
            else:
                return None


if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(
        description="1bpc Emulator Command-Line Interface"
    )
    parser.add_argument(
        "rom_file",
        type=str,
        help="Path to the memory map json file to load into the emulator."
    )
    parser.add_argument(
        "--display-width",
        type=int,
        default=80,
        help="Width of the emulator display in characters."
    )
    parser.add_argument(
        "--bit-chars",
        type=str,
        nargs=2,
        default=("0", "1"),
        help="Characters to represent 0 and 1 bits respectively."
    )

    args = parser.parse_args()

    try:
        with open(args.rom_file, 'r') as f:
            memory_map_file = f.read()
    except Exception as e:
        raise RuntimeError(
            f"Failed to load memory map from file '{args.rom_file}': {e}"
        ) from e

    memory_map = Memory_Map.from_json(memory_map_file)

    emulator_ui = Emulator_UI(
        memory_map=memory_map,
        display_width=args.display_width,
        bit_chars=tuple(args.bit_chars),
    )

    while True:
        