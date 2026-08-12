#include <algorithm>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <queue>
#include <stdexcept>
#include <string>
#include <vector>

struct Edge {
    int to;
    int next;
    std::int64_t cap;
};

class Dinic {
  public:
    explicit Dinic(int n, std::size_t reserve_edges)
        : head_(n, -1), level_(n), current_(n) {
        edges_.reserve(reserve_edges);
    }

    void add_edge(int from, int to, std::int64_t cap) {
        if (cap <= 0) return;
        edges_.push_back(Edge{to, head_[from], cap});
        head_[from] = static_cast<int>(edges_.size()) - 1;
        edges_.push_back(Edge{from, head_[to], 0});
        head_[to] = static_cast<int>(edges_.size()) - 1;
    }

    std::int64_t max_flow(int source, int sink) {
        std::int64_t answer = 0;
        while (bfs(source, sink)) {
            current_ = head_;
            while (true) {
                const std::int64_t pushed =
                    dfs(source, sink, std::numeric_limits<std::int64_t>::max());
                if (pushed == 0) break;
                answer += pushed;
            }
        }
        return answer;
    }

    std::vector<char> reachable(int source) const {
        std::vector<char> seen(head_.size(), false);
        std::queue<int> queue;
        seen[source] = true;
        queue.push(source);
        while (!queue.empty()) {
            const int vertex = queue.front();
            queue.pop();
            for (int index = head_[vertex]; index >= 0;
                 index = edges_[index].next) {
                const Edge &edge = edges_[index];
                if (edge.cap > 0 && !seen[edge.to]) {
                    seen[edge.to] = true;
                    queue.push(edge.to);
                }
            }
        }
        return seen;
    }

    std::int64_t residual_cut_value(const std::vector<char> &seen) const {
        std::int64_t answer = 0;
        for (int from = 0; from < static_cast<int>(head_.size()); ++from) {
            for (int index = head_[from]; index >= 0;
                 index = edges_[index].next) {
                if ((index & 1) != 0) continue;
                const Edge &edge = edges_[index];
                if (seen[from] && !seen[edge.to]) {
                    answer += edge.cap + edges_[index ^ 1].cap;
                }
            }
        }
        return answer;
    }

    std::size_t edge_count() const { return edges_.size(); }

  private:
    std::vector<int> head_;
    std::vector<int> level_;
    std::vector<int> current_;
    std::vector<Edge> edges_;

    bool bfs(int source, int sink) {
        std::fill(level_.begin(), level_.end(), -1);
        std::queue<int> queue;
        level_[source] = 0;
        queue.push(source);
        while (!queue.empty()) {
            const int vertex = queue.front();
            queue.pop();
            for (int index = head_[vertex]; index >= 0;
                 index = edges_[index].next) {
                const Edge &edge = edges_[index];
                if (edge.cap > 0 && level_[edge.to] < 0) {
                    level_[edge.to] = level_[vertex] + 1;
                    queue.push(edge.to);
                }
            }
        }
        return level_[sink] >= 0;
    }

    std::int64_t dfs(int vertex, int sink, std::int64_t amount) {
        if (vertex == sink) return amount;
        for (int &index = current_[vertex]; index >= 0;
             index = edges_[index].next) {
            Edge &edge = edges_[index];
            if (edge.cap <= 0 || level_[edge.to] != level_[vertex] + 1) {
                continue;
            }
            const std::int64_t pushed =
                dfs(edge.to, sink, std::min(amount, edge.cap));
            if (pushed > 0) {
                edge.cap -= pushed;
                edges_[index ^ 1].cap += pushed;
                return pushed;
            }
        }
        return 0;
    }
};

int main(int argc, char **argv) {
    if (argc != 2) {
        std::cerr << "usage: finite_rank_exact_certificate capacity_file\n";
        return 2;
    }
    std::ifstream input(argv[1]);
    if (!input) throw std::runtime_error("cannot open capacity file");

    int n = 0;
    std::int64_t scale = 0;
    input >> n >> scale;
    constexpr int expected_n = 240;
    constexpr std::int64_t expected_scale = 1000000000000LL;
    if (n != expected_n || scale != expected_scale) {
        throw std::runtime_error(
            "certificate header must contain n=240 and scale=1000000000000");
    }
    std::vector<std::int64_t> q(static_cast<std::size_t>(n) * n);
    std::vector<std::int64_t> r(static_cast<std::size_t>(n) * n);
    for (std::int64_t &capacity : q) {
        if (!(input >> capacity) || capacity < 0) {
            throw std::runtime_error("missing or negative q capacity");
        }
    }
    for (std::int64_t &capacity : r) {
        if (!(input >> capacity) || capacity < 0) {
            throw std::runtime_error("missing or negative r capacity");
        }
    }
    std::string trailing;
    if (input >> trailing) throw std::runtime_error("trailing capacity data");

    const std::int64_t unit_capacity = scale / (std::int64_t(n) * n);
    const std::int64_t hard_capacity = 2 * scale;

    const int node_count_per_side = n * n;
    const int source = 2 * node_count_per_side;
    const int sink = source + 1;
    // Count parallel arc families separately.  Each forward arc gets one
    // residual reverse arc in Dinic's representation.
    const std::size_t forward_edges =
        2ULL * n * n * n + 6ULL * n * n - 2ULL * n;
    Dinic dinic(sink + 1, 2ULL * forward_edges);
    auto xid = [n](int i, int j) { return i * n + j; };
    auto yid = [n, node_count_per_side](int i, int j) {
        return node_count_per_side + i * n + j;
    };

    auto at = [n](std::vector<std::int64_t> &values, int i, int j)
        -> std::int64_t & {
        return values[static_cast<std::size_t>(i) * n + j];
    };

    for (int i = 0; i < n; ++i) {
        for (int j = 0; j < n; ++j) {
            dinic.add_edge(source, yid(i, j), at(r, j, i));
            dinic.add_edge(yid(i, j), xid(i, j), unit_capacity);
            dinic.add_edge(xid(i, j), sink, at(r, i, j));
            dinic.add_edge(xid(i, j), yid(i, j), hard_capacity);
            if (j + 1 < n) {
                dinic.add_edge(xid(i, j), xid(i, j + 1), hard_capacity);
            }
            if (i + 1 < n) {
                dinic.add_edge(yid(i + 1, j), yid(i, j), hard_capacity);
            }
            for (int k = 0; k < n; ++k) {
                dinic.add_edge(xid(i, j), yid(i, k), at(q, i, j));
                dinic.add_edge(xid(i, j), yid(k, j), at(q, j, k));
            }
        }
    }

    const std::int64_t flow = dinic.max_flow(source, sink);
    const std::vector<char> source_side = dinic.reachable(source);
    const std::int64_t cut = dinic.residual_cut_value(source_side);
    if (flow != cut) {
        throw std::runtime_error("max-flow/min-cut verification failed");
    }
    const std::int64_t target = 698 * (scale / 1000);
    std::cout << std::setprecision(15)
              << "n=" << n
              << " scale=" << scale
              << " flow_integer=" << flow
              << " cut_integer=" << cut
              << " value=" << static_cast<long double>(flow) / scale
              << " target_integer=" << target
              << " certified=" << (flow >= target ? "YES" : "NO")
              << " residual_edges=" << dinic.edge_count() << "\n";
    return flow >= target ? 0 : 1;
}
