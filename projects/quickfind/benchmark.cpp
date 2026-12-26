#include "quickfind.hpp"
#include <chrono>
#include <iostream>
#include <random>

using namespace quickfind;
using Clock = std::chrono::steady_clock;

static double ms(Clock::time_point start) {
    return std::chrono::duration<double,std::milli>(Clock::now() - start).count();
}

int main() {
    // A favourable baseline for a static list: pre-sort by rank once and
    // stop scanning at eight matches. Both indexes receive identical queries.
    std::mt19937 rng(2027);
    Results rows;
    for (int i = 0; i < 25000; ++i)
        rows.emplace_back("open file " + std::to_string(i),rng()%500);
    std::vector<std::string> queries;
    for (int i = 0; i < 2000; ++i) {
        auto& label = rows[rng()%rows.size()].first;
        if (i%4 == 0) queries.push_back("missing");
        else if (i%4 == 1) queries.push_back("open");
        else if (i%4 == 2) queries.push_back(label.substr(0,12));
        else queries.push_back(label);
    }
    Index db;
    auto start = Clock::now();
    for (auto& r : rows) db.set(r.first,r.second);
    double build = ms(start);
    start = Clock::now();
    std::sort(rows.begin(),rows.end(),[](const auto& a,const auto& b){
        return a.second != b.second ? a.second > b.second : a.first < b.first;
    });
    double sort_time = ms(start);
    std::vector<Results> reference, answers;
    reference.reserve(queries.size());
    answers.reserve(queries.size());
    start = Clock::now();
    for (auto& p : queries) {
        Results top;
        for (auto& r : rows) {
            if (r.first.compare(0,p.size(),p) == 0) top.push_back(r);
            if (top.size() == Index::limit) break;
        }
        reference.push_back(std::move(top));
    }
    double scan_time = ms(start);
    start = Clock::now();
    for (auto& p : queries) answers.push_back(db.suggest(p));
    double trie_time = ms(start);
    if (answers != reference) throw std::runtime_error("rank mismatch");
    std::cout << "labels=" << rows.size() << " queries=" << answers.size()
              << " nodes=" << db.node_count() << " agreement=100%\n"
              << "trie build_ms=" << build << " query_ms=" << trie_time << '\n'
              << "ranked vector sort_ms=" << sort_time << " query_ms=" << scan_time << '\n';
}
