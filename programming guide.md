# 1BPC documentation
The 1BPC is an experimental computer architecture with a bit-width of 1 bit. The instruction set contains functionality to automatically repeat 1-bit arithmetic operations up to 16 times, making this computer more like a variable bit-width architecture.

## Instruction set
The instructions are read from a ROM with an address- and data bit-width of 10-bits. The instructions are mostly like RISC-instructions, except for the jump instructions where the jump address is on the next word in the ROM.

The instruction set can be viewed in `instruction set.csv` or in [google sheets](https://docs.google.com/spreadsheets/d/1SsZmXMFrEIze6k9lyqEWMysqkoXTt9NTMAMy1cSJwf8/edit?gid=0#gid=0).

## RAM and registers
The computer has 256 (2^8) bits of internal randomly addressable memory. It has two read channels and one write channel, and they are always hooked up to the address registers A, B and C respectively. These registers can be set to constant values using the set A, set B, and set C instructions. They can also be incremented with dedicated increment instructions, and with other iterative instructions, as specified in their documentation.

## IO
The upper 16 (2^4) bits of RAM are IO-bits. Writing to these bits sets their respective output bits in the output bus, and reading from these bits reads from the input bus. Note that this means that the data read from here is different from the data written to the same address, because the output and input data may differ.

There is also an input and output port for triggers / pulses. The computer can
simply send an output pulse with the trigger instruction,
send an autoput pulse and wait / pause until an input pulse is received with the wait instruction, and
conditionally jump based on whether or not there has been an input pulse since the last time this was checked using the jump if triggered instruction.

## Loading constant data from program ROM into RAM
This is admittedly a bit of an afterthought. This is done with the load instruction. Usually the 4 bit operand here is the constant / immediate data to be loaded into RAM. You can load a multiple of 4 bits by using the instruction multiple times, as the C register ends up one bit after the last bit written by the previous load instruction.

## Exmaple programs
You can look at some of the test programs I wrote in the `tests` folder. Note that some of these are unfinished.
- `tests/cm4demo.txt` is the cm4-screensaver demo.
- `tests/fib-112.txt` is a 112-bit Fibonacci number calculator.

## Compiler syntax
### Comments
Any text after `;`, `//` or `#` on the same line is considered a comment. It is ignored by the compiler, but can be shown in the output file by setting the `--note-level` option to `comment` or `info`.

### Tokens
Your code is split up into tokens, which is just the non-comment input source split up by whitespace. This means that you can put multiple instructions on the same line, or even split instructions over multiple lines, as long as the tokens are in the correct order.

The exact ways tokens are split up is specified in `compiler/tokenizer.py`.

### Instructions
To write an instruction, just write its name as specified in the instruction set. If the instruction takes arguments, write them after the instruction, separated by spaces.

### Arguments and raw data
To give constant values, like arguments or arbitrary data, you can use decimal numbers (e.g. `42`), hexadecimal numbers (e.g. `0x2A`), or binary numbers (e.g. `0b101010`). The compiler will convert these to binary automatically.

### Instruction iteration counts
Some instructions are iterated multiple times based on a 4-bit iteration count argument. This argument has an offset of 1, meaning that an argument of `0` will make the instruction execute once, an argument of `1` will make it execute twice, and so on, up to an argument of `15` which will make it execute 16 times.

### Labels and jumps
You can define a label by writing a name followed by a colon (`:`). Jump instructions can then use these labels as arguments, with the colon (`:`) _before_ the label name to indicate that it is a reference to a label. For example:
```
start_loop:
    ; do stuff
    jump :start_loop
```

### Macros
There are a few instructions that are actually macros, which are converted to multiple instructions by the macro processor before compiling. These are:

### `define` and `use`
Defines a variable or constant, to be replaced by its value everywhere in the code. Usage:
```
define NAME VALUE
use NAME
```
Where `NAME` is the name of the variable / constant, and `VALUE` is the value it should be replaced with. `VALUE` can be any binary, decimal or hexadecimal number, or an instruction. Note that only one token is allowed for `VALUE`, so if you want to define a multi-word value, you have to use multiple `define` statements.

`use NAME` can be used anywhere in the code, and will be replaced before compiling with the value defined with `define NAME VALUE`.
```
; Load 1100 into RAM starting at the buffer.
define buffer_start 0x10
set C use buffer_start
load 0b1100
```

### `malloc` and `at`
These macros are used for static memory allocation in the internal RAM. Usage:
```
malloc NAME SIZE
set_c at NAME
```
Where `NAME` is the name of the memory block, and `SIZE` is the size of the block in bits (1-256). `at NAME` can be used anywhere in the code, and will be replaced before compiling with the starting address of the memory block defined with `malloc NAME SIZE`. For example:
```
; Allocate 8 bits of RAM for the buffer
malloc buffer 8
; Load 11000011 into the buffer
set C at buffer
load 0b0011
load 0b1100
; add it to itself
malloc output 8
set A at buffer
set B at buffer
set C at output
add 7 ; 7 not 8, see the section "Instruction iteration counts" for more info
```

### `at` with math instructions
Most math instruction require first setting up to 3 registers before actually doing the operation. This makes the program look longer. The `at` macro has a special case for using together with various instructions, to make the code shorter and easier to read. For example:
```
malloc in_a 8
malloc in_b 8
malloc out 8

; tedious way
set_a at in_a
set_b at in_b
set_c at out
add 7

; using at math macro
at subtract in_a in_b out
```
The format is as follows:
```
at INSTRUCTION NAME_1 [NAME_2 [NAME_3]] [ITERATION_COUNT]
```
Where `INSTRUCTION` is the name of the instruction to use, `NAME_1`, `NAME_2` and `NAME_3` are the names of the memory blocks to use, and `ITERATION_COUNT` is the optional iteration count argument for the instruction. If you only provide some of the names, there are a few rules on which names correspond to which registers, and which registers are left unchanged:
1. The `checksum` and `any` instructions only use the A register, so only `A_NAME` is required. B and C are left unchanged, and if more than one name is provided, a compilation error occurs.
2. The `move_data` instruction only uses the A and C registers. 1 or 2 names must be provided, or else a compilation error occurs. B is always left unchanged.
    - if only one name is provided, it is used for C, and A is left unchanged.
    - if two names are provided, the first is used for A, and the second for C.
3. The other math instructions (`add`, `subtract`, and the 6 boolean logic instructions) use all three registers. 1, 2 or 3 names can be provided:
    - if only one name is provided, it is used for C, and A and B are left unchanged.
    - if two names are provided, the first is used for A, the second for B, and C is left unchanged.
    - if three names are provided, the first is used for A, the second for B, and the third for C.

If an iteration count is provided, it is used as the iteration count argument for the instruction. If it is omitted, the macro will automatically determine the iteration count based on the size of the memory blocks used. If multiple memory blocks are used with different sizes, and no explicit iteration count is given, a compilation error occurs.

Of course this automatic iteration count detection accounts for the offset of 1, so if you use an 8-bit memory block, the iteration count will be set to 7 automatically.

It also accounts for when the maximum iteration count of 16 iterations is exceeded. When this happens it automatically splits the instruction into multiple instructions such that no instruction exceeds the maximum iteration count and the total number of iterations is correct.

### `load_byte` and `load_double`
The normal `load` instruction can only load 4 bits at a time. To make loading larger constant values easier, there are two macros: `load_byte` and `load_double`. These load 8 bits and 16 bits respectively. Usage:
```
set C 0x20
load_byte 0x67
set C 0x50
load_double 1234
```

As is shown in the example, these macros take a single argument which is the constant value to load. The compiler automatically converts this to binary, and splits it into multiple `load` instructions as needed.

## Programming tips
### Loading less than 4 bits of constant data
Loading 1, 2 or 3 bits without overwriting anything else is not possible with the load instruction. If you really need to do this, you can arbitrarily reset any bit in RAM by using the xor instruction to xor that bit with itself. (xor of two values that are the same is always 0, so really A and B can be set to anything, as long as they are the same) Bits can be set arbitrarily with the XNOR instruction

### Checking if a multi-bit number in RAM is bigger or smaller than another number
You can use the subtract and jump if carry instructions for this
1. Make sure the two values you want to compare are in ram
2. Subtract one from the other, send the output to some dummy location you don’t care about (don't forget to reset carry before starting this)
3. Use the jump if carry instruction. If the output of the subtraction was negative, because B was bigger than A, the carry bit will be set. Otherwise, if A >= B, then it will not be set.

### Checking if a multi-bit number is equal to another number
Use the xor instruction, and check if the result result is zero, see below

### Checking if a multi-bit number is zero
Use the any instruction. It will loop through bits at/after address A, and set the carry every time the read bit is 1.

### How to reset the pulse-input read state
The jump if triggered instruction will check if the input has been triggered since the last time it has been checked. But if you want to ensure there was no previous erroneous input that set this flag, and want to reset it, you can just jump if triggered to the address right after the instruction. In code it would look like this:
```
jump_if_triggered :trig_reset
trig_reset:
```

### Using `malloc` for IO bits
Unfortunately, the `malloc` macro does not support allocating specific addresses, so you cannot use it to specifically allocate the IO bits. The best way to handle this is to just use `define` to define the start address of the IO bits. Unfortunately this means you must hardcode the addresses. You also must use the `use` macro instead of `at` to refer to these addresses, meaning you cannot use the `at` math macro for IO operations.
