# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    Makefile                                           :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: mide-fre <mide-fre@student.42porto.com>    +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2026/08/21 16:05:50 by mide-fre          #+#    #+#              #
#    Updated: 2026/08/24 18:29:10 by mide-fre         ###   ########.fr        #
#                                                                              #
# **************************************************************************** #

NAME = codexion

SRCS = codexion.c \
	heap.c heap_ops.c \
	time.c log.c \
	dongle_utils.c dongle.c \
	coder.c \
	monitor.c \
	parse.c \
	init.c \
	run.c \
	cleanup.c \
	arb.c

HDRS = codexion.h

OBJS = $(SRCS:.c=.o)

CC = cc
CFLAGS = -Wall -Wextra -Werror -pthread -O3 -march=native -flto

all: $(NAME)

$(NAME): $(OBJS)
	$(CC) $(CFLAGS) -o $@ $^

%.o: %.c $(HDRS)
	$(CC) $(CFLAGS) -c $< -o $@

clean:
	rm -f $(OBJS)

fclean: clean
	rm -f $(NAME)

re: fclean all

.PHONY: all clean fclean re
