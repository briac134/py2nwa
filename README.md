# py2nwa

**py2nwa** translates a deliberately small subset of Python into C and builds a relocatable ELF application (`.nwa`) for NumWorks calculators using EADK. It is a static source-to-source compiler—not a Python interpreter, general-purpose Python compiler, or complete implementation of Python semantics.

The project includes two example applications: **hello**, a drawing and key-wait demo, and **snake**, a simple game using a fixed-size array for the snake body.

## Features

| Area | Supported forms |
|---|---|
| Statements | Integer-like variable assignments; `if`/`elif`/`else`; `while`; `for name in range(...)`; functions; `return`; `break`; `continue`; `pass` |
| Expressions | Integer and numeric constants, booleans, `None`, names, arithmetic, comparisons, boolean operators, conditional expressions, indexing, and unary operators (see semantic caveats below) |
| Arrays | Fixed-size integer arrays initialized from a list literal, plus `[0] * N` zero-filled arrays for a positive integer `N`; indexed reads/writes |
| Strings | String literals, literal concatenation, and `str(integer)` conversion, with a small static buffer |
| Drawing (`kandinsky`) | `color`, `get_pixel`, `set_pixel`, `fill_rect`, `draw_string` |
| Input (`ion`) | `keydown` and key constants `KEY_LEFT`, `KEY_UP`, `KEY_DOWN`, `KEY_RIGHT`, `KEY_OK`, `KEY_BACK`, `KEY_HOME`, `KEY_EXE` |
| Time (`time`) | `sleep`, `monotonic` |
| Random (`random`) | `randint`, `randrange`, `random`, `choice` (the choice helper currently assumes an array of three elements) |
| Math (`math`) | Emission for `sqrt`, `sin`, `cos`, `tan`, `floor`, `ceil`, `fabs`; these calls may not link successfully (see limitations) |

Imports are erased during translation; they do not load or implement Python modules. The compiler recognizes calls by their written module/function names. The bundled simulator provides basic Kandinsky drawing, keyboard-frame, and virtual-time stubs. Its output is not a hardware-accurate test.

## Limitations and semantic differences

Only the subset above is implemented. In particular:

- Values and variables are emitted as C `int`; integers are 32-bit on the target, and there is no Python-style overflow checking. Float literals/expressions are not reliably represented as floating-point values (a variable assignment is emitted as `int`). `int`, `float`, and `bool` calls are effectively passed through, not full Python conversions.
- With integer operands, both `/` and `//` emit C integer division, which truncates toward zero rather than Python floor division for negative operands. `%` uses C remainder semantics, so negative results may differ from Python. The `~` unary operator is not implemented as bitwise inversion: it falls through to unary `+` in generated C.
- Arrays are fixed-size integer storage only. `[0] * N` produces a zero-filled C array; other one-element list repetitions do not reproduce Python repetition semantics. No resizing, bounds checks, or supported `append` operation; an unrecognized method call can be emitted as an unresolved C function rather than diagnosed as Python-level misuse.
- Strings are not Python string objects. String literals are emitted as C literals; the limited literal-concatenation path uses a shared 128-byte buffer. `str()` is intended for integers. General string operations, formatting, and dynamic allocation are absent.
- Function default values are ignored. Keyword argument expressions are discarded by call emission (often resulting in an invalid or wrong-arity C call). Function/global scoping and Python's evaluation rules are not reproduced.
- `for`/`while` loop `else` clauses are silently ignored. `None` is emitted as `0`.
- Imports are erased. `import ... as ...` aliases are not honored, and import statements do not verify that an API/module exists.
- Calls to the listed `math` functions may generate unresolved symbols. The checker rejects non-EADK undefined symbols, so such programs can fail during build validation.
- A project is single-file: it must contain `main.py`; additional top-level `.py` files are rejected. There is no Python heap, garbage collector, or general runtime.
- Unsupported constructs include dictionaries, tuples, sets, slices, classes, lambdas, comprehensions, f-strings, `try`/`except`, `with`, `global`, chained assignment, and other unimplemented Python syntax/AST forms. Unsupported expression/statement nodes generally raise a compiler error, but unsupported calls or ignored constructs may instead produce incorrect output or fail at build/link time.

The compiler and examples have been tested with the Zig backend in the development environment of this project (translation to C and Zig compilation). They have **not** been verified on a physical calculator. Hardware behavior depends on calculator model, firmware, and the installation tool; do not treat simulator success as confirmation of real-device compatibility.

## Prerequisites

- Python **3.9 or newer**.
- A supported compiler backend: **Zig** (recommended; provided through the `ziglang` Python package installed with py2nwa) or **`arm-none-eabi-gcc`**. Use `--backend zig` or `--backend gcc` to select explicitly. `--backend auto` prefers GCC when found and otherwise chooses Zig.
- Network access on the first `pip install .` if dependencies are not already cached. The install brings in the Zig, Pillow, and lz4 Python packages. For the GCC backend, install the ARM embedded GCC toolchain separately.

