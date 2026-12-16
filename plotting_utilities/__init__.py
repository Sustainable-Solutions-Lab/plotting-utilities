"""plotting_utilities: shared matplotlib helpers.

Subpackages and modules, each imported on its own:

- ``plotting_utilities.axis_scales``: tick marks and bounds for compressed
  (asinh / asinh2) axes, for amounts and for ratios labeled in percent change,
  and colorbars for ratios labeled the same way. Needs only numpy and
  matplotlib.
- ``plotting_utilities.colormaps``: ``SPECTRAL_WHITE``, a Spectral ramp with
  true white at its centre, for diverging fields where intermediate values
  matter. Needs only matplotlib.
- ``plotting_utilities.maps``: global maps (Equal Earth projection, simplified
  coastlines) with contours whose line weight shows statistical confidence.
  Needs the ``maps`` extra (cartopy, shapely, contourpy).

Nothing is imported here, so ``import plotting_utilities.axis_scales`` works
without cartopy installed.
"""

__version__ = "0.3.0"
