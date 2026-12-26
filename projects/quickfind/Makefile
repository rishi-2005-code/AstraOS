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
	! printf 'set -1 Open Terminal\n' | ./palette
bench: benchmark
	./benchmark
clean:
	rm -f palette tests benchmark
