#include "quickfind.hpp"
#include <charconv>
#include <iomanip>
#include <iostream>
#include <sstream>

int main() {
    quickfind::Index db;
    int number = 0;
    bool failed = false;
    std::string line;
    while (std::getline(std::cin, line)) {
        ++number;
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.empty() || line[0] == '#') continue;
        try {
            auto space = line.find(' ');
            auto verb = line.substr(0, space);
            auto arg = space == std::string::npos ? "" : line.substr(space+1);
            if (verb == "set") {
                auto end = arg.find(' ');
                if (end == std::string::npos) throw std::invalid_argument("set SCORE LABEL");
                quickfind::Score value{};
                auto finish = arg.data()+end;
                auto parsed = std::from_chars(arg.data(), finish, value);
                if (parsed.ec != std::errc{} || parsed.ptr != finish)
                    throw std::invalid_argument("expected unsigned score");
                db.set(arg.substr(end+1), value);
            } else if (verb == "find") {
                auto rows = db.suggest(arg);
                const auto total = db.match_count(arg);
                std::cout << "[" << arg << "] ";
                if (rows.size() < total) std::cout << rows.size() << " of ";
                std::cout << total << " matches\n";
                for (auto& [label, score] : rows)
                    std::cout << "  " << score << "  " << label << '\n';
            } else if (verb == "rename") {
                std::istringstream names(arg);
                std::string from, to, extra;
                if (!(names >> std::quoted(from) >> std::quoted(to)) || names >> extra)
                    throw std::invalid_argument("rename \"OLD LABEL\" \"NEW LABEL\"");
                if (!db.rename(from, to)) throw std::invalid_argument("no such command");
            } else if (verb == "hit" || verb == "del") {
                if (!(verb == "hit" ? db.select(arg) : db.erase(arg)))
                    throw std::invalid_argument("no such command");
            } else if (line == "stats") {
                std::cout << db.size() << " commands, " << db.node_count() << " nodes\n";
            } else throw std::invalid_argument("expected set, find, hit, del, rename or stats");
        } catch (const std::exception& e) {
            failed = true;
            std::cerr << "line " << number << ": " << e.what() << '\n';
        }
    }
    return failed ? 2 : 0;
}
