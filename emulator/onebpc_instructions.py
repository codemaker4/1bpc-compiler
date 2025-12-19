from emulator.instruction import Instruction
from emulator.instructionset import InstructionSet
from emulator.onebpc_emulator import Onebpc_Emulator
from typing import Callable


class Halt_Instruction(Instruction):
    OPCODE = "0000000000"
    NAME = "halt"

    def step(self):
        self._finish_instruction(halt=True)


class Wait_Instruction(Instruction):
    OPCODE = "0000000001"
    NAME = "halt"

    def step(self):
        self._emulator.waiting_for_input_callback = self._finish_instruction


class Trigger_Output_Instruction(Instruction):
    OPCODE = "0000000010"
    NAME = "trig out"

    def step(self):
        self._emulator.trigger_output()
        self._finish_instruction()


class Set_Carry_Instruction(Instruction):
    OPCODE = "0000000011"
    NAME = "set carry"

    def step(self):
        self._emulator.carry_flag = True
        self._finish_instruction()


class Reset_Carry_Instruction(Instruction):
    OPCODE = "0000000100"
    NAME = "reset carry"

    def step(self):
        self._emulator.carry_flag = False
        self._finish_instruction()


class Invert_Carry_Instruction(Instruction):
    OPCODE = "0000000101"
    NAME = "invert carry"

    def step(self):
        self._emulator.carry_flag = not self._emulator.carry_flag
        self._finish_instruction()


class Move_A_To_B_Instruction(Instruction):
    OPCODE = "0000000110"
    NAME = "move a>b"

    def step(self):
        self._emulator.register_b.value = self._emulator.register_a.value
        self._finish_instruction()


class Move_A_To_C_Instruction(Instruction):
    OPCODE = "0000000111"
    NAME = "move a>c"

    def step(self):
        self._emulator.register_c.value = self._emulator.register_a.value
        self._finish_instruction()


class Swap_A_B_Instruction(Instruction):
    OPCODE = "0000001000"
    NAME = "swap a b"

    def step(self):
        temp = self._emulator.register_a.value
        self._emulator.register_a.value = self._emulator.register_b.value
        self._emulator.register_b.value = temp
        self._finish_instruction()


class Swap_A_C_Instruction(Instruction):
    OPCODE = "0000001001"
    NAME = "swap a c"

    def step(self):
        temp = self._emulator.register_a.value
        self._emulator.register_a.value = self._emulator.register_c.value
        self._emulator.register_c.value = temp
        self._finish_instruction()


def do_jump(emulator: Onebpc_Emulator, condition: bool):
    emulator.program_counter.increment()
    if condition:
        address = emulator.read_current_rom_data()
        emulator.program_counter.value = address
    else:
        emulator.program_counter.increment()


class Jump_Instruction(Instruction):
    OPCODE = "0000001010"
    NAME = "jump"
    IS_JUMP = True

    def step(self):
        do_jump(self._emulator, True)
        self._finish_instruction(advance_program_counter=False)


class Jump_If_Triggered_Instruction(Instruction):
    OPCODE = "0000001011"
    NAME = "jump if trig"
    IS_JUMP = True

    def step(self):
        do_jump(self._emulator, self._emulator.input_flag)
        if self._emulator.input_flag:
            self._emulator.clear_input_flag()
        self._finish_instruction(advance_program_counter=False)


class Jump_If_A_0_Instruction(Instruction):
    OPCODE = "0000001100"
    NAME = "jump if a 0"
    IS_JUMP = True

    def step(self):
        do_jump(self._emulator, self._emulator.read_ram_a() == 0)
        self._finish_instruction(advance_program_counter=False)


class Jump_If_A_1_Instruction(Instruction):
    OPCODE = "0000001101"
    NAME = "jump if a 1"
    IS_JUMP = True

    def step(self):
        do_jump(self._emulator, self._emulator.read_ram_a() == 1)
        self._finish_instruction(advance_program_counter=False)


class Jump_If_Carry_0_Instruction(Instruction):
    OPCODE = "0000001110"
    NAME = "jump if carry 0"
    IS_JUMP = True

    def step(self):
        do_jump(self._emulator, not self._emulator.carry_flag)
        self._finish_instruction(advance_program_counter=False)


