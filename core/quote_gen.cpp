#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <optional>
#include <string>

namespace {

constexpr uint64_t kDefaultSeed = 0x9E3779B97F4A7C15ULL;
constexpr uint64_t kStartMs = 1767225600000ULL;
constexpr uint64_t kMultiplier = 2685821657736338717ULL;

class XorShift64Star {
public:
    explicit XorShift64Star(uint64_t seed)
        : state_(seed == 0 ? kDefaultSeed : seed) {}

    uint64_t next_u64() {
        state_ ^= state_ >> 12;
        state_ ^= state_ << 25;
        state_ ^= state_ >> 27;
        return state_ * kMultiplier;
    }

private:
    uint64_t state_;
};

std::optional<std::string> get_env(const char* name) {
    if (const char* val = std::getenv(name)) {
        return std::string(val);
    }
    return std::nullopt;
}

} // namespace

int main(int argc, char* argv[]) {
    std::optional<std::string> symbol = get_env("QF_SYMBOL");
    std::optional<uint64_t> seed;
    std::optional<int64_t> base_cents;
    std::optional<int64_t> step_cents;
    std::optional<uint64_t> interval_ms;
    uint64_t count = 1000;

    if (auto v = get_env("QF_SEED")) seed = std::stoull(*v);
    if (auto v = get_env("QF_BASE_CENTS")) base_cents = std::stoll(*v);
    if (auto v = get_env("QF_STEP_CENTS")) step_cents = std::stoll(*v);
    if (auto v = get_env("QF_INTERVAL_MS")) interval_ms = std::stoull(*v);
    if (auto v = get_env("QF_COUNT")) count = std::stoull(*v);

    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        auto need_val = [&](const std::string& flag) -> std::string {
            if (i + 1 >= argc) {
                std::cerr << "Missing value for " << flag << "\n";
                std::exit(1);
            }
            return argv[++i];
        };

        if (arg == "--symbol") symbol = need_val(arg);
        else if (arg == "--seed") seed = std::stoull(need_val(arg));
        else if (arg == "--base-cents") base_cents = std::stoll(need_val(arg));
        else if (arg == "--step-cents") step_cents = std::stoll(need_val(arg));
        else if (arg == "--interval-ms") interval_ms = std::stoull(need_val(arg));
        else if (arg == "--count") count = std::stoull(need_val(arg));
        else {
            std::cerr << "Unknown argument: " << arg << "\n";
            return 1;
        }
    }

    if (!symbol || !seed || !base_cents || !step_cents || !interval_ms) {
        std::cerr << "Usage: quote-gen --symbol SYM --seed N --base-cents N "
                     "--step-cents N --interval-ms N [--count N]\n"
                     "(or set QF_SYMBOL, QF_SEED, QF_BASE_CENTS, QF_STEP_CENTS, QF_INTERVAL_MS)\n";
        return 1;
    }

    XorShift64Star rng(*seed);
    int64_t price = *base_cents;
    const uint64_t span = static_cast<uint64_t>(2 * (*step_cents) + 1);

    std::cout << "symbol,ts_ms,price_cents,volume\n";

    for (uint64_t index = 0; index < count; ++index) {
        int64_t delta = static_cast<int64_t>(rng.next_u64() % span) - *step_cents;
        price += delta;
        if (price < 1) {
            price = 1;
        }
        uint64_t volume = 100ULL + (rng.next_u64() % 900ULL);
        uint64_t ts_ms = kStartMs + index * (*interval_ms);

        std::cout << *symbol << "," << ts_ms << "," << price << "," << volume << "\n";
    }

    return 0;
}