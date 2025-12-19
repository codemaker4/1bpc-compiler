from emulator.rom import Rom
from emulator.ram import Ram
from emulator.register import Register
from emulator.instruction import Instruction
from emulator.onebpc_instructions import INSTRUCTION_SET
from typing import Callable


class Onebpc_Emulator:
    INSTRUCTION_BIT_WIDTH = 10
    IO_BIT_WIDTH = 16
    RAM_BIT_WIDTH = 8
    STEP_COUNTER_BIT_WIDTH = 4

    def __init__(
            self,
            instruction_rom_address_width: int = 10,
            on_output_trigger: Callable[[list[int]], None] | None = None
    ):
        self._instruction_rom_address_width = instruction_rom_address_width
        self._on_output_trigger = on_output_trigger

        self.rom = Rom(
            address_bit_width=instruction_rom_address_width,
            data_bit_width=self.INSTRUCTION_BIT_WIDTH,
        )

        self.ram = Ram(
            address_bit_width=self.RAM_BIT_WIDTH,
            io_bit_width=self.IO_BIT_WIDTH,
        )

        self.register_a = Register(bit_width=self.RAM_BIT_WIDTH)
        self.register_b = Register(bit_width=self.RAM_BIT_WIDTH)
        self.register_c = Register(bit_width=self.RAM_BIT_WIDTH)
        self.program_counter = Register(
            bit_width=self._instruction_rom_address_width)
        self.part_step_counter = Register(
            bit_width=self.STEP_COUNTER_BIT_WIDTH)

        self._input_flag = False
        self._waiting_for_input_callback: Callable[[]] | None = None
        self.running = False
        self.carry_flag = False

        self._current_instruction: Instruction | None = None

    def reset(self):
        self.rom.reset()
        self.ram.reset()
        self.register_a.reset()
        self.register_b.reset()
        self.register_c.reset()
        self.program_counter.reset()
        self._input_flag = False
        self._waiting_for_input_callback = None
        self.running = False
        self.carry_flag = False
        self._current_instruction = None

    @property
    def instruction_rom_address_width(self) -> int:
        return self._instruction_rom_address_width

    @property
    def on_output_trigger(self) -> Callable[[list[int]], None] | None:
        return self._on_output_trigger

    @on_output_trigger.setter
    def on_output_trigger(self, callback: Callable[[list[int]], None] | None):
        self._on_output_trigger = callback

    @property
    def input_flag(self) -> bool:
        return self._input_flag

    def trigger_input(self):
        self._input_flag = True
        self._trigger_input_callback_if_needed()

    def clear_input_flag(self):
        self._input_flag = False

    @property
    def waiting_for_input(self) -> bool:
        return self._waiting_for_input_callback is not None

    @property
    def waiting_for_input_callback(self) -> Callable[[]] | None:
        return self._waiting_for_input_callback

    @waiting_for_input_callback.setter
    def waiting_for_input_callback(self, callback: Callable[[]] | None):
        self._waiting_for_input_callback = callback

    def _trigger_input_callback_if_needed(self) -> bool:
        if self._waiting_for_input_callback is None:
            return False
        if not self._input_flag:
            return False
        self._waiting_for_input_callback()
        self._waiting_for_input_callback = None
        self._input_flag = False
        return True

    def trigger_output(self):
        if self._on_output_trigger is not None:
            self._on_output_trigger(self.ram.export_io_output())
        else:
            print("Output triggered, but no callback is set.")
            print("Output data:", self.ram.export_io_output())

    def read_current_rom_data(self) -> int:
        address = self.program_counter.value
        return self.rom.read_word(address)

    def read_current_rom_word(self) -> str:
        instruction_value = self.read_current_rom_data()
        return format(instruction_value, f'0{self.INSTRUCTION_BIT_WIDTH}b')

    def read_ram_a(self) -> int:
        return self.ram.read_byte(self.register_a.value)

    def read_ram_b(self) -> int:
        return self.ram.read_byte(self.register_b.value)

    def write_ram_c(self, value: int):
        self.ram.write_byte(self.register_c.value, value)

    def step(self) -> bool:
        if self.running is False:
            return False

        if self.waiting_for_input:
            return self._trigger_input_callback_if_needed()

        if self._current_instruction is None:
            instruction_word = self.read_current_rom_word()
            new_instruction = INSTRUCTION_SET.instantiate_instruction(
                instruction_word, self)
            if new_instruction is None:
                raise RuntimeError(
                    f"Unknown instruction opcode: "
                    f"{instruction_word} at address "
                    f"{self.program_counter.value}")
            self._current_instruction = new_instruction

        self._current_instruction.step()
        return True

    def step_entire_instruction(self) -> bool:
        last_step_result = True
        while last_step_result:
            last_step_result = self.step()
            if self._current_instruction is None:
                break
        return last_step_result


