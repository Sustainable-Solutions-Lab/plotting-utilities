"""Demo: a map of ratios with a percent-change colorbar, in RdBu and SPECTRAL_WHITE.

A synthetic ratio field (1.0 = no change) from about -65% to +190%, colored by
ln(ratio) with a colorbar labeled in percent change (``get_colorbar_ratio``)
and contoured at the colorbar ticks, heavy where significant. Left: RdBu.
Right: SPECTRAL_WHITE, which tells intermediate values apart better while
keeping white at no change.

Needs the ``maps`` extra: ``pip install -e '.[maps]'``. Writes docs/demo_ratio_maps.png.
"""

import math
import os

import matplotlib.pyplot as plt
import numpy as np

from plotting_utilities.axis_scales import get_colorbar_ratio
from plotting_utilities.colormaps import SPECTRAL_WHITE
from plotting_utilities.maps import (contour_significant, draw_coastlines, draw_field,
                                     map_axes, significance_key)

lat = np.linspace(-90, 90, 73)
lon = np.arange(0, 360, 2.5)
LON, LAT = np.meshgrid(np.radians(lon), np.radians(lat))

# ln(ratio): a broad tropical decline, a northern increase, and a smaller wave
log_ratio = (-0.7 * np.exp(-(np.degrees(LAT) / 25) ** 2) * (1 + 0.4 * np.cos(LON))
             + 0.5 * np.exp(-((np.degrees(LAT) - 55) / 15) ** 2) * (1 + 0.8 * np.sin(LON + 1))
             + 0.2 * np.cos(LAT) * np.sin(3 * LON))
ratio = np.exp(log_ratio)
stderr = 0.12 + 0.35 * np.sin(LAT) ** 2
pvalue = np.vectorize(math.erfc)(np.abs(log_ratio / stderr) / math.sqrt(2))

cb = get_colorbar_ratio(ratio)   # symmetric about 0%, so white sits at no change
values = cb.transform(ratio)

fig = plt.figure(figsize=(11, 3.8))
for k, (title, cmap) in enumerate([("RdBu", "RdBu"), ("SPECTRAL_WHITE", SPECTRAL_WHITE)], 1):
    ax = map_axes(fig, 1, 2, k)
    mesh = draw_field(ax, lat, lon, values, cmap=cmap, norm=cb.norm)
    contour_significant(ax, lat, lon, values, pvalue, cb.ticks)
    draw_coastlines(ax)
    ax.set_title(title, fontsize=10)
    cbar = fig.colorbar(mesh, ax=ax, orientation="horizontal", shrink=0.95, pad=0.04,
                        ticks=cb.ticks, extend="both")
    cbar.set_ticklabels(cb.labels)
    cbar.ax.tick_params(labelsize=8)
    cbar.set_label("change", fontsize=9)
fig.text(0.5, -0.02, significance_key(), ha="center", fontsize=8)

os.makedirs("docs", exist_ok=True)
fig.savefig("docs/demo_ratio_maps.png", dpi=150, bbox_inches="tight")
print("wrote docs/demo_ratio_maps.png")
