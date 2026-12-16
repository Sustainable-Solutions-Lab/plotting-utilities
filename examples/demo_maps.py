"""Demo: a global map whose contour weight shows statistical confidence.

A synthetic trend field on a 2.5-degree grid with longitudes 0 ... 357.5 (as
in many climate models), so the map's edge at 180 degrees falls between grid
columns. Left: the default style, black where p <= 0.05 and light grey where
not. Right: three confidence classes, with heavier black where p <= 0.01.

Needs the ``maps`` extra: ``pip install -e '.[maps]'``. Writes docs/demo_maps.png.
"""

import math
import os

import matplotlib.pyplot as plt
import numpy as np

from plotting_utilities.maps import (colorbar_levels, contour_significant, draw_coastlines,
                                     draw_field, map_axes, significance_key)

lat = np.linspace(-90, 90, 73)
lon = np.arange(0, 360, 2.5)
LON, LAT = np.meshgrid(np.radians(lon), np.radians(lat))

# trend: a wave in longitude and a warming blob in the northern mid-latitudes
trend = (np.cos(LAT) ** 2 * np.sin(2 * LON + 0.5)
         + 1.2 * np.exp(-((np.degrees(LAT) - 50) / 15) ** 2) * np.cos(LON - 1.0))
# standard error grows toward the poles, so high-latitude trends are less certain
stderr = 0.12 + 0.4 * np.sin(LAT) ** 2
pvalue = np.vectorize(math.erfc)(np.abs(trend / stderr) / math.sqrt(2))

bound = 1.6
levels = colorbar_levels(-bound, bound)
styles = [
    ("p ≤ 0.05 (default)", {}, significance_key()),
    ("p ≤ 0.05 and p ≤ 0.01",
     dict(thresholds=(0.05, 0.01), colors=("0.75", "black", "black"),
          linewidths=(0.4, 0.7, 1.4)),
     significance_key((0.05, 0.01), ("light grey", "black", "heavy black"))),
]

fig = plt.figure(figsize=(11, 3.6))
for k, (title, style, key) in enumerate(styles, start=1):
    ax = map_axes(fig, 1, 2, k)
    mesh = draw_field(ax, lat, lon, trend, cmap="RdBu_r", vmin=-bound, vmax=bound)
    contour_significant(ax, lat, lon, trend, pvalue, levels, **style)
    draw_coastlines(ax)
    ax.set_title(title, fontsize=10)
    cbar = fig.colorbar(mesh, ax=ax, orientation="horizontal", shrink=0.7, pad=0.04,
                        ticks=levels)
    cbar.ax.tick_params(labelsize=8)
    cbar.set_label("trend (units per decade)", fontsize=9)
    ax.text(0.5, -0.42, key, transform=ax.transAxes, ha="center", fontsize=8)

os.makedirs("docs", exist_ok=True)
fig.savefig("docs/demo_maps.png", dpi=150, bbox_inches="tight")
print("wrote docs/demo_maps.png")
