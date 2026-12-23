CC = gcc
CFLAGS = -O2 -Wall -fopenmp

all: ask2_1 ask2_1b ask2_2 ask2_3

ask2_1: ask2.1/ask2_1a/ask2_1.c
	$(CC) $(CFLAGS) ask2.1/ask2_1a/ask2_1.c -o ask2_1 -lm

ask2_1b: ask2.1/ask2_1_b/ask2_1b.c
	$(CC) $(CFLAGS) ask2.1/ask2_1_b/ask2_1b.c -o ask2_1b -lm

ask2_2: ask2.2/ask2_2.c
	$(CC) $(CFLAGS) ask2.2/ask2_2.c -o ask2_2 -lm

ask2_3: ask2.3/ask2_3.c
	$(CC) $(CFLAGS) ask2.3/ask2_3.c -o ask2_3 -lm

clean:
	rm -f ask2_1 ask2_1b ask2_2 ask2_3

.PHONY: all clean