## First-time setup

Run from the project root (the directory containing `pyproject.toml`):

```sh
# Linux/macOS
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .

# Windows PowerShell (instead of the venv/activate/install lines above)
# py -3 -m venv .venv
# .\.venv\Scripts\Activate.ps1
# python -m pip install .
```

Alternatively, `setup.sh` (Linux/macOS) automates these steps, and the `Makefile` provides shortcuts; both are optional.

Check that everything works by building the hello example:

```sh
py2nwa build examples/hello -o dist/hello.nwa --backend zig
```

Then upload `dist/hello.nwa` using [NumWorks Apps](https://my.numworks.com/apps), or a compatible NumWorks Workshop/WebUSB workflow. Availability of external-app installation depends on the calculator and firmware. Some configurations require firmware that supports external applications; consult the current NumWorks documentation for the device-specific process.

## Everyday workflow

Activate the virtual environment, edit the `main.py` in your project folder, then run the desired checks/build:

```sh
# Linux/macOS
. .venv/bin/activate
# Windows PowerShell
# .\.venv\Scripts\Activate.ps1

py2nwa sim examples/hello
py2nwa build examples/hello -o dist/hello.nwa --backend zig
py2nwa check dist/hello.nwa
```

`check` validates an existing file's ELF/NWA structure; it does not compile Python. Every build also runs this validation. The simulator executes `main.py` using desktop stubs and writes `screenshot.png` by default. Its optional key sequence is comma-separated frames, with `+` combining keys in a frame:

```sh
py2nwa sim examples/snake --keys RIGHT,BACK --png snake.png
```

For another project, substitute its folder (which must contain `main.py`) for `examples/hello`. The first argument of `build` is always the **project folder**, and `-o` (output file) is required.

## Updating or reinstalling

From the project root, reinstall after changing the compiler/package files:

```sh
python -m pip uninstall py2nwa
python -m pip install .
```

This updates the `py2nwa` command in the active environment. Rebuild your application afterwards to use the updated compiler.

## Project layout

```text
py2nwa/
├── pyproject.toml          # package metadata, dependencies, CLI and package data
├── MANIFEST.in             # extra files included in source distributions
├── setup.sh                # optional setup helper (Linux/macOS)
├── Makefile                # optional shortcuts
├── LICENSE
├── README.md
├── examples/
│   ├── hello/main.py
│   └── snake/main.py
└── py2nwa/                 # installed Python package / command implementation
    ├── compiler.py         # AST-to-C compiler
    ├── build.py            # backend invocation and NWA validation
    ├── cli.py              # command-line entry point
    ├── runtime/eadk.h      # EADK declarations bundled with the package
    ├── assets/icon.png     # default app icon
    └── simulator/          # desktop simulator stubs
```

`runtime/eadk.h` and the default icon are included as package data so installed builds can find them outside the source checkout.

## Troubleshooting

| Problem | What to check |
|---|---|
| `error: the following arguments are required: -o/--output` | `build` needs an output file: `py2nwa build <project_folder> -o dist/app.nwa`. |
| `FileNotFoundError` for `eadk.h` | Reinstall from the project root with `python -m pip install .`; confirm `py2nwa/runtime/eadk.h` is present in the installed package and declared as package data in `pyproject.toml`. |
| Zig backend not found | Activate the environment where py2nwa was installed and run `python -m pip install .` again. The project depends on the `ziglang` package. Alternatively install ARM embedded GCC and select `--backend gcc`. |
| Unsupported statement/expression | Reduce `main.py` to constructs in the supported subset; the compiler reports the source line for most rejected syntax. |
| Build fails after translation | Inspect the compiler/linker diagnostics. Unsupported calls, `math` functions, ignored imports/aliases, or incorrect argument forms can produce unresolved or invalid C; not every such case is caught as a Python error. |
| App closes immediately | Make sure `main.py` has a persistent input/wait loop (e.g. wait for a key press before exiting), that the build passed `check`, and that the calculator/firmware accepts the app. |
| Works in simulator, not on calculator | The simulator is a minimal desktop approximation, not an EADK or hardware emulator. Confirm firmware support and use device-compatible installation steps. |

**OS notes:** On macOS and Linux, use `python3` and activate with `. .venv/bin/activate`. On Windows, use `py -3` to create the environment and activate it in PowerShell with `.\.venv\Scripts\Activate.ps1`; execution-policy restrictions may require local PowerShell configuration. Zig availability and third-party toolchain support vary by OS. The GCC backend requires an ARM cross-compiler, not the host system's ordinary GCC.

## License

Project code is distributed under the MIT License. EADK and other third-party components retain their own licenses.