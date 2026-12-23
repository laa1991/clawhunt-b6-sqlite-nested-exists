CC ?= gcc
CFLAGS ?= -O2
LDLIBS ?= -ldl -lpthread -lm

all: sqlite3

sqlite3: shell.c sqlite3.c sqlite3.h sqlite3ext.h
	$(CC) $(CFLAGS) -o $@ shell.c sqlite3.c $(LDLIBS)

clean:
	rm -f sqlite3

.PHONY: all clean
