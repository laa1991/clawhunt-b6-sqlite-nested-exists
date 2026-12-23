# SQLite 3.51.0 amalgamation (workspace)

This directory contains the SQLite 3.51.0 amalgamation source, as published by
the SQLite project:

<https://www.sqlite.org/2025/sqlite-amalgamation-3510000.zip>

| file | what |
|---|---|
| `sqlite3.c`, `sqlite3.h`, `sqlite3ext.h` | the amalgamation (the whole SQLite library) |
| `shell.c` | the `sqlite3` command line shell |
| `Makefile` | builds `./sqlite3` with `make` (gcc -O2) |

## Build

    make

## Run

    ./sqlite3 :memory:

## License

SQLite is in the public domain — see `LICENSE.md` and
<https://www.sqlite.org/copyright.html>.
