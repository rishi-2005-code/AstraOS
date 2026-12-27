#pragma once

#include <algorithm>
#include <cstdint>
#include <limits>
#include <map>
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace quickfind {
using Score = std::uint64_t;
using Results = std::vector<std::pair<std::string, Score>>;

// ASCII case folding is deterministic across system locales. Preserve all
// other bytes (including the bytes of UTF-8 labels) and significant spaces.
inline std::string key(std::string label) {
    if (label.size() > 160) throw std::invalid_argument("label exceeds 160 bytes");
    for (char& c : label) {
        if (static_cast<unsigned char>(c) < 32 || c == 127)
            throw std::invalid_argument("control character in label");
        if (c >= 'A' && c <= 'Z') c = static_cast<char>(c - 'A' + 'a');
    }
    return label;
}

class Index {
public:
    static constexpr std::size_t limit = 8;
private:
    struct Entry {
        std::string folded, label;
        Score score;
    };
    struct Node {
        std::map<unsigned char, std::unique_ptr<Node>> child;
        const Entry* terminal = nullptr;
        std::vector<const Entry*> best;
        std::size_t matches = 0;
    };
    // Map values have stable addresses. Erase only after repairing every
    // prefix cache that could still hold a pointer to the entry.
    std::map<std::string,Entry> entries;
    Node root;
    std::size_t nodes = 1;

    static bool better(const Entry* a, const Entry* b) {
        return a->score != b->score ? a->score > b->score : a->folded < b->folded;
    }
    static void rebuild(Node& n) {
        // A child result below eighth has eight better siblings even before
        // other children compete, so it cannot enter this node's top eight.
        std::vector<const Entry*> candidates;
        n.matches = n.terminal ? 1 : 0;
        if (n.terminal) candidates.push_back(n.terminal);
        for (const auto& branch : n.child) {
            n.matches += branch.second->matches;
            const auto& top = branch.second->best;
            candidates.insert(candidates.end(), top.begin(), top.end());
        }
        const auto k = std::min(limit, candidates.size());
        std::partial_sort(candidates.begin(), candidates.begin()+k, candidates.end(), better);
        n.best.assign(candidates.begin(), candidates.begin()+k);
    }

    void update(Node& here, const std::string& id, std::size_t depth, const Entry* value) {
        if (depth == id.size()) {
            here.terminal = value;
        } else {
            unsigned char edge = id[depth];
            auto& next = here.child[edge];
            if (!next) {
                next = std::make_unique<Node>();
                ++nodes;
            }
            update(*next, id, depth+1, value);
            if (next->best.empty()) {
                here.child.erase(edge);
                --nodes;
            }
        }
        rebuild(here);
    }

    const Node* find_prefix(const std::string& prefix) const {
        const Node* cursor = &root;
        for (unsigned char c : key(prefix)) {
            auto it = cursor->child.find(c);
            if (it == cursor->child.end()) return nullptr;
            cursor = it->second.get();
        }
        return cursor;
    }
public:
    Index() = default;
    Index(const Index&) = delete;
    Index& operator=(const Index&) = delete;

    std::size_t size() const { return entries.size(); }
    std::size_t node_count() const { return nodes; }

    void set(const std::string& label, Score score) {
        auto id = key(label);
        if (id.find_first_not_of(' ') == std::string::npos)
            throw std::invalid_argument("blank command");
        auto& entry = entries[id];
        entry = {id, label, score};
        update(root, id, 0, &entry);
    }

    bool select(const std::string& label) {
        auto pos = entries.find(key(label));
        if (pos == entries.end()) return false;
        auto& item = pos->second;
        if (item.score == std::numeric_limits<Score>::max())
            throw std::overflow_error("score exhausted");
        ++item.score;
        update(root, item.folded, 0, &item);
        return true;
    }

    bool erase(const std::string& label) {
        auto pos = entries.find(key(label));
        if (pos == entries.end()) return false;
        update(root, pos->first, 0, nullptr);
        entries.erase(pos);
        return true;
    }

    bool rename(const std::string& from, const std::string& to) {
        const auto source = entries.find(key(from));
        if (source == entries.end()) return false;
        const auto dest = key(to);
        if (dest == source->first) {
            // Cached pointers and the normalized ranking key stay valid.
            source->second.label = to;
            return true;
        }
        if (entries.count(dest))
            throw std::invalid_argument("destination command already exists");
        // Validate and insert before pruning the old path. The labels can
        // share a prefix, or one may be a complete prefix of the other.
        set(to, source->second.score);
        erase(from);
        return true;
    }

    std::size_t match_count(const std::string& prefix) const {
        const Node* cursor = find_prefix(prefix);
        return cursor ? cursor->matches : 0;
    }

    Results suggest(const std::string& prefix, std::size_t k = limit) const {
        if (k > limit) throw std::invalid_argument("at most 8 results");
        const Node* cursor = find_prefix(prefix);
        if (!cursor) return {};
        Results out;
        for (auto* match : cursor->best) {
            if (out.size() == k) break;
            out.emplace_back(match->label, match->score);
        }
        return out;
    }
};
} // namespace quickfind
