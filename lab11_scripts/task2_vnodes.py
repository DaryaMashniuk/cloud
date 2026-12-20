"""Анализ равномерности распределения ключей для разных значений vnodes (Вариант 7)."""
import bisect
import hashlib
import sys


def h(s: str) -> int:
    return int(hashlib.md5(s.encode()).hexdigest(), 16)


class Ring:
    def __init__(self, nodes, vnodes=100):
        self.points = sorted((h(f"{node}#{i}"), node) for node in nodes for i in range(vnodes))
        self.keys = [p for p, _ in self.points]

    def node(self, key):
        i = bisect.bisect(self.keys, h(key)) % len(self.points)
        return self.points[i][1]


def measure_load(nodes, keys, vnodes):
    ring = Ring(nodes, vnodes)
    load = {node: 0 for node in nodes}
    for k in keys:
        load[ring.node(k)] += 1
    return load


def main(n_nodes=5, n_keys=140_000):
    total_nodes = n_nodes + 1
    ideal = n_keys / total_nodes
    nodes = [f"node{i}" for i in range(total_nodes)]
    keys = [f"key-{i}" for i in range(n_keys)]

    print(f"Всего ключей: {n_keys}, Узлов: {total_nodes}, Идеально на узел: {ideal:.1f}\n")
    print("=== СРАВНЕНИЕ РАВНОМЕРНОСТИ (ВИРТУАЛЬНЫЕ УЗЛЫ) ===")

    last_load = {}
    for v in (1, 10, 100):
        load = measure_load(nodes, keys, v)
        mn = min(load.values())
        mx = max(load.values())
        dev_max = (mx - ideal) / ideal * 100
        print(f"Виртуальных узлов: {v:3d} | Мин: {mn:6d} | Макс: {mx:6d} | Отклонение: {dev_max:+.1f}%")
        last_load = load

    print("\n=== РАСПРЕДЕЛЕНИЕ ПО УЗЛАМ (ДЛЯ 100 VNODES) ===")
    for node in sorted(last_load):
        cnt = last_load[node]
        dev = (cnt - ideal) / ideal * 100
        print(f"{node}: {cnt:6d} ключей (отклонение: {dev:+.1f}%)")


if __name__ == "__main__":
    main(*(int(x) for x in sys.argv[1:]))
