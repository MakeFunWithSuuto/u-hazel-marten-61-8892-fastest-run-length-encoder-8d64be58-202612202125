"""Run-length encoder tuned for CPU time (see README.md for the method)."""
import os

FROM = int.from_bytes
CHUNK = 16384
AHEAD = 15
# a run start (bit 0 of a lane) lands j-1 bits up in the lane j lanes below
MUL = sum(1 << (8 * (7 - j) + j - 1) for j in range(1, 8))


def lanes(v, m):
    c = 1
    k = 1
    while k * 2 <= m:
        c |= c << (8 * k)
        k *= 2
    return (c | c << (8 * (m - k))) * v


def tables():
    first = bytearray(256)
    texts = [b""] * 256
    short = bytearray()
    for c in range(1, 256):
        v = c & 127
        n = (c & -c).bit_length() if c < 128 else 7 + (v & -v).bit_length() if v else 0
        texts[c] = b"%d" % n
        first[c] = 255
        if 0 < n < 10:
            first[c] = texts[c][0]
            short.append(c)
    return first, texts, short


def has_pair(data, n):
    """True when two neighbouring letters are equal."""
    for a in range(0, n - 1, CHUNK):
        buf = data[a : min(a + CHUNK + 1, n)]
        k01 = lanes(1, len(buf))
        x = FROM(buf, "little")
        if (((x ^ (x >> 8)) + (k01 * 127)) & (k01 << 7)) != k01 << 7:
            return True
    return False


def scan(data, n):
    """Letters of the runs, their window codes and the starts of long runs."""
    full = CHUNK + AHEAD + 2
    k01 = lanes(1, full)
    k7f = k01 * 127
    k80 = k01 << 7
    inner_full = lanes(255, CHUNK + 1) ^ 255
    letters = []
    codes = []
    longs = []
    for a in range(0, n, CHUNK):
        b = min(a + CHUNK, n)
        off = 1 if a else 0
        buf = data[a - off : min(b + AHEAD, n)]
        m = len(buf) + 1
        if m == full:
            k7, k8, inner = k7f, k80, inner_full
        else:
            k7 = lanes(127, m)
            k8 = lanes(128, m)
            inner = lanes(255, b - a + off) ^ (255 if off else 0)
        x = FROM(buf, "little")
        flags = ((x ^ (x << 8)) + k7) & k8
        # bit j-1 of lane i is set when a run starts j lanes after i
        win = ((flags >> 7) * MUL) >> 56
        zero = ((win + k7) & k8) ^ k8
        keep = (flags | (flags - (flags >> 7))) & inner
        code = (win | zero | ((win >> 56) & (zero - (zero >> 7)))) & keep
        code_bytes = code.to_bytes(m, "little")
        codes.append(code_bytes.translate(None, b"\0"))
        letters.append((x & keep).to_bytes(m, "little").translate(None, b"\0"))
        i = code_bytes.find(b"\x80")
        while i >= 0:
            longs.append(a - off + i)
            i = code_bytes.find(b"\x80", i + 1)
    return b"".join(letters), b"".join(codes), longs


def long_length(data, n, start):
    """Length of the run that starts at start (15 letters or more)."""
    c = data[start : start + 1]
    k = 4096
    while True:
        seg = data[start : min(start + k, n)]
        rest = len(seg.lstrip(c))
        if rest or start + k >= n:
            return len(seg) - rest
        k *= 8


def encode(data, n):
    c0 = data[:1]
    if n == 1:
        return c0 + b"1\n"
    if data.startswith(c0 * min(n, 64)) and data.count(c0, 0, n) == n:
        return b"%s%d\n" % (c0, n)
    if not has_pair(data, n):
        out = bytearray(2 * n + 1)
        out[0 : 2 * n : 2] = data[:n]
        out[1 : 2 * n : 2] = b"1" * n
        out[2 * n] = 10
        return out
    first, texts, short = tables()
    letters, codes, longs = scan(data, n)
    runs = len(letters)
    specials = codes.translate(None, short)
    out = bytearray(2 * runs + 1)
    out[0 : 2 * runs : 2] = letters
    out[1 : 2 * runs : 2] = codes.translate(first)
    out[2 * runs] = 10
    if not specials:
        return out
    # counts of 10 or more are filled in after the fast path left 255 there
    values = list(map(texts.__getitem__, specials))
    i = specials.find(b"\x80")
    for g in longs:
        values[i] = b"%d" % long_length(data, n, g)
        i = specials.find(b"\x80", i + 1)
    parts = bytes(out).split(b"\xff")
    res = [b"\n"] * (2 * len(values) + 1)
    res[0::2] = parts
    res[1::2] = values
    return b"".join(res)


def main():
    src = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    dst = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    for name in os.listdir(src):
        with open(src + "/" + name, "rb") as f:
            data = f.read()
        n = len(data)
        while n and data[n - 1] in b"\r\n":
            n -= 1
        with open(dst + "/" + name[:-3] + ".out", "wb") as f:
            f.write(encode(data, n) if n else b"\n")


if __name__ == "__main__":
    main()
