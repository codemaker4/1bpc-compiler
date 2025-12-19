from emulator.instruction import Instruction
from emulator.onebpc_emulator import Onebpc_Emulator
from typing import Type


class InstructionSet:
    def __init__(self, instructions: list[Type[Instruction]]):
        self._instructions = {
            instr.OPCODE: instr for instr in instructions
        }

    def get_instruction_class(self, opcode: str) -> Type[Instruction] | None:
        for instr_opcode, instr_class in self._instructions.items():
            if opcode.startswith(instr_opcode):
                return instr_class
        return None

    def instantiate_instruction(
            self,
            instruction_word: str,
            emulator: Onebpc_Emulator,
    ) -> Instruction | None:
        instr_class = self.get_instruction_class(
            instruction_word[:10])
        if instr_class is None:
            return None
        return instr_class(instruction_word, emulator)

    def get_instruction_name(self, opcode: str) -> str | None:
        instr_class = self.get_instruction_class(opcode)
        if instr_class is None:
            return None
        return instr_class.NAME

    def is_jump_instruction(self, opcode: str) -> bool:
        instr_class = self.get_instruction_class(opcode)
        if instr_class is None:
            return False
        return instr_class.IS_JUMP
