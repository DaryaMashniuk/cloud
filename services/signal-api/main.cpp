// signal-api: микросервис торгового сигнала на базе quant_core.
// Все параметры варианта задаются только через переменные окружения.
#include <httplib.h>

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <nlohmann/json.hpp>
#include <stdexcept>
#include <string>
#include <vector>

#include "quant/indicators.hpp"
#include "quant/tickgen.hpp"

using json = nlohmann::json;

static std::string require_env(const char* name) {
  const char* v = std::getenv(name);
  if (!v || !*v) {
    throw std::runtime_error(std::string("Не задана переменная окружения: ") + name);
  }
  return v;
}

static std::string env_or(const char* name, const char* def) {
  const char* v = std::getenv(name);
  return (v && *v) ? v : def;
}

static void fail(httplib::Response& res, int status, const std::string& msg) {
  res.status = status;
  res.set_content(json{{"error", msg}, {"status", status}}.dump(), "application/json");
}

int main() {
  const int port = std::stoi(env_or("PORT", "8080"));
  const std::string instance = env_or("HOSTNAME", "local");

  const std::string symbol = require_env("SYMBOL");
  const unsigned long long seed = std::stoull(require_env("SEED"));
  const long long base = std::stoll(require_env("BASE"));
  const long long step = std::stoll(require_env("STEP"));
  const long long interval = std::stoll(require_env("INTERVAL"));
  const std::size_t n_sma = std::stoull(require_env("SMA"));
  const std::size_t n_rsi = std::stoull(require_env("RSI"));
  const double rsi_low = std::stod(require_env("RSI_LOW"));
  const double rsi_high = std::stod(require_env("RSI_HIGH"));
  const std::size_t signal_count = std::stoull(require_env("SIGNAL_COUNT"));

  const std::size_t min_need = std::max(n_sma, n_rsi + 1);
  if (signal_count < min_need) {
    throw std::runtime_error("SIGNAL_COUNT меньше требуемого размера окна");
  }

  httplib::Server svr;

  svr.set_logger([](const httplib::Request& req, const httplib::Response& res) {
    std::printf("%s %s -> %d\n", req.method.c_str(), req.path.c_str(), res.status);
    std::fflush(stdout);
  });

  svr.Get("/health", [&](const httplib::Request&, httplib::Response& res) {
    res.set_content(
        json{{"status", "ok"}, {"service", "signal-api"}, {"instance", instance}}.dump(),
        "application/json");
  });

  svr.Get(R"(/v1/signal/([A-Z]+))", [&](const httplib::Request& req, httplib::Response& res) {
    if (req.matches[1] != symbol) {
      return fail(res, 404, "инструмент не найден: " + std::string(req.matches[1]));
    }

    quant::TickGenerator gen(symbol, seed, base, step, interval);
    std::vector<double> prices;
    prices.reserve(signal_count);
    for (std::size_t i = 0; i < signal_count; ++i) {
      prices.push_back(static_cast<double>(gen.next().price_cents) / 100.0);
    }

    const double last = prices.back();
    const double sma_val = quant::sma(prices, n_sma).back();
    const double rsi_val = quant::rsi(prices, n_rsi);
    const std::string trend = (last > sma_val) ? "up" : "down";

    std::string decision = "hold";
    if (rsi_val < rsi_low) {
      decision = "buy";
    } else if (rsi_val > rsi_high) {
      decision = "sell";
    }

    json out = {
        {"symbol", symbol},
        {"count", signal_count},
        {"last", last},
        {"sma", sma_val},
        {"rsi", rsi_val},
        {"rsi_low", rsi_low},
        {"rsi_high", rsi_high},
        {"trend", trend},
        {"decision", decision},
        {"instance", instance},
    };
    res.set_content(out.dump(), "application/json");
  });

  std::printf("signal-api: инструмент %s, count=%zu, порт %d\n",
              symbol.c_str(), signal_count, port);
  std::fflush(stdout);
  svr.listen("0.0.0.0", port);
  return 0;
}
