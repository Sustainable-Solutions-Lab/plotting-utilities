"""Colorbars for ratio data (1.0 = no change), labeled in percent change.

The colorbar counterpart of the ratio axes: the field is colored by its
transformed values (ln ratio, or its asinh / asinh2 compression), and the
colorbar ticks are labeled in percent change (-50%, 0%, +100%, ...).
"""

from collections import namedtuple

import numpy as np
from matplotlib.colors import Normalize

from .plotting import RATIO_AXIS_KINDS
from .ratio_percent_ticks import (
    format_percent,
    get_axis_bounds_and_ticks_ratio_compressed,
    get_axis_bounds_and_ticks_ratio_pct,
    ratio_axis_transform,
)

RatioColorbar = namedtuple("RatioColorbar", "transform norm ticks labels")


def get_colorbar_ratio(ratio_data, kind="log", scale=None, symmetric=True, padding=0.0):
    """Transform, norm, ticks and percent labels for a colorbar of ratios.

    Args:
        ratio_data: the ratios (NaN and values <= 0 are ignored), or just
            ``[min, max]`` of the color range wanted. Values beyond that range
            saturate; pass ``extend="both"`` to ``colorbar`` to show it.
        kind: "log" (ln ratio), or "asinh" / "asinh2" for ratios spanning
            orders of magnitude (see README: The scales).
        scale: for "asinh" / "asinh2", where compression starts, in log-ratio
            units (0.3 is a reasonable start).
        symmetric: make the color range symmetric about 0%, so a diverging
            colormap puts its centre (white) at no change. Default True.
        padding: margin beyond the outermost ticks, as a fraction of the range.

    Returns:
        A ``RatioColorbar(transform, norm, ticks, labels)``: color
        ``transform(ratios)`` with ``norm``, then give the colorbar ``ticks``
        and ``labels``::

            cb = get_colorbar_ratio(ratios)
            mesh = ax.pcolormesh(..., cb.transform(ratios), cmap=SPECTRAL_WHITE,
                                 norm=cb.norm)   # from plotting_utilities.colormaps
            cbar = fig.colorbar(mesh, ticks=cb.ticks)
            cbar.set_ticklabels(cb.labels)

        On a map with significance contours, ``ticks`` also serve as the
        contour levels of the transformed field.
    """
    if kind not in RATIO_AXIS_KINDS:
        raise ValueError(f"kind must be one of {RATIO_AXIS_KINDS}, got {kind!r}")
    r = np.asarray(ratio_data, dtype=float).ravel()
    r = r[np.isfinite(r) & (r > 0)]
    if r.size == 0:
        raise ValueError("ratio_data has no finite positive values")
    data_range = [r.min(), r.max()]

    if kind == "log":
        bounds, ticks, pct = get_axis_bounds_and_ticks_ratio_pct(
            data_range, padding=padding, symmetric=symmetric)
        labels = [format_percent(p) for p in pct]

        def forward(z):
            return z
    else:
        if scale is None:
            raise ValueError(f"kind={kind!r} needs a scale (in log-ratio units, e.g. 0.3)")
        bounds, ticks, labels = get_axis_bounds_and_ticks_ratio_compressed(
            data_range, scale, kind, padding=padding, symmetric=symmetric)

        def forward(z):
            return ratio_axis_transform(z, scale, kind)

    def transform(ratios):
        """Color-space values of ``ratios``; NaN where a ratio is not positive."""
        ratios = np.asarray(ratios, dtype=float)
        with np.errstate(divide="ignore", invalid="ignore"):
            z = np.where(ratios > 0, np.log(np.where(ratios > 0, ratios, 1.0)), np.nan)
        return forward(z)

    return RatioColorbar(transform, Normalize(vmin=bounds[0], vmax=bounds[1]),
                         np.asarray(ticks), list(labels))
