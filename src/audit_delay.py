"""audit_delay: in every changed region of the final build, a delayed branch followed by a PC-relative load (mov.w/mov.l @PC, mova)."""
import io, contextlib, importlib, sys, jpatch as J
v = int(sys.argv[1]) if len(sys.argv) > 1 else 26
M = importlib.import_module('make_v%d' % v)
with contextlib.redirect_stdout(io.StringIO()): F, L = M.build(J.orig_files())
O = J.orig_files(); bad = []
def delayed(op):
    return (op >> 12) in (0xA, 0xB) or (op & 0xFF00) in (0x8D00, 0x8F00) or op in (0x000B, 0x002B) or (op & 0xF0FF) in (0x402B, 0x400B, 0x0003, 0x0023)
for n in F:
    f, o = F[n], O[n]
    for i in range(0, min(len(f), len(o)) - 3, 2):
        if f[i:i + 4] != o[i:i + 4]:
            op = f[i] | f[i + 1] << 8; nx = f[i + 2] | f[i + 3] << 8
            if delayed(op) and (nx >> 12 in (0x9, 0xD) or nx >> 8 == 0xC7):
                bad.append('%s %08X %04X %04X' % (n, J.BASES[n] + i, op, nx))
print('%d suspicious pairs' % len(bad)); print('\n'.join(bad[:40]))
