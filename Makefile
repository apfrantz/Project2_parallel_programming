CC = gcc
CFLAGS = -O2 -Wall -fopenmp

all: ask2_1 ask2_1b

ask2_1: ask2.1/ask2_1a/ask2_1.c
	$(CC) $(CFLAGS) ask2.1/ask2_1a/ask2_1.c -o ask2_1 -lm

ask2_1b: ask2.1/ask2_1_b/ask2_1b.c
	$(CC) $(CFLAGS) ask2.1/ask2_1_b/ask2_1b.c -o ask2_1b -lm

clean:
	rm -f ask2_1 ask2_1b

.PHONY: all clean