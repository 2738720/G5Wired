"""Measure USBPcap EP0 request gaps and completion-to-next-request idle time."""
from statistics import median
from test_parity import capture, RANGES, SET, GET


def stats(frames, starts, ends):
    for pair in [(3, 3), (3, 9), (9, 0), (0, 3), (0, 16), (16, 0)]:
        indices = [i for i in range(1, len(frames))
                   if (frames[i-1][2], frames[i][2]) == pair]
        def describe(prev):
            values = [starts[i]-prev[i-1] for i in indices]
            return (median(values), min(values), max(values))
        print(pair, len(indices), describe(starts), describe(ends))


def bursts():
    t = {}
    packets = capture(t)
    for (first, last), end in zip(RANGES, (35562, 45420, 50612)):
        requests = [n for n,p in packets.items() if first <= n <= end and p[16] == 0]
        replies = [n for n,p in packets.items() if first <= n <= end and p[16] == 1]
        if len(requests) != 754 or requests[-1] != last or packets[first][28:] != GET:
            raise ValueError("Unexpected burst layout")
        for n,m in zip(requests, replies, strict=True):
            a,b = packets[n], packets[m]
            if a[2:10] != b[2:10] or any(b[10:14]) or n >= m:
                raise ValueError("Invalid USB completion")
            if n != first and (a[28:36] != SET or len(a) != 44):
                raise ValueError("Unexpected SET")
        frames = tuple(packets[n][36:] for n in requests[1:])
        starts = [t[n] for n in requests[1:]]
        ends = [t[n] for n in replies[1:]]
        print("GET to end, SET to end, GET idle (us)", t[end]-t[first],
              t[end]-starts[0], starts[0]-t[replies[0]])
        stats(frames, starts, ends)
        yield frames, starts, ends


if __name__ == "__main__":
    list(bursts())