class Jump_If_Carry_1_Instruction(Instruction):
    OPCODE = "0000001111"
    NAME = "jump if carry 1"
    IS_JUMP = True

    def step(self):
        do_jump(self._emulator, self._emulator.carry_flag)
        self._finish_instruction(advance_program_counter=False)


class Add_Instruction(Instruction):
    OPCODE = "000001"
    NAME = "add"

    def __init__(self, instruction_word: str, emulator: Onebpc_Emulator):
        super().__init__(instruction_word, emulator)

        self._emulator.part_step_counter.value = self._argument_int

    def step(self):
        result = self._emulator.read_ram_a()
        result += self._emulator.read_ram_b()
        result += 1 if self._emulator.carry_flag else 0

        carry = result // 2
        result = result % 2

        self._emulator.carry_flag = carry == 1
        self._emulator.write_ram_c(result)

        self._finish_substep("abc")


class Subtract_Instruction(Instruction):
    OPCODE = "000010"
    NAME = "sub"

    def __init__(self, instruction_word: str, emulator: Onebpc_Emulator):
        super().__init__(instruction_word, emulator)

        self._emulator.part_step_counter.value = self._argument_int

    def step(self):
        a = self._emulator.read_ram_a()
        b = self._emulator.read_ram_b()
        borrow = 1 if self._emulator.carry_flag else 0

        result = a - b - borrow

        if result < 0:
            result += 2
            self._emulator.carry_flag = True
        else:
            self._emulator.carry_flag = False

        self._emulator.write_ram_c(result)

        self._finish_substep("abc")


class Move_Data_Instruction(Instruction):
    OPCODE = "000011"
    NAME = "move data"

    def __init__(self, instruction_word: str, emulator: Onebpc_Emulator):
        super().__init__(instruction_word, emulator)

        self._emulator.part_step_counter.value = self._argument_int

    def step(self):
        data = self._emulator.read_ram_a()
        self._emulator.write_ram_c(data)

        self._finish_substep("ac")


class Abstract_Binary_Logic_Instruction(Instruction):
    def __init__(self,
                 instruction_word: str,
                 emulator: Onebpc_Emulator,
                 operation: Callable[[int, int], int]):
        super().__init__(instruction_word, emulator)
        self._operation = operation

        self._emulator.part_step_counter.value = self._argument_int

    def step(self):
        a = self._emulator.read_ram_a()
        b = self._emulator.read_ram_b()
        result = self._operation(a, b)

        self._emulator.write_ram_c(result)

        self._finish_substep("abc")


class And_Instruction(Abstract_Binary_Logic_Instruction):
    OPCODE = "000100"
    NAME = "and"

    def __init__(self,
                 instruction_word: str,
                 emulator: Onebpc_Emulator):
        super().__init__(instruction_word, emulator, lambda a, b: a & b)


class Or_Instruction(Abstract_Binary_Logic_Instruction):
    OPCODE = "000101"
    NAME = "or"

    def __init__(self,
                 instruction_word: str,
                 emulator: Onebpc_Emulator):
        super().__init__(instruction_word, emulator, lambda a, b: a | b)


class Xor_Instruction(Abstract_Binary_Logic_Instruction):
    OPCODE = "000110"
    NAME = "xor"

    def __init__(self,
                 instruction_word: str,
                 emulator: Onebpc_Emulator):
        super().__init__(instruction_word, emulator, lambda a, b: a ^ b)


class Nand_Instruction(Abstract_Binary_Logic_Instruction):
    OPCODE = "000111"
    NAME = "nand"

    def __init__(self,
                 instruction_word: str,
                 emulator: Onebpc_Emulator):
        super().__init__(instruction_word, emulator, lambda a, b: 1 - (a & b))


class Nor_Instruction(Abstract_Binary_Logic_Instruction):
    OPCODE = "001000"
    NAME = "nor"

    def __init__(self,
                 instruction_word: str,
                 emulator: Onebpc_Emulator):
        super().__init__(instruction_word, emulator, lambda a, b: 1 - (a | b))


