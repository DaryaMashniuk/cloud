"""Расчёт закона Амдала, метрики Карпа — Флатта и построение графиков (Вариант 7)."""
import matplotlib.pyplot as plt

# === ВСТАВЬТЕ ВАШИ ДАННЫЕ ИЗ ЗАДАНИЯ 3 (Вариант 7: paths=2000000, horizon=12, sigma=0.012, seed=1259) ===
TIMES = {1: 700.0, 2: 360.0, 4: 195.0, 8: 210.0}  # потоков: минимальное total_ms из 3 запусков
SERIAL_MS, TOTAL_1 = 14.5, 700.0                  # serial_ms и total_ms при 1 потоке (из лучшего запуска)
CORES = 4                                         # число ядер (из nproc)
# ========================================================================================================

f = SERIAL_MS / TOTAL_1
s_limit = 1.0 / f

print(f"Вариант 7 (GOLF, 2 000 000 сценариев, ядер: {CORES})")
print(f"Доля последовательной части f = {SERIAL_MS} / {TOTAL_1} = {f:.4f} ({f * 100:.2f} %)")
print(f"Теоретический предел по закону Амдала 1/f = {s_limit:.1f}\n")

threads = sorted(TIMES.keys())
s_meas_list = []
s_amdahl_list = []
eff_list = []
kf_list = []

print(f"{'Потоков':>7} | {'T(p), мс':>8} | {'S измер.':>8} | {'S Амдал':>8} | {'Эффект.':>8} | {'Карп — Флатт':>12}")
print("-" * 66)

for p in threads:
    t = TIMES[p]
    s_meas = TOTAL_1 / t
    s_amdahl = 1.0 / (f + (1.0 - f) / p)
    eff = s_meas / p
    kf = None if p == 1 else (1.0 / s_meas - 1.0 / p) / (1.0 - 1.0 / p)

    s_meas_list.append(s_meas)
    s_amdahl_list.append(s_amdahl)
    eff_list.append(eff)
    kf_list.append(kf)

    kf_str = "—" if kf is None else f"{kf:.4f}"
    print(f"{p:>7} | {t:>8.1f} | {s_meas:>8.2f} | {s_amdahl:>8.2f} | {eff:>8.2f} | {kf_str:>12}")

# График 1: Ускорение (измеренное vs Амдал vs идеал)
plt.figure(figsize=(7.5, 4.8))
plt.plot(threads, threads, "--", color="gray", label="идеальное ускорение")
plt.plot(threads, s_amdahl_list, "-s", color="tab:blue", label=f"закон Амдала, f = {f * 100:.2f} %")
plt.plot(threads, s_meas_list, "-o", color="tab:orange", linewidth=2, label="измеренное ускорение")
plt.axvline(CORES, linestyle=":", color="tab:red", label=f"ядер CPU: {CORES}")

for p, s in zip(threads, s_meas_list):
    plt.annotate(f"{s:.2f}", (p, s), textcoords="offset points", xytext=(0, -14), ha="center", fontsize=9)

plt.title("Ускорение расчёта VaR (Вариант 7: GOLF, 2 000 000 сценариев)")
plt.xlabel("число потоков")
plt.ylabel("ускорение")
plt.xticks(threads)
plt.grid(True, alpha=0.25)
plt.legend()
plt.tight_layout()
plt.savefig("speedup.png", dpi=150)

# График 2: Метрика Карпа — Флатта
plt.figure(figsize=(7.5, 4.2))
plt.plot(threads[1:], kf_list[1:], "-o", color="tab:red", linewidth=2, label="метрика Карпа — Флатта e(p)")
plt.axhline(f, linestyle="--", color="tab:blue", label=f"доля serial_ms / total_ms = {f:.4f}")
plt.axvline(CORES, linestyle=":", color="gray", label=f"ядер CPU: {CORES}")

for p, e in zip(threads[1:], kf_list[1:]):
    plt.annotate(f"{e:.4f}", (p, e), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=9)

plt.title("Метрика Карпа — Флатта для Варианта 7")
plt.xlabel("число потоков p")
plt.ylabel("e(p)")
plt.xticks(threads[1:])
plt.grid(True, alpha=0.25)
plt.legend()
plt.tight_layout()
plt.savefig("karp_flatt.png", dpi=150)

print("\nСохранены графики: speedup.png и karp_flatt.png")
