#!/usr/bin/env bash
# Builds and runs the order book tests with AddressSanitizer and UndefinedBehaviorSanitizer.
# Covers the baseline Book (tests/test_book.cpp) and the hot-path FastBook (tests/test_fast_book.cpp,
# a step-by-step differential test against Book).
set -euo pipefail
cd "$(dirname "$0")"
FLAGS="-std=c++20 -Wall -Wextra -Werror -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer -Iinclude"
g++ $FLAGS src/book.cpp tests/test_book.cpp -o /tmp/test_book_san
/tmp/test_book_san
g++ $FLAGS src/book.cpp src/fast_book.cpp tests/test_fast_book.cpp -o /tmp/test_fast_book_san
/tmp/test_fast_book_san
