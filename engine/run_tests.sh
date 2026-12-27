#!/usr/bin/env bash
# Builds and runs the order book tests with AddressSanitizer and UndefinedBehaviorSanitizer.
set -euo pipefail
cd "$(dirname "$0")"
g++ -std=c++20 -Wall -Wextra -Werror -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer \
    -Iinclude src/book.cpp tests/test_book.cpp -o /tmp/test_book_san
/tmp/test_book_san
