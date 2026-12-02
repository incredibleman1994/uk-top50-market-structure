"""Layout helper for the collaboration network (no plotting-library dependency)."""
from __future__ import annotations

import networkx as nx
import numpy as np


def packed_layout(H, ncols=4, seed=3):
    """Lay out every connected component on its own, then pack them on a grid.
    The largest component is given two grid cells so it stays legible."""
    comps = sorted(nx.connected_components(H), key=len, reverse=True)
    has_big = bool(comps) and len(comps[0]) >= 10
    pos = {}
    for i, comp in enumerate(comps):
        sub = H.subgraph(comp)
        big = i == 0 and has_big
        if len(comp) > 2:
            local = nx.spring_layout(sub, seed=seed, k=(2.2 if big else 1.4) / np.sqrt(len(comp)), iterations=400)
        else:
            local = {n: np.array([j, 0.0]) for j, n in enumerate(comp)}
        xy = np.array(list(local.values()), dtype=float)
        xy = xy - xy.mean(axis=0)
        span = np.abs(xy).max() or 1.0
        scale = 1.55 if big else 0.6 + 0.5 * min(len(comp) / 19, 1.0)
        xy = xy / span * scale
        slot = 0 if big else (i + 1 if has_big else i)   # largest occupies slots 0-1
        row, col = divmod(slot, ncols)
        cx = col * 3.2 + (1.6 if big else 0)
        for n, (x, y) in zip(local.keys(), xy):
            pos[n] = (cx + x, -row * 2.7 + y)
    return pos
