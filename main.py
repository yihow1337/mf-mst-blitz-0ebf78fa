"""Minimum spanning tree total weight, read from a file and written to a file.

For each <id>.in in the input directory (/input, or $MAKEFUN_INPUT_DIR) this
writes the total weight of a minimum spanning tree of the whole graph to
<id>.out in the output directory (/output, or $MAKEFUN_OUTPUT_DIR), or -1 when
the graph is not connected.  Standard input and standard output are not used.

Algorithm: Kruskal's, i.e. sort the edges by weight and add each edge whose ends
lie in different components, with a union-find over a flat list of parents
(path halving on lookup, union by size).  Weights reach 2^62 - 1 and a total
reaches about 9.1e22, so every weight and the total stay Python integers: no
float, no fixed-width accumulator.
"""

import os


def solve(data):
    """Return the MST total weight of a graph in the input format, or -1."""
    tok = data.split()
    n = int(tok[0])

    # A single vertex is connected and its tree is empty.  This case has to
    # come first: it is the one graph that needs no edge at all.
    if n == 1:
        return 0
    m = int(tok[1])
    # Fewer than n - 1 edges can never span n vertices (m = 0 included).
    if m < n - 1:
        return -1

    # Convert every token in one pass, then take the three strided slices of
    # the integer list: slicing a list with a step is a C-level copy, which is
    # cheaper than running map(int, ...) over three separate slices of tokens.
    vals = list(map(int, tok))
    us = vals[2::3]
    vs = vals[3::3]
    ws = vals[4::3]

    # Edge indices in order of weight.  Sorting indices against an integer key
    # beats sorting (w, u, v) tuples: tuple comparison is far dearer than the
    # integer comparison the key array gets.
    order = sorted(range(m), key=ws.__getitem__)

    p = list(range(n))
    size = [1] * n
    keep = []
    add = keep.append
    need = n - 1

    for i in order:
        # One step up from each end rejects most edges that lie inside a
        # component: equal parents mean one component, and path halving below
        # leaves both ends pointing at or near their root.  That makes this
        # the usual case, at two lookups and one comparison.
        x = p[us[i]]
        y = p[vs[i]]
        if x != y:
            # Climb to the roots, halving each path on the way up.  A loop
            # (u == v) never gets here: its two ends share a parent.
            while p[x] != x:
                p[x] = x = p[p[x]]
            while p[y] != y:
                p[y] = y = p[p[y]]
            if x != y:
                # Union by size, so the forest stays shallow even on a long
                # chain whose edges arrive in a hostile order.
                if size[x] < size[y]:
                    x, y = y, x
                size[x] += size[y]
                p[y] = x
                add(i)
                need -= 1
                if not need:
                    # n - 1 edges accepted: this is a spanning tree.  Summing
                    # the kept weights here, at C speed, keeps a big-integer
                    # addition out of the loop above.
                    return sum(map(ws.__getitem__, keep))

    # The loop ran out of edges with the forest still in pieces.
    return -1


def main():
    indir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    for name in os.listdir(indir):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(indir, name), "rb") as fh:
            data = fh.read()
        answer = b"%d\n" % solve(data)
        path = os.path.join(outdir, name[:-3] + ".out")
        try:
            with open(path, "wb") as fh:
                fh.write(answer)
        except FileNotFoundError:
            # The output directory is mounted for us, but never lose an answer
            # to a missing one.  Costs nothing when it is there.
            os.makedirs(outdir, exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(answer)


main()

# Every answer is on disk and every file is closed, so there is nothing left to
# flush and no handler to run.  Leaving this way skips interpreter shutdown,
# which would otherwise walk and free the few hundred thousand objects that
# reading and sorting the graph just made.
os._exit(0)
