// Cost of reading the clock twice with nothing in between.
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <vector>
int main() {
    std::vector<double> d(1000000);
    for (auto& v : d) {
        const auto a = std::chrono::steady_clock::now();
        const auto b = std::chrono::steady_clock::now();
        v = std::chrono::duration<double, std::nano>(b - a).count();
    }
    std::sort(d.begin(), d.end());
    std::printf("{\"p50\":%.0f,\"p99\":%.0f}\n", d[d.size() / 2], d[d.size() * 99 / 100]);
}
