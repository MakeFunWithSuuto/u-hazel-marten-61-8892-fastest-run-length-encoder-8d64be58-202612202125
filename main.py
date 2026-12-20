"""Run-length encoder tuned for CPU time (see README.md for the method)."""
import os

FROM = int.from_bytes
CHUNK = 8192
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
    # every buffer is one lookback lane, CHUNK letters and AHEAD lanes of
    # lookahead (zero padded past the end); x << 8 adds a lane for the end
    size = CHUNK + AHEAD + 1
    m = size + 1
    k01 = lanes(1, m)
    k7 = k01 * 127
    k8 = k01 << 7
    letters = []
    codes = []
    longs = []
    pending = -1
    for a in range(0, n, CHUNK):
        end = min(a + CHUNK + AHEAD, n)
        buf = data[a - 1 : end] if a else b"\0" + data[:end]
        x = FROM(buf.ljust(size, b"\0"), "little")
        flags = ((x ^ (x << 8)) + k7) & k8
        f7 = flags >> 7
        # bit j-1 of lane i is set when a run starts j lanes after i
        win = (f7 * MUL) >> 56
        zero = ((win + k7) & k8) ^ k8
        keep = flags | (flags - f7)
        code = (win | zero | ((win >> 56) & (zero - (zero >> 7)))) & keep
        stop = 1 + min(CHUNK, n - a)
        code_bytes = code.to_bytes(m, "little")[1:stop]
        codes.append(code_bytes.translate(None, b"\0"))
        letters.append((x & keep).to_bytes(m, "little")[1:stop].translate(None, b"\0"))
        i = code_bytes.find(b"\x80")
        if i >= 0 or pending >= 0:
            starts = flags.to_bytes(m, "little")
            if pending >= 0:
                # the first run start in this chunk ends a long run of an earlier one
                j = starts.find(b"\x80", 1)
                if 0 < j < stop:
                    longs.append(a + j - 1 - pending)
                    pending = -1
            while i >= 0:
                j = starts.find(b"\x80", i + 2)
                if 0 < j < stop:
                    longs.append(j - i - 1)
                else:
                    pending = a + i
                i = code_bytes.find(b"\x80", i + 1)
    if pending >= 0:
        longs.append(n - pending)
    return b"".join(letters), b"".join(codes), longs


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
    for length in longs:
        values[i] = b"%d" % length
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
