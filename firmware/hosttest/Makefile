CFLAGS = -O2 -std=gnu11 -Wall -Wno-unused-parameter
lorenz_host: ../main.c mock/mock.c mock/mock.h
	$(CC) $(CFLAGS) -Imock -o $@ ../main.c mock/mock.c -lm
