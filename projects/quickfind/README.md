# QuickFind

A C++17 command-palette index for AstraOS. As a user types, suggest up to eight commands by usage score. When a command is selected, renamed in case, demoted or removed, the next query reflects the change. This standalone engine and CLI leave the existing desktop untouched.

## Run

From this directory, with Make and a C++17 compiler:

```sh
make demo
make test
make bench
./palette
```

The last command accepts one operation per line. Try this sequence, then send EOF.

```text
set 4 Open Terminal
set 4 Open Files
find op
hit Open Terminal
find open
del Open Terminal
find
```

The first tie favours Open Files alphabetically. Selecting Open Terminal raises its score to five. After deleting it, an empty prefix lists all remaining top commands. See [example.txt](example.txt) for a longer replay.

## Rename a command

Use `rename "Open Files" "Browse Files"` to change the label while keeping the usage score. Quote labels that contain spaces. A case-only change updates the display spelling. Renaming to another command's label, including a case variant, fails without overwriting either score. The CLI also reports an unknown source or invalid destination as a line error.

## Design

For a prefix that matches nine commands, the CLI prints `8 of 9 matches` and shows the highest-ranked eight. Use `Index::match_count(prefix)` for the exact total even if you request fewer suggestions. Each node counts the commands in its subtree, including an exact match at that node. A count query walks only the prefix.

Each trie node caches the best eight entries below it, including its own exact match. Consider an entry ranked ninth under one child. Eight entries from that child alone already beat it, so it cannot rank eighth or higher in the parent. This lets every update rebuild only the changed path, bottom up, without rescanning descendants.

- A map owns the command entries at stable addresses. The trie caches non-owning pointers. Erasure repairs caches and prunes empty nodes before releasing the entry.
- Scores are unsigned 64-bit integers. Ties use the ascending normalized label. ASCII case is folded, other bytes and spaces are significant. Labels are limited to 160 bytes. Prefixes may be empty. This does not provide locale-specific collation or fuzzy matches.
- With label length L, maximum fan-out B and cache size K = 8, lookup costs O(L log(B+1) + output bytes). Updates cost O(L log(N+1) + L(B+1)K log K) including label lookup, counting comparisons as constant for bounded labels. Each node needs up to K references plus its edges. The index is single-threaded and in memory.

## Verification and costs

[tests.cpp](tests.cpp) checks cache repair against a full scan and sort over 10,000 seeded mutations and 20,000 reference queries. It also covers score overflow, ties, pruning, non-ASCII bytes and promotion from outside the top eight.

[benchmark.cpp](benchmark.cpp) compares a static vector sorted once by rank with the mutable trie. It checks equal results before reporting times. The 25,000 synthetic labels share a prefix. The 2,000 queries mix misses, broad prefixes, partial IDs and full labels in equal proportions.

| Median over 5 local runs | Build (ms) | All 2,000 lookups (ms) |
| --- | ---: | ---: |
| Pre-sorted vector | 6.49 | 110.28 |
| Cached trie | 173.57 | 1.46 |

Measured on Linux x86-64, GCC 14.2, -O2. All result sets matched. The trie trades build time and memory for repeated prefix queries. For a short session, the vector can finish sooner overall. Actual times vary with hardware, catalog distribution and query mix.
