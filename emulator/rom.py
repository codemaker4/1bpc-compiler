class Rom:
    def __init__(self, address_bit_width: int = 10,
                 data_bit_width: int = 10):
        self._address_bit_width = address_bit_width
        self._total_size = 1 << address_bit_width
        self._data_bit_width = data_bit_width
        self._rom_data = [0] * self._total_size

    def reset(self):
        self._rom_data = [0] * self._total_size

    @property
    def address_bit_width(self) -> int:
        return self._address_bit_width

    @property
    def total_size(self) -> int:
        return self._total_size

    @property
    def data_bit_width(self) -> int:
        return self._data_bit_width

    def read_word(self, address: int) -> int:
        address = address % self._total_size
        return self._rom_data[address]

    def import_data(self, data: list[int]):
        if len(data) > self._total_size:
            raise ValueError("Data size exceeds ROM capacity.")
        self.reset()
        max_data_value = (1 << self._data_bit_width) - 1
        for i, value in enumerate(data):
            if value < 0 or value >= max_data_value:
                raise ValueError(
                    f"Data value at index {i} exceeds data bit width."
                )
            self._rom_data[i] = value

    def export_data(self) -> list[int]:
        return self._rom_data.copy()
