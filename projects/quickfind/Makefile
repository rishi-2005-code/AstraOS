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
	printf 'set 8 Old name\nhit Old name\nrename "Old name" "New name"\nfind New\n' | ./palette | grep -Fx '  9  New name'
	! printf 'set 1 a\nset 2 b\nrename a B\n' | ./palette
	! printf 'set 1 a\nrename a b trailing\n' | ./palette
bench: benchmark
	./benchmark
clean:
	rm -f palette tests benchmark
