import os
import sys

FLOOD_CAP = 2600
EXPANSION_CAP_BASE = 16000
MIN_HYBRID_SIZE = 20000

TRANS = bytes(0 if b in b'.SE' else 1 for b in range(256))

def make_state(chunk, W):
    state = bytearray(b'\x01' * W)
    state.extend(chunk.translate(TRANS))
    state.append(1)
    state.extend(b'\x01' * W)
    return state

def bidirectional(chunk):
    nl = chunk.find(b'\n')
    W = nl + 1 if nl != -1 else len(chunk) + 1
    s_index = chunk.find(b'S')
    e_index = chunk.find(b'E')
    state = make_state(chunk, W)
    start_pos = s_index + W
    exit_pos = e_index + W
    state[start_pos] = 2
    state[exit_pos] = 3
    f_s = [start_pos]
    f_e = [exit_pos]
    d_s = 0
    d_e = 0
    while f_s and f_e:
        if len(f_s) <= len(f_e):
            nxt = []
            for curr in f_s:
                n = curr - 1
                v = state[n]
                if v == 0:
                    state[n] = 2
                    nxt.append(n)
                elif v == 3:
                    return d_s + d_e + 1
                n = curr + 1
                v = state[n]
                if v == 0:
                    state[n] = 2
                    nxt.append(n)
                elif v == 3:
                    return d_s + d_e + 1
                n = curr - W
                v = state[n]
                if v == 0:
                    state[n] = 2
                    nxt.append(n)
                elif v == 3:
                    return d_s + d_e + 1
                n = curr + W
                v = state[n]
                if v == 0:
                    state[n] = 2
                    nxt.append(n)
                elif v == 3:
                    return d_s + d_e + 1
            f_s = nxt
            d_s += 1
        else:
            nxt = []
            for curr in f_e:
                n = curr - 1
                v = state[n]
                if v == 0:
                    state[n] = 3
                    nxt.append(n)
                elif v == 2:
                    return d_s + d_e + 1
                n = curr + 1
                v = state[n]
                if v == 0:
                    state[n] = 3
                    nxt.append(n)
                elif v == 2:
                    return d_s + d_e + 1
                n = curr - W
                v = state[n]
                if v == 0:
                    state[n] = 3
                    nxt.append(n)
                elif v == 2:
                    return d_s + d_e + 1
                n = curr + W
                v = state[n]
                if v == 0:
                    state[n] = 3
                    nxt.append(n)
                elif v == 2:
                    return d_s + d_e + 1
            f_e = nxt
            d_e += 1
    return -1
def hybrid(chunk, W, s_index, e_index, manhattan):
    state = make_state(chunk, W)
    s_pos = s_index + W
    e_pos = e_index + W
    e_row, e_col = divmod(e_index, W)
    g = [0] * len(state)
    state[e_pos] = 3
    g[e_pos] = -1
    frontier = [e_pos]
    dist = 0
    seen = 1
    while frontier and seen <= FLOOD_CAP:
        next_frontier = []
        for p in frontier:
            for offset in (-1, 1, -W, W):
                q = p + offset
                if state[q] == 0:
                    if q == s_pos:
                        return dist + 1
                    state[q] = 3
                    g[q] = -(dist + 2)
                    next_frontier.append(q)
                    seen += 1
        frontier = next_frontier
        dist += 1
    if not frontier:
        return -1
    best = 2147483647
    state[s_pos] = 2
    g[s_pos] = 1
    buckets = [[] for _ in range(manhattan + 1)]
    buckets[manhattan].append(s_pos)
    f = manhattan
    expansions = 0
    expansion_cap = EXPANSION_CAP_BASE + 8 * manhattan
    f_cap = manhattan + 300 + manhattan // 3
    while f < len(buckets):
        if f >= best:
            return best
        if not buckets[f]:
            f += 1
            continue
        p = buckets[f].pop()
        if g[p] <= 0:
            continue
        gg = g[p] - 1
        row, col = divmod(p - W, W)
        h = abs(row - e_row) + abs(col - e_col)
        if gg + h != f:
            continue
        if p == e_pos:
            return gg
        expansions += 1
        if expansions > expansion_cap or f > f_cap:
            return None
        ng = gg + 1
        for q, hh in (
            (p - 1, h - 1 if col > e_col else h + 1),
            (p + 1, h - 1 if col < e_col else h + 1),
            (p - W, h - 1 if row > e_row else h + 1),
            (p + W, h - 1 if row < e_row else h + 1),
        ):
            st = state[q]
            if st == 1:
                continue
            elif st == 3:
                cand = ng - g[q] - 1
                if cand < best:
                    best = cand
            elif g[q] == 0 or ng < g[q] - 1:
                g[q] = ng + 1
                state[q] = 2
                nf = ng + hh
                while nf >= len(buckets):
                    buckets.append([])
                buckets[nf].append(q)
    return best if best < 2147483647 else -1

def solve_one(chunk):
    nl = chunk.find(b'\n')
    W = nl + 1 if nl != -1 else len(chunk) + 1
    s_index = chunk.find(b'S')
    e_index = chunk.find(b'E')
    s_row, s_col = divmod(s_index, W)
    e_row, e_col = divmod(e_index, W)
    manhattan = abs(s_row - e_row) + abs(s_col - e_col)
    walls = chunk.count(b'#')
    if walls == 0:
        return manhattan
    lo_c = s_col if s_col < e_col else e_col
    hi_c = e_col if s_col < e_col else s_col
    lo_r = s_row if s_row < e_row else e_row
    hi_r = e_row if s_row < e_row else s_row
    if (b'#' not in chunk[s_row * W + lo_c:s_row * W + hi_c + 1]
            and b'#' not in chunk[lo_r * W + e_col:(hi_r + 1) * W + e_col:W]):
        return manhattan
    if (b'#' not in chunk[lo_r * W + s_col:(hi_r + 1) * W + s_col:W]
            and b'#' not in chunk[e_row * W + lo_c:e_row * W + hi_c + 1]):
        return manhattan
    if len(chunk) >= MIN_HYBRID_SIZE and 10 * walls <= 3 * len(chunk):
        res = hybrid(chunk, W, s_index, e_index, manhattan)
        if res is not None:
            return res
    return bidirectional(chunk)

def solve_data(data):
    if data and data[-1] == 10:
        data = data[:-1]
    chunks = data.split(b'\n\n')
    answers = [str(solve_one(c)).encode() for c in chunks]
    return b'\n'.join(answers) + b'\n'

def main():
    import os, sys
    if os.path.isdir('/input') and os.listdir('/input'):
        names = sorted(os.listdir('/input'))
        in_name = names[0]
        in_path = os.path.join('/input', in_name)
        with open(in_path, 'rb') as f:
            data = f.read()
        os.makedirs('/output', exist_ok=True)
        if in_name.endswith('.in'):
            out_name = in_name[:-3] + '.out'
        else:
            out_name = in_name + '.out'
        out_path = os.path.join('/output', out_name)
        with open(out_path, 'wb') as f:
            f.write(solve_data(data))
    else:
        sys.stdout.buffer.write(solve_data(sys.stdin.buffer.read()))

if __name__ == '__main__':
    main()
