"""plotting_utilities: shared matplotlib helpers.

Subpackages and modules, each imported on its own:

- ``plotting_utilities.axis_scales``: tick marks and bounds for compressed
  (asinh / asinh2) axes, for amounts and for ratios labeled in percent change.
  Needs only numpy and matplotlib.
- ``plotting_utilities.maps``: global maps (Equal Earth projection, simplified
  coastlines) with contours whose line weight shows statistical confidence.
  Needs the ``maps`` extra (cartopy, shapely, contourpy).

Nothing is imported here, so ``import plotting_utilities.axis_scales`` works
without cartopy installed.
"""

__version__ = "0.2.0"
