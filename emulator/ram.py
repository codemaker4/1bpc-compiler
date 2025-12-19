class Ram:
    def __init__(self, address_bit_width: int = 8, io_bit_width: int = 16):
        self._address_bit_width = address_bit_width
        self._total_size = 1 << address_bit_width
        self._io_bit_width = io_bit_width
        self._io_size = 1 << io_bit_width
        self._ram_size = self._total_size - self._io_size
        self._ram_data = [0] * self._ram_size
        self._in_data = [0] * self._io_size
        self._out_data = [0] * self._io_size

    def reset(self):
        self._ram_data = [0] * self._ram_size
        self._in_data = [0] * self._io_size
        self._out_data = [0] * self._io_size

    @property
    def address_bit_width(self) -> int:
        return self._address_bit_width

    @property
    def total_size(self) -> int:
        return self._total_size

    @property
    def ram_size(self) -> int:
        return self._ram_size

    @property
    def io_size(self) -> int:
        return self._io_size

    def address_is_io(self, address: int) -> bool:
        if address < 0 or address >= self._total_size:
            raise ValueError("Address out of bounds.")
        return address >= self._ram_size

    def ram_address_to_io_index(self, address: int) -> int:
        if not self.address_is_io(address):
            raise ValueError("Address is not an I/O address.")
        return address - self._ram_size

    def io_index_to_ram_address(self, index: int) -> int:
        if index < 0 or index >= self._io_size:
            raise ValueError("Index out of bounds.")
        return index + self._ram_size

    def read_byte(self, address: int) -> int:
        if address < 0 or address >= self._total_size:
            raise ValueError("Address out of bounds.")
        if self.address_is_io(address):
            index = self.ram_address_to_io_index(address)
            return self._in_data[index]
        else:
            return self._ram_data[address]

    def write_byte(self, address: int, value: int):
        if address < 0 or address >= self._total_size:
            raise ValueError("Address out of bounds.")
        if value < 0 or value > 1:
            raise ValueError("Value must be 0 or 1.")
        if self.address_is_io(address):
            index = self.ram_address_to_io_index(address)
            self._out_data[index] = value
        else:
            self._ram_data[address] = value

    def read_io_input(self, index: int) -> int:
        if index < 0 or index >= self._io_size:
            raise ValueError("Index out of bounds.")
        return self._in_data[index]

    def read_io_output(self, index: int) -> int:
        if index < 0 or index >= self._io_size:
            raise ValueError("Index out of bounds.")
        return self._out_data[index]

    def write_io_input(self, index: int, value: int):
        if index < 0 or index >= self._io_size:
            raise ValueError("Index out of bounds.")
        if value < 0 or value > 1:
            raise ValueError("Value must be 0 or 1.")
        self._in_data[index] = value

    def write_io_output(self, index: int, value: int):
        if index < 0 or index >= self._io_size:
            raise ValueError("Index out of bounds.")
        if value < 0 or value > 1:
            raise ValueError("Value must be 0 or 1.")
        self._out_data[index] = value

    def export_ram_data(self) -> list[int]:
        return self._ram_data.copy()

    def import_ram_data(self, data: list[int]):
        if len(data) != self._ram_size:
            raise ValueError("Data size does not match RAM size.")
        for bit in data:
            if not type(bit) is int:
                raise ValueError("RAM data must contain only integers.")
            if bit < 0 or bit > 1:
                raise ValueError("RAM data must contain only 0s and 1s.")
        self._ram_data = data.copy()

    def export_io_output(self) -> list[int]:
        return self._out_data.copy()

    def import_io_input(self, data: list[int]):
        if len(data) != self._io_size:
            raise ValueError("Data size does not match I/O size.")
        for bit in data:
            if not type(bit) is int:
                raise ValueError("I/O data must contain only integers.")
            if bit < 0 or bit > 1:
                raise ValueError("I/O data must contain only 0s and 1s.")
        self._in_data = data.copy()
