"""Fastest multi-source shortest paths for up to 32 road networks.

Each map is solved with one Dijkstra run seeded from all hubs at once.
Edges are packed into single integers, (weight << 13) | target, and heap
entries are packed keys, (distance << 13) | node, so relaxing an edge is
one integer addition: candidate_key = (distance << 13) + packed_edge.
Maps whose road lengths are all small use a Dial bucket queue instead of
the heap, and very dense small maps first collapse parallel roads to the
shortest one per ordered pair.  heapq is imported lazily so a test that
only needs bucket queues never pays its compile time.
"""

import os
import sys


def solve(data):
    nums = list(map(int, data.split()))
    pos = 1
    out = []
    heappop = heappush = None
    for _ in range(nums[0]):
        n, m, s = nums[pos], nums[pos + 1], nums[pos + 2]
        pos += 3
        hubs = nums[pos:pos + s]
        pos += s
        seg = nums[pos:pos + 3 * m]
        pos += 3 * m

        adj = [[] for _ in range(n)]
        if m > 4 * n * n:
            # Very dense small map: keep only the shortest parallel road
            # for each ordered pair, via a flat n-by-n matrix.
            best = [1 << 30] * (n * n)
            for u, v, w in zip(seg[0::3], seg[1::3], seg[2::3]):
                k = u * n + v
                if w < best[k]:
                    best[k] = w
            for u in range(n):
                lst = adj[u]
                for v, w in enumerate(best[u * n:(u + 1) * n]):
                    if w != (1 << 30) and v != u:
                        lst.append((w << 13) | v)
        else:
            for u, v, w in zip(seg[0::3], seg[1::3], seg[2::3]):
                adj[u].append((w << 13) | v)

        # A Dial queue is worthwhile only when every road is short; a
        # cheap sample of the first weights usually settles that without
        # scanning all of them.
        maxw = 17
        if m:
            if max(seg[2:194:3]) <= 16:
                maxw = max(seg[2::3])
        else:
            maxw = 0

        count = 0
        total = 0
        done = bytearray(n)
        if maxw <= 16:
            # Dial's algorithm: queued distances always lie within
            # [current, current + maxw], so a circular array of
            # maxw + 1 buckets holds the whole frontier.
            dist = [1 << 62] * n
            width = maxw + 1
            buckets = [[] for _ in range(width)]
            for h in hubs:
                dist[h] = 0
                buckets[0].append(h)
            d = 0
            idx = 0
            pending = s
            while pending:
                bucket = buckets[idx]
                while bucket:
                    u = bucket.pop()
                    pending -= 1
                    if done[u] or dist[u] != d:
                        continue
                    done[u] = 1
                    count += 1
                    total += d
                    if count == n:
                        break
                    for e in adj[u]:
                        v = e & 8191
                        w = e >> 13
                        nd = d + w
                        if nd < dist[v]:
                            dist[v] = nd
                            bi = idx + w
                            if bi >= width:
                                bi -= width
                            buckets[bi].append(v)
                            pending += 1
                if count == n:
                    break
                d += 1
                idx += 1
                if idx == width:
                    idx = 0
        else:
            if heappop is None:
                from heapq import heappop, heappush
            # dist holds packed keys (distance << 13) | node; the node
            # bits make every key unique to its node and let a candidate
            # key be formed by adding the packed edge to the base.
            dist = [1 << 50] * n
            heap = []
            for h in hubs:
                dist[h] = h
                heap.append(h)
            heap.sort()
            while heap:
                key = heappop(heap)
                u = key & 8191
                if done[u]:
                    continue
                done[u] = 1
                count += 1
                total += key >> 13
                if count == n:
                    break
                base = key - u
                for e in adj[u]:
                    cand = base + e
                    v = e & 8191
                    if cand < dist[v]:
                        dist[v] = cand
                        heappush(heap, cand)
        out.append(f"{count} {total}")
    return "\n".join(out) + "\n"


def main():
    try:
        name = os.listdir("/input")[0]
    except (OSError, IndexError):
        # Local sample check: no /input directory, use stdin/stdout.
        sys.stdout.write(solve(sys.stdin.buffer.read()))
        return
    with open("/input/" + name, "rb") as f:
        data = f.read()
    result = solve(data)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open("/output/" + out_name, "w") as f:
        f.write(result)


if __name__ == "__main__":
    main()
