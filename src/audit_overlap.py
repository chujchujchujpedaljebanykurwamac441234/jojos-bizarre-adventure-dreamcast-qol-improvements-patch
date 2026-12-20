"""audit_overlap: bytes written by version k and changed again by a later version m (v1..v24)."""
import io, contextlib, importlib, jpatch as J
builds = {}
prev = J.orig_files()
owner = {}       # (file, off) -> version that last wrote it
hits = {}
for v in range(1, 27):
    M = importlib.import_module('make_v%d' % v)
    with contextlib.redirect_stdout(io.StringIO()): f, L = M.build(J.orig_files())
    for n in f:
        a, b = prev[n], f[n]
        for i in range(min(len(a), len(b))):
            if a[i] != b[i]:
                k = (n, i)
                if k in owner and owner[k] != v:
                    hits.setdefault((n, owner[k], v), []).append(i)
                owner[k] = v
        for i in range(len(a), len(b)): owner[(n, i)] = v
    prev = f
for (n, k, v), offs in sorted(hits.items(), key=lambda x: (x[0][2], x[0][1])):
    base = J.BASES[n]; offs.sort()
    runs = []; s = offs[0]; p = s
    for o in offs[1:]:
        if o > p + 4: runs.append((s, p)); s = o
        p = o
    runs.append((s, p))
    print('v%d over v%d in %s: %s' % (v, k, n, ', '.join('%08X+%d' % (base + a, b - a + 1) for a, b in runs[:12])))
