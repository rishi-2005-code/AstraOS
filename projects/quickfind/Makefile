CXX ?= c++
CXXFLAGS ?= -std=c++17 -Wall -Wextra -Wpedantic -Werror -O2
.PHONY: demo clean test bench
demo: palette
	./palette < example.txt
palette tests benchmark: %: %.cpp quickfind.hpp
	$(CXX) $(CXXFLAGS) $< -o $@
test: tests palette
	./tests
	./palette < example.txt | grep -F '[open] 2 matches'
	{ for i in 1 2 3 4 5 6 7 8 9; do echo "set 1 Tool $$i"; done; echo 'find tool'; } | ./palette | grep -Fx '[tool] 8 of 9 matches'
	! printf 'set -1 Open Terminal\n' | ./palette
bench: benchmark
	./benchmark
clean:
	rm -f palette tests benchmark
