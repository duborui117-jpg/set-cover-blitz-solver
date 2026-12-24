"""Exact Set Cover solver: minimum subsets covering the universe, least CPU.

Reads the batch from the single .in file in MAKEFUN_INPUT_DIR (default
/input) and writes one answer per instance to the matching .out file in
MAKEFUN_OUTPUT_DIR (default /output). Python 3.13 standard library only.

Method: bitmask subsets, dominated-subset removal, greedy upper bound,
packing + largest-sizes lower bounds, then iterative-deepening decision
search (can k subsets cover?) branching on the rarest uncovered element,
with a dynamic packing prune, candidate dominance filtering and
memoised failures.
"""

import os


def _solve(u, masks, union_mask):
    full = (1 << u) - 1
    if union_mask != full:
        return -1
    if full in masks:
        return 1

    # Drop dominated subsets: largest first, a subset contained in an
    # already-kept subset can never help.
    kept = []
    kept_union = 0
    for s in sorted(masks, key=int.bit_count, reverse=True):
        if s & ~kept_union:
            kept.append(s)
            kept_union |= s
        elif s & (s - 1):
            for t in kept:
                if s & t == s:
                    break
            else:
                kept.append(s)
    if len(kept) <= 2:
        return len(kept)

    # Relabel elements by ascending degree so the rarest uncovered
    # element is always the lowest set bit of the uncovered mask.
    deg = [0] * u
    for s in kept:
        x = s
        while x:
            b = x & -x
            deg[b.bit_length() - 1] += 1
            x ^= b
    pos = [0] * u
    for i, e in enumerate(sorted(range(u), key=deg.__getitem__)):
        pos[e] = i
    relabelled = []
    for s in kept:
        ns = 0
        x = s
        while x:
            b = x & -x
            ns |= 1 << pos[b.bit_length() - 1]
            x ^= b
        relabelled.append(ns)
    kept = relabelled

    # prefix[k] = most elements any k subsets can cover (by size alone).
    prefix = [0]
    for sz in sorted((s.bit_count() for s in kept), reverse=True):
        prefix.append(prefix[-1] + sz)

    # Greedy upper bound.
    rem = full
    ub = 0
    while rem:
        best_s = 0
        best_g = 0
        for s in kept:
            g = (s & rem).bit_count()
            if g > best_g:
                best_g = g
                best_s = s
        rem &= ~best_s
        ub += 1

    lb = 1
    while prefix[lb] < u:
        lb += 1
    if lb >= ub:
        return ub

    # Per-element covering subsets and conflict masks (union of the
    # subsets containing the element) for the packing bound.
    elem_sets = [[] for _ in range(u)]
    conflict = [0] * u
    for s in kept:
        x = s
        while x:
            b = x & -x
            e = b.bit_length() - 1
            elem_sets[e].append(s)
            conflict[e] |= s
            x ^= b

    def packing(unc, cap):
        """Greedy maximal set of uncovered elements pairwise sharing no
        subset; each needs its own subset, so this bounds k from below."""
        pack = 0
        while unc:
            b = unc & -unc
            pack += 1
            if pack > cap:
                return pack
            unc &= ~conflict[b.bit_length() - 1]
        return pack

    pack = packing(full, ub)
    if pack > lb:
        lb = pack
        if lb >= ub:
            return ub

    fail = {}
    bit_count = int.bit_count

    def can_cover(unc, k):
        if unc == 0:
            return True
        if k == 0 or bit_count(unc) > prefix[k]:
            return False
        cands = elem_sets[(unc & -unc).bit_length() - 1]
        if k == 1:
            return any(s & unc == unc for s in cands)
        if fail.get(unc, 0) >= k:
            return False
        if packing(unc, k) > k:
            fail[unc] = k
            return False
        rems = []
        for s in cands:
            r = unc & ~s
            if not r:
                return True
            rems.append(r)
        # Fewest elements left first; drop remainders that contain
        # another remainder (the smaller one dominates).
        rems.sort(key=bit_count)
        filt = []
        for r in rems:
            for fr in filt:
                if fr & r == fr:
                    break
            else:
                filt.append(r)
        k1 = k - 1
        prev = -1
        for r in filt:
            if r != prev:
                prev = r
                if can_cover(r, k1):
                    return True
        fail[unc] = k
        return False

    for limit in range(lb, ub):
        if can_cover(full, limit):
            return limit
    return ub


def solve_all(data):
    it = map(int, data.split())
    nxt = it.__next__
    bit = [1 << i for i in range(40)]
    out = []
    for _ in range(nxt()):
        u = nxt()
        masks = set()
        add = masks.add
        union_mask = 0
        for _ in range(nxt()):
            m = 0
            for _ in range(nxt()):
                m |= bit[nxt()]
            if m:
                add(m)
                union_mask |= m
        out.append(str(_solve(u, masks, union_mask)))
    return out


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    in_name = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))[0]
    with open(os.path.join(in_dir, in_name), "rb") as f:
        data = f.read()
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, in_name[:-3] + ".out"), "w") as f:
        f.write("\n".join(solve_all(data)) + "\n")


if __name__ == "__main__":
    main()
