class Register:
    def __init__(self, bit_width: int = 8):
        self._bit_width = bit_width
        self._max_value = (1 << bit_width) - 1
        self._value = 0

    def reset(self):
        self._value = 0

    @property
    def bit_width(self) -> int:
        return self._bit_width

    @property
    def value(self) -> int:
        return self._value

    @value.setter
    def value(self, new_value: int):
        if new_value < 0 or new_value > self._max_value:
            raise ValueError("Value exceeds register bit width.")
        self._value = new_value

    def increment(self):
        self._value = (self._value + 1) & self._max_value

    def decrement(self):
        self._value = (self._value - 1) & self._max_value
