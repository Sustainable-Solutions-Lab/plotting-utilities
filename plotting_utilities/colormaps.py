"""Colormaps.

``SPECTRAL_WHITE`` is matplotlib's Spectral ramp (red - orange - yellow - green -
blue) with true white at its midpoint. On a diverging map it shows intermediate
values better than a two-hue map such as ``RdBu``, because the hue keeps
changing along each half, while values near the centre fade to white as on
``RdBu``. Low values are red and high values blue; use ``SPECTRAL_WHITE_R``
for the reverse (e.g. warming in red).

Use it with bounds symmetric about the centre value (0, or a ratio of 1) so
that white falls there. Spectral is not designed to be colour-blind safe: its
red and green sides are hard to tell apart for red-green colour-blind readers,
so don't let a figure's message rest on that contrast alone.

Importing this module also registers both maps with matplotlib, as
``"spectral_white"`` and ``"spectral_white_r"``, so ``cmap="spectral_white"``
works anywhere.
"""

import matplotlib
import numpy as np
from matplotlib.colors import LinearSegmentedColormap


def spectral_white(name="spectral_white", n=255):
    """Spectral with true white at the midpoint.

    The ramp follows Spectral to 40% and from 60% of the way along, and fades
    to white between, so values within about a fifth of the range of the
    centre are pale. ``n`` is odd so that one color sits exactly at the
    midpoint and is pure white.
    """
    spectral = matplotlib.colormaps["Spectral"]
    stops = [
        (0.0, spectral(0.02)),
        (0.40, spectral(0.34)),
        (0.50, (1.0, 1.0, 1.0)),
        (0.60, spectral(0.66)),
        (1.0, spectral(0.98)),
    ]
    return LinearSegmentedColormap.from_list(
        name, [(x, tuple(np.asarray(c, dtype=float)[:3])) for x, c in stops], N=n)


SPECTRAL_WHITE = spectral_white()
SPECTRAL_WHITE_R = SPECTRAL_WHITE.reversed(name="spectral_white_r")

for _cmap in (SPECTRAL_WHITE, SPECTRAL_WHITE_R):
    if _cmap.name not in matplotlib.colormaps:
        matplotlib.colormaps.register(_cmap)