if __name__ == "__main__":
    import sys
    import os
    import re

    if len(sys.argv) != 2:
        sys.stderr.write(
            "Usage: python onebpc_emulator.py <path_to_compiled_program>, "
            "where <path_to_compiled_program> is a text file containing the "
            "10-bit binary words of the compiled program, one per line.\n")
        exit(1)

    compiled_program_path = sys.argv[1]
    try:
        with open(compiled_program_path, 'r') as f:
            compiled_program_lines = f.readlines()
    except FileNotFoundError:
        sys.stderr.write(
            f"Error: File not found: {compiled_program_path}\n")
        exit(1)
    except Exception as e:
        sys.stderr.write(
            f"Error: Could not read file {compiled_program_path}: {e}\n")
        exit(1)

    compiled_program_data = []
    for line in compiled_program_lines:
        line = line.strip()
        if len(line) == 0:
            continue
        if len(line) != Onebpc_Emulator.INSTRUCTION_BIT_WIDTH:
            sys.stderr.write(
                f"Error: '{line}' is not "
                f"{Onebpc_Emulator.INSTRUCTION_BIT_WIDTH} bits long.\n")
            exit(1)
        try:
            word_value = int(line, 2)
        except ValueError:
            sys.stderr.write(
                f"Error: Invalid binary word in compiled program: '{line}'\n")
            exit(1)
        compiled_program_data.append(word_value)

    def get_input_if_available():
        if os.name == 'nt':  # Windows
            import msvcrt
            if msvcrt.kbhit():
                return sys.stdin.readline().strip()
            else:
                return None
        else:  # Unix/Linux/Mac
            import select
            dr, dw, de = select.select([sys.stdin], [], [], 0)
            if dr:
                return sys.stdin.readline().strip()
            else:
                return None

    emulator = Onebpc_Emulator()
    emulator.rom.import_data(compiled_program_data)

    output_was_triggered = False

    def output_callback(output_data: list[int]):
        sys.stdout.write("".join(str(bit) for bit in output_data) + "\n")
        sys.stdout.flush()
        global output_was_triggered
        output_was_triggered = True

    emulator.on_output_trigger = output_callback
    emulator.running = True

    while emulator.running:
        input_data = get_input_if_available()
        if input_data is None:
            emulator.step()
            continue

        match_input_data = re.fullmatch(r'([i|it])([01]{16})', input_data)
        # <bin data> = set input bits and trigger input
        # i<bin data> = set input bits without triggering input
        # it<bin data> = set input bits and trigger input
        if match_input_data:
            binary_str = match_input_data.group(2)
            try:
                emulator.ram.import_io_input(
                    [int(bit) for bit in binary_str])
            except ValueError:
                sys.stderr.write(
                    f"Error: Invalid input data: '{binary_str}'\n")
                exit(1)
            if len(match_input_data.group(1)) == 0 or \
                    't' in match_input_data.group(1):
                emulator.trigger_input()
            continue

        match_input_trigger = re.fullmatch(r'[t|trigger]', input_data)
        # t or trigger = trigger input with current input bits
        if match_input_trigger:
            emulator.trigger_input()
            continue

        match_wait_n_steps = re.fullmatch(r'[w|wait](\d+)', input_data)
        # w<n> = wait n steps
        if match_wait_n_steps:
            try:
                n_steps = int(match_wait_n_steps.group(1))
            except ValueError:
                sys.stderr.write(
                    f"Error: Invalid number of steps to wait: "
                    f"'{match_wait_n_steps.group(1)}'\n")
                exit(1)
            for _ in range(n_steps):
                if not emulator.step():
                    break
            continue

        match_wait_output = re.fullmatch(r'[wo|wait_output]', input_data)
        # wo or wait_output = wait until next output is triggered
        if match_wait_output:
            output_was_triggered = False
            while not output_was_triggered and emulator.running:
                if emulator.waiting_for_input:
                    sys.stderr.write(
                        "1bpc is waiting for input while emulator is "
                        "waiting for output, which is a deadlock.")
                    exit(1)
                emulator.step()
            continue

        sys.stderr.write(f"Error: Unrecognized input command: '{input_data}'\n")
        exit(1)

    exit(0)
