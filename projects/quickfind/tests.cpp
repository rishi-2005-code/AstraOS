#include "quickfind.hpp"
#include <iostream>
#include <random>

using namespace quickfind;
static void require(bool ok) {
    if (!ok) throw std::runtime_error("index disagrees with reference");
}
static Results scan(const std::map<std::string, Score>& rows, const std::string& prefix, std::size_t count) {
    Results a;
    for (const auto& r : rows)
        if (r.first.compare(0, prefix.size(), prefix) == 0) a.push_back(r);
    std::sort(a.begin(), a.end(), [](const auto& x, const auto& y) {
        return x.second == y.second ? x.first < y.first : x.second > y.second;
    });
    if (a.size() > count) a.resize(count);
    return a;
}

static void test_rename() {
    Index db;
    db.set("Open", 8);
    db.set("Open Log", 9);
    require(db.select("OPEN"));
    require(db.rename("open", "Open Terminal"));
    require(db.suggest("Open") == Results{{"Open Log",9},{"Open Terminal",9}});
    require(db.rename("open terminal", "OPEN"));
    const auto nodes = db.node_count();
    require(db.rename("Open", "open") && db.node_count() == nodes);
    const Results before{{"open",9},{"Open Log",9}};
    require(!db.rename("missing", "new"));
    for (std::string to : {"OPEN LOG", "  ", "bad\nname"}) {
        try { db.rename("open", to); require(false); } catch (const std::invalid_argument&) {}
        require(db.suggest("") == before && db.node_count() == nodes);
    }
    require(db.rename("open", "Zoom"));
    require(db.match_count("open") == 1 && db.match_count("z") == 1);
    require(db.suggest("z") == Results{{"Zoom",9}});
    require(db.erase("zoom") && db.erase("OPEN LOG") && db.node_count() == 1);

    for (int i = 0; i < 10; ++i) db.set("cmd" + std::to_string(i), 4);
    require(db.rename("cmd0", "cmdZ"));
    require(db.suggest("cmd").back().first == "cmd8");
    require(db.rename("cmd9", "cmd"));
    require(db.suggest("cmd").front().first == "cmd" && db.match_count("cmd") == 10);
}

int main() {
    test_rename();
    Index db;
    db.set("Open", 3);
    db.set("Open Notes", 3);
    db.set("OPEN", 5);
    require(db.match_count("oPEN") == 2 && db.match_count("open ") == 1);
    require(db.suggest("op") == Results{{"OPEN",5},{"Open Notes",3}});
    require(db.suggest("OPEN ") == Results{{"Open Notes",3}});
    require(db.erase("open") && db.erase("Open notes") && db.node_count() == 1);
    db.set("खोज", 12);
    require(db.suggest("ख") == Results{{"खोज",12}});
    db.erase("खोज");
    db.set("max", std::numeric_limits<Score>::max());
    try { db.select("max"); require(false); } catch (const std::overflow_error&) {}
    db.erase("max");
    for (auto s : {std::string(161, 'x'),std::string("  "),std::string("a\nb")}) {
        try { db.set(s,7); require(false); } catch (const std::invalid_argument&) {}
    }
    try { db.suggest("",9); require(false); } catch (const std::invalid_argument&) {}
    for (int i = 0; i < 10; ++i) db.set("k"+std::to_string(i), i);
    require(db.match_count("K") == 10 && db.suggest("k").size() == Index::limit);
    db.set("k9", 0);
    require(db.suggest("k").back().first == "k1");
    require(db.erase("k8") && db.suggest("k").back().first == "k0");
    require(db.match_count("k") == 9 && db.match_count("k8") == 0);
    for (int i = 0; i < 10; ++i) db.erase("k"+std::to_string(i));

    std::mt19937 gen(4567);
    std::map<std::string,Score> rows;
    auto label = [&] { return "tool " + std::to_string(gen()%300); };
    for (int t = 0; t < 10000; ++t) {
        auto s = label();
        auto op = gen()%5;
        if (op < 3) {
            auto score = gen()%20;
            rows[s] = score;
            db.set(s,score);
        } else if (op == 3) {
            require(db.erase(s) == (rows.erase(s) > 0));
        } else {
            require(db.select(s) == (rows.count(s) > 0));
            if (rows.count(s)) ++rows[s];
        }
        auto p = label().substr(0,gen()%9);
        auto k = gen()%9;
        require(db.size() == rows.size());
        std::size_t total = 0;
        for (const auto& r : rows)
            if (r.first.compare(0, p.size(), p) == 0) ++total;
        require(db.match_count(p) == total && db.match_count("") == rows.size());
        require(db.suggest(p,k) == scan(rows,p,k));
        require(db.suggest(s) == scan(rows,s,8));
    }
    for (auto& r : rows) db.erase(r.first);
    require(db.size() == 0 && db.node_count() == 1 && db.suggest("").empty());
    std::cout << "10000 mutations, 20000 reference queries and edge cases passed\n";
}