class Xnor_Instruction(Abstract_Binary_Logic_Instruction):
    OPCODE = "001001"
    NAME = "xnor"

    def __init__(self,
                 instruction_word: str,
                 emulator: Onebpc_Emulator):
        super().__init__(instruction_word, emulator, lambda a, b: 1 - (a ^ b))


class Any_Instruction(Instruction):
    OPCODE = "001010"
    NAME = "any"

    def __init__(self, instruction_word: str, emulator: Onebpc_Emulator):
        super().__init__(instruction_word, emulator)

        self._emulator.part_step_counter.value = self._argument_int

    def step(self):
        a = self._emulator.read_ram_a()

        self._emulator.carry_flag |= a == 1

        self._finish_substep("a")


class Checksum_Instruction(Instruction):
    OPCODE = "001011"
    NAME = "checksum"

    def __init__(self, instruction_word: str, emulator: Onebpc_Emulator):
        super().__init__(instruction_word, emulator)

        self._emulator.part_step_counter.value = self._argument_int

    def step(self):
        a = self._emulator.read_ram_a()

        self._emulator.carry_flag ^= a == 1

        self._finish_substep("a")


class Increment_A_Instruction(Instruction):
    OPCODE = "001100"
    NAME = "incr a"

    def __init__(self, instruction_word: str, emulator: Onebpc_Emulator):
        super().__init__(instruction_word, emulator)

        self._emulator.part_step_counter.value = self._argument_int

    def step(self):
        self._finish_substep("a")


class Increment_B_Instruction(Instruction):
    OPCODE = "001101"
    NAME = "incr b"

    def __init__(self, instruction_word: str, emulator: Onebpc_Emulator):
        super().__init__(instruction_word, emulator)

        self._emulator.part_step_counter.value = self._argument_int

    def step(self):
        self._finish_substep("b")


class Increment_C_Instruction(Instruction):
    OPCODE = "001110"
    NAME = "incr c"

    def __init__(self, instruction_word: str, emulator: Onebpc_Emulator):
        super().__init__(instruction_word, emulator)

        self._emulator.part_step_counter.value = self._argument_int

    def step(self):
        self._finish_substep("c")


class Load_Instruction(Instruction):
    OPCODE = "001111"
    NAME = "load"

    def step(self):
        bits = [1 if bit == '1' else 0 for bit in self._argument]
        bits.reverse()
        for bit in bits:
            self._emulator.write_ram_c(bit)
            self._emulator.register_c.increment()
        self._finish_instruction()


class Set_A_Instruction(Instruction):
    OPCODE = "01"
    NAME = "set a"

    def step(self):
        self._emulator.register_a.value = self._argument_int
        self._finish_instruction()


class Set_B_Instruction(Instruction):
    OPCODE = "10"
    NAME = "set b"

    def step(self):
        self._emulator.register_b.value = self._argument_int
        self._finish_instruction()


class Set_C_Instruction(Instruction):
    OPCODE = "11"
    NAME = "set c"

    def step(self):
        self._emulator.register_c.value = self._argument_int
        self._finish_instruction()


INSTRUCTION_SET = InstructionSet([
    Halt_Instruction,
    Wait_Instruction,
    Trigger_Output_Instruction,
    Set_Carry_Instruction,
    Reset_Carry_Instruction,
    Invert_Carry_Instruction,
    Move_A_To_B_Instruction,
    Move_A_To_C_Instruction,
    Swap_A_B_Instruction,
    Swap_A_C_Instruction,
    Jump_Instruction,
    Jump_If_Triggered_Instruction,
    Jump_If_A_0_Instruction,
    Jump_If_A_1_Instruction,
    Jump_If_Carry_0_Instruction,
    Jump_If_Carry_1_Instruction,
    Add_Instruction,
    Subtract_Instruction,
    Move_Data_Instruction,
    And_Instruction,
    Or_Instruction,
    Xor_Instruction,
    Nand_Instruction,
    Nor_Instruction,
    Xnor_Instruction,
    Any_Instruction,
    Checksum_Instruction,
    Increment_A_Instruction,
    Increment_B_Instruction,
    Increment_C_Instruction,
    Load_Instruction,
    Set_A_Instruction,
    Set_B_Instruction,
    Set_C_Instruction,
])
