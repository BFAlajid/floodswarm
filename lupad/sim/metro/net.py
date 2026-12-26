"""Which streets hang together? Bits that the open map never joined get a short link to the nearest street. What lies farther off than 250 m, such as an island without a bridge, is no place for a car.
The planner does the same with the maps of the app: join() in core/lupad.c."""

import numpy as np, shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def parts(A, B):
    """Two pieces hang together when an end of one lies within 8 m of the other, the rule of the planner."""
    n = len(A)
    tree = shapely.STRtree(shapely.linestrings(np.stack([A, B], 1)))
    q, s = tree.query(shapely.points(np.r_[A, B]), predicate="dwithin", distance=7.9)
    return connected_components(coo_matrix((np.ones(len(q), bool), (q % n, s)), (n, n)), directed=False)[1]


def join(A, B, start, most=250, say=print):
    """Gives back the links (m x 4), and for every piece whether a car from the start can get there on a dry day."""
    links, n = np.zeros((0, 4)), len(A)
    whole = lambda: (np.r_[A, links[:, :2]], np.r_[B, links[:, 2:]])
    for turn in range(6):
        a, b = whole()
        c = parts(a, b)
        on = c == c[start]
        off = np.flatnonzero(~on)
        if turn == 0:
            say(f"{on.sum()} of {n} pieces hang together, {len(np.unique(c[off]))} loose bits with {len(off)} pieces")
        if not len(off):
            break
        t = shapely.STRtree(shapely.linestrings(np.stack([a[on], b[on]], 1)))
        e, who = np.r_[a[off], b[off]], np.r_[c[off], c[off]]
        i, d = t.query_nearest(shapely.points(e), return_distance=True, all_matches=False)
        order = np.argsort(i[0])
        d, j, new = d[order], i[1][order], []
        for k in np.unique(who):
            m = np.flatnonzero(who == k)
            m = m[np.argmin(d[m])]
            if d[m] > most:
                continue
            to = np.array(shapely.shortest_line(shapely.points(e[m]), t.geometries[j[m]]).coords)[-1]
            s = max(1, int(np.ceil(d[m] / 50)))
            p = e[m] + (to - e[m]) * np.linspace(0, 1, s + 1)[:, None]
            new += [np.r_[p[q], p[q + 1]] for q in range(s)]
        if not new:
            break
        links = np.r_[links, np.array(new)]
    a, b = whole()
    c = parts(a, b)
    on = c == c[start]
    say(f"{len(links)} links of up to 50 m, {(~on[:n]).sum()} pieces stay out of reach")
    return links[on[n:]], on[:n]
