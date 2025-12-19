from emulator.onebpc_emulator import Onebpc_Emulator


class Instruction:
    """Abstract class representing an instance of an instruction being
    excecuted by the Onebpc Emulator."""
    OPCODE: str
    NAME: str = "unnamed"
    IS_JUMP: bool = False

    def __init__(self,
                 instruction_word: str,
                 emulator: Onebpc_Emulator):
        self._argument = instruction_word[len(self.OPCODE):]
        self._argument_int = int(self._argument, 2) if self._argument else 0
        self._emulator = emulator

    @property
    def opcode(self) -> str:
        return self.OPCODE

    @property
    def argument(self) -> str:
        return self._argument

    def step(self):
        raise NotImplementedError(
            "Step method must be implemented by subclasses.")

    def _finish_instruction(self,
                            advance_program_counter: bool = True,
                            halt: bool = False):
        self._emulator.part_step_counter.value = 0
        self._emulator._current_instruction = None
        if advance_program_counter and not halt:
            self._emulator.program_counter.increment()
        if halt:
            self._emulator.running = False

    def _finish_substep(self, registers_to_increment: str = ""):
        if "a" in registers_to_increment.lower():
            self._emulator.register_a.increment()
        if "b" in registers_to_increment.lower():
            self._emulator.register_b.increment()
        if "c" in registers_to_increment.lower():
            self._emulator.register_c.increment()

        if self._emulator.part_step_counter.value == 0:
            self._finish_instruction()
        else:
            self._emulator.part_step_counter.decrement()
