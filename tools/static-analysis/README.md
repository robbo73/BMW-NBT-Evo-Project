# Read-only ARM32 static-analysis helpers

Host-only tools for reviewing the private BMW framework libraries without
running or loading them. Each target file is opened as bytes and parsed as
ELF32; instructions are decoded with the ARM disassembler in the system
LLVM 12 library (`/usr/lib/x86_64-linux-gnu/libLLVM-12.so`, called through
`ctypes`). `c++filt` is used for demangling. No BMW binary, and no code
from one, belongs in this folder.

Run with `python3 -I` so nothing is imported from the current directory.

## `armdis.py`

```sh
python3 -I armdis.py LIB.so syms REGEX          # functions matching a demangled-name regex
python3 -I armdis.py LIB.so func 0xADDR [LEN]   # disassemble one function (or NAME regex)
python3 -I armdis.py LIB.so plt                 # PLT stub addresses and imported names
```

Branch targets are annotated with local function or PLT names, and
`ldr rX, [pc, #n]` with the literal value.

## `compare_funcs.py`

```sh
python3 -I compare_funcs.py DONOR.so CAR.so
```

Compares the CDS/handler functions listed in `FUNCS` word for word, and the
`bmw::PluginApp` vtable slot by slot (by relocation symbol). Prints
IDENTICAL or DIFFERENT per item (with side-by-side disassembly of differing
words) and exits 0 only when everything matches.

Intended use: confirm that findings made on the VM's donor
`libAppFramework.A.so` (SHA-256 `75aff211…`) hold for the car build
(SHA-256 `057618b8…`, not yet on the VM). Self-test donor-against-donor:
15 functions and 1 vtable IDENTICAL.
