"""Small SVG path parser (M L H V A Q Z, absolute and relative)."""
import math
import re


def svg_subpaths(d, n_arc=18, n_q=12):
    toks = re.findall(r'[MmLlHhVvAaQqZz]|-?\d*\.?\d+(?:e-?\d+)?', d)
    i, cmd = 0, None
    x = y = 0.0
    subs, cur = [], None
    def num():
        nonlocal i
        v = float(toks[i]); i += 1
        return v
    while i < len(toks):
        if re.match(r'[A-Za-z]', toks[i]):
            cmd = toks[i]; i += 1
        rel = cmd.islower()
        c = cmd.upper()
        if c == 'Z':
            if cur: cur.append(cur[0])
            continue
        if c == 'M':
            nx, ny = num(), num()
            if rel: nx += x; ny += y
            x, y = nx, ny
            cur = [(x, y)]; subs.append(cur)
            cmd = 'l' if rel else 'L'
        elif c == 'L':
            nx, ny = num(), num()
            if rel: nx += x; ny += y
            x, y = nx, ny; cur.append((x, y))
        elif c == 'H':
            nx = num(); x = nx + x if rel else nx; cur.append((x, y))
        elif c == 'V':
            ny = num(); y = ny + y if rel else ny; cur.append((x, y))
        elif c == 'Q':
            cx, cy, nx, ny = num(), num(), num(), num()
            if rel: cx += x; cy += y; nx += x; ny += y
            for k in range(1, n_q + 1):
                t = k / n_q
                cur.append(((1-t)**2*x + 2*(1-t)*t*cx + t*t*nx, (1-t)**2*y + 2*(1-t)*t*cy + t*t*ny))
            x, y = nx, ny
        elif c == 'A':
            rx, ry, phi, fa, fs, nx, ny = num(), num(), num(), num(), num(), num(), num()
            if rel: nx += x; ny += y
            dx, dy = (x - nx) / 2, (y - ny) / 2
            lam = dx*dx/(rx*rx) + dy*dy/(ry*ry)
            if lam > 1: rx *= math.sqrt(lam); ry *= math.sqrt(lam)
            num_ = rx*rx*ry*ry - rx*rx*dy*dy - ry*ry*dx*dx
            den = rx*rx*dy*dy + ry*ry*dx*dx
            co = math.sqrt(max(0.0, num_ / den)) * (-1 if fa == fs else 1)
            cxp, cyp = co*rx*dy/ry, -co*ry*dx/rx
            ccx, ccy = cxp + (x + nx)/2, cyp + (y + ny)/2
            a1 = math.atan2((dy - cyp)/ry, (dx - cxp)/rx)
            a2 = math.atan2((-dy - cyp)/ry, (-dx - cxp)/rx)
            da = a2 - a1
            if fs and da < 0: da += 2*math.pi
            if not fs and da > 0: da -= 2*math.pi
            for k in range(1, n_arc + 1):
                a = a1 + da * k / n_arc
                cur.append((ccx + rx*math.cos(a), ccy + ry*math.sin(a)))
            x, y = nx, ny
    return subs
