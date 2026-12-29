# Makefile du module 3 Reservations (Wissam Chatti, WC_)
# depuis ~/CarthageAirways :  make -C src        (compile ../reservation_app)
#                             make -C src test   (51 tests C + 15 tests IA)
#                             make -C src run    (compile puis lance l'application)
.RECIPEPREFIX = >
CC = gcc
CFLAGS = -Wall -Wextra -std=c99 -g -Wno-deprecated-declarations -Wno-unused-parameter $(shell pkg-config --cflags gtk+-2.0 libglade-2.0)
LIBS = $(shell pkg-config --libs gtk+-2.0 libglade-2.0) -lm
PY = $(HOME)/venv_ia/bin/python
EXEC = ../reservation_app

all: $(EXEC)

$(EXEC): WC_reservation.c WC_reservation.h
> $(CC) $(CFLAGS) WC_reservation.c -o $(EXEC) $(LIBS)

../tests/test_module3: ../tests/WC_test_module3.c WC_reservation.c WC_reservation.h
> $(CC) $(CFLAGS) -DWC_TESTS ../tests/WC_test_module3.c WC_reservation.c -o ../tests/test_module3 $(LIBS)

test: ../tests/test_module3
> @echo "=== Tests C (regles metier) ===" && cd .. && ./tests/test_module3
> @echo "=== Tests IA (Python) ===" && cd .. && $(PY) ia/tests_ia.py

run: all
> cd .. && ./reservation_app

clean:
> rm -f $(EXEC) ../tests/test_module3

.PHONY: all test run clean
