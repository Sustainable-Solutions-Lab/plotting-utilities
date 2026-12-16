"""Global maps whose contour lines show statistical confidence by their weight.

Conventions (merged from ``~/amoc-analysis/src/output.py`` and
``~/extreme-departures/departures/maps.py``, where this code started):

- Maps use the Equal Earth projection (``map_axes``).
- Coastlines are the Natural Earth 110 m set, simplified to about 1 degree and
  without small islands, so vector PDFs stay small (``draw_coastlines``).
- Fields are drawn with ``draw_field``, which projects the cell corners once and
  calls ``pcolormesh`` in map coordinates. Cartopy's own
  ``pcolormesh(transform=...)`` does the same job but spends about 1.3 s a panel
  checking for cells that wrap around the map edge.
- Confidence is never shown by stippling or hatching. The field is contoured at
  its colorbar ticks (``colorbar_levels``), and each piece of contour is drawn
  heavy black where the field is significant and thin light grey where it is not
  (``contour_significant``). A contour runs unbroken and changes weight at the
  edge of the significant region. More than one threshold may be given (e.g.
  p <= 0.05 and p <= 0.01), with one line style per confidence class.
- Maps with no significance test can still carry the light contours
  (``contour_levels``).

Grids: a field is a 2-D ``(lat, lon)`` array on 1-D ``lat`` and ``lon`` cell
centres. Spacing need not be even, latitude may run either way, and longitude
may run -180..180 or 0..360. A grid that spans all longitudes is treated as
global: it is drawn and contoured across the map's edge meridian without a gap.
A regional grid must not cross the edge meridian (180 degrees on a map centred
on 0). Pass numpy arrays; for an xarray DataArray ``da``, pass
``da["lat"].values, da["lon"].values, da.values``.
"""

import functools

import cartopy.crs as ccrs
import cartopy.feature as cfeature
import contourpy
import numpy as np
import shapely
from matplotlib.collections import LineCollection
from matplotlib.ticker import MaxNLocator

PROJECTION = ccrs.EqualEarth()  # default for all maps (UN guidance)
DATA_CRS = ccrs.PlateCarree()

COASTLINE_TOLERANCE = 1.0  # degrees, Douglas-Peucker
COASTLINE_MIN_LENGTH = 5.0  # degrees; shorter lines (small islands) are dropped

# Confidence classes for ``contour_significant``. With n thresholds there are
# n + 1 classes, listed from least to most confident: class k holds the
# segments whose p-value is at or below k of the thresholds. Lines are solid
# throughout, so a project can keep dashes for something else.
SIGNIFICANCE_THRESHOLDS = (0.05,)
CONTOUR_COLORS = ("0.75", "black")
CONTOUR_WIDTHS = (0.4, 0.7)
CONTOUR_NAMES = ("light grey", "black")  # for the legend text

COLORBAR_MAX_TICKS = 8


# --- Axes and coastlines -------------------------------------------------------

def map_axes(fig, *args, projection=PROJECTION, **kwargs):
    """A global map axes, e.g. ``map_axes(fig, 3, 2, 1)`` (args as ``add_subplot``)."""
    ax = fig.add_subplot(*args, projection=projection, **kwargs)
    ax.set_global()
    ax.spines["geo"].set_edgecolor("#c2c2c2")
    return ax


@functools.cache
def coarse_coastline(tolerance=COASTLINE_TOLERANCE, min_length=COASTLINE_MIN_LENGTH):
    """Simplified global coastline as an array of Shapely LineStrings (lon/lat).

    Natural Earth 110 m coastline, Douglas-Peucker simplified with ``tolerance``
    degrees, without lines shorter than ``min_length`` degrees. Still finer than
    a 1-2 degree model grid, with about a fifth of the vertices of the 110 m set.
    """
    lines = shapely.get_parts(np.array(list(
        cfeature.NaturalEarthFeature("physical", "coastline", "110m").geometries())))
    return shapely.simplify(lines[shapely.length(lines) >= min_length], tolerance)


def draw_coastlines(ax, color="black", linewidth=0.5):
    """Draw ``coarse_coastline`` on a Cartopy map ``ax``."""
    ax.add_geometries(coarse_coastline(), crs=DATA_CRS, facecolor="none",
                      edgecolor=color, linewidth=linewidth)


# --- Grids ---------------------------------------------------------------------

def _central_lon(ax):
    return float(getattr(ax.projection, "proj4_params", {}).get("lon_0", 0.0))


EDGE_NUDGE = 1e-6  # degrees


def _project(ax, lon, lat, central):
    """Map coordinates (x, y) of lon/lat points, for a map centred on ``central``.

    Points on the edge meridian are first moved ``EDGE_NUDGE`` degrees inward:
    projected as they are, one side of the edge can land on the other side and
    a cell or segment ending there would be drawn across the whole map.
    """
    lon = np.clip(lon, central - 180.0 + EDGE_NUDGE, central + 180.0 - EDGE_NUDGE)
    return ax.projection.transform_points(DATA_CRS, lon, lat)[..., :2]


def _prepare(lat, lon, *fields, central=0.0):
    """Put a grid in drawing order.

    Returns ``lat`` ascending, ``lon`` ascending within
    [central - 180, central + 180) (as given, for a regional grid that needs
    no relabelling), the fields reordered to match with masked values as NaN,
    and whether the grid spans all longitudes.
    """
    lat = np.asarray(lat, dtype=float)
    lon = np.asarray(lon, dtype=float)
    if lat.ndim != 1 or lon.ndim != 1 or lat.size < 2 or lon.size < 2:
        raise ValueError("lat and lon must be 1-D with at least 2 values each")
    fields = [np.ma.asarray(f, dtype=float).filled(np.nan) for f in fields]
    for f in fields:
        if f.shape != (lat.size, lon.size):
            raise ValueError(f"field shape {f.shape} does not match "
                             f"(lat, lon) = ({lat.size}, {lon.size})")
    if lat[0] > lat[-1]:
        lat = lat[::-1]
        fields = [f[::-1] for f in fields]
    if np.any(np.diff(lat) <= 0):
        raise ValueError("lat must be strictly monotonic")

    west = central - 180.0
    relabelled = (lon - west) % 360.0 + west
    order = np.argsort(relabelled, kind="stable")
    sorted_lon = relabelled[order]
    if np.any(np.diff(sorted_lon) <= 0):
        raise ValueError("lon has repeated values (modulo 360)")
    # global: no gap around the circle much wider than the grid spacing
    gaps = np.append(np.diff(sorted_lon), sorted_lon[0] + 360.0 - sorted_lon[-1])
    is_global = gaps.max() <= 1.5 * np.median(gaps)
    if not is_global and np.any(np.diff(order) != 1):
        raise ValueError(f"a regional grid must not cross the map's edge meridian "
                         f"({west + 360:g} degrees)")
    return lat, sorted_lon, [f[:, order] for f in fields], is_global


def _edges(centres):
    mid = (centres[1:] + centres[:-1]) / 2
    return np.concatenate([[2 * centres[0] - mid[0]], mid, [2 * centres[-1] - mid[-1]]])


def _close_seam(lon, field, west):
    """Extend a global grid to exactly [west, west + 360], so contours reach the
    map edge on both sides: the value on the edge meridian is interpolated
    between the two columns that straddle it."""
    across, first = lon[-1] - 360.0, lon[0]
    if first == west:
        return np.append(lon, west + 360.0), np.concatenate([field, field[:, :1]], axis=1)
    w = (west - across) / (first - across)
    seam = (1 - w) * field[:, -1:] + w * field[:, :1]
    return (np.concatenate([[west], lon, [west + 360.0]]),
            np.concatenate([seam, field, seam], axis=1))


def _nearest(centres, values):
    """Indices ``(a, b)`` of the nearest of the ascending ``centres`` to each of
    ``values``. ``b`` differs from ``a`` only where a value lies midway between
    two centres; then ``a`` and ``b`` are both of them.

    Such ties are common, not rare: a contour segment that crosses a grid quad
    from one side to the opposite side has its midpoint exactly midway.
    """
    i = np.clip(np.searchsorted(centres, values), 1, centres.size - 1)
    below, above = values - centres[i - 1], centres[i] - values
    tie = np.abs(below - above) <= 1e-9 * (centres[i] - centres[i - 1])
    a = np.where(tie | (below < above), i - 1, i)
    return a, np.where(tie, i, a)


# --- Filled fields ---------------------------------------------------------------

def draw_field(ax, lat, lon, field, **kwargs):
    """``pcolormesh`` of a ``(lat, lon)`` field on map ``ax``; returns the mesh.

    Cells are drawn as projected quadrilaterals, with their outer edges clipped
    to the globe. On a global grid the columns next to the map's edge meridian
    are repeated across it, so no cell straddles the edge and none is missing.
    ``kwargs`` go to ``pcolormesh`` (``cmap``, ``vmin``, ``vmax``, ``rasterized``).
    """
    central = _central_lon(ax)
    lat, lon, (field,), is_global = _prepare(lat, lon, field, central=central)
    if is_global:
        lon = np.concatenate([[lon[-1] - 360.0], lon, [lon[0] + 360.0]])
        field = np.concatenate([field[:, -1:], field, field[:, :1]], axis=1)
    lon_edges = np.clip(_edges(lon), central - 180.0, central + 180.0)
    lat_edges = np.clip(_edges(lat), -90.0, 90.0)
    keep = np.flatnonzero(np.diff(lon_edges) > 0)  # drop cells clipped to nothing
    lon_edges = lon_edges[keep[0]:keep[-1] + 2]
    field = field[:, keep[0]:keep[-1] + 1]
    corners = _project(ax, *np.meshgrid(lon_edges, lat_edges), central)
    return ax.pcolormesh(corners[..., 0], corners[..., 1], np.ma.masked_invalid(field),
                         shading="flat", **kwargs)


def colorbar_levels(vmin, vmax, max_ticks=COLORBAR_MAX_TICKS):
    """Round tick values within [``vmin``, ``vmax``]: a map's colorbar ticks and
    the levels of its contours."""
    ticks = MaxNLocator(nbins=max_ticks).tick_values(vmin, vmax)
    tol = 1e-9 * abs(vmax - vmin)
    return ticks[(ticks >= vmin - tol) & (ticks <= vmax + tol)]


# --- Contours --------------------------------------------------------------------

def _contour_segments(lat, lon, field, levels, is_global, central):
    """Line segments ``(n, 2, 2)`` in lon/lat of ``field`` contoured at ``levels``."""
    if is_global:
        lon, field = _close_seam(lon, field, central - 180.0)
    gen = contourpy.contour_generator(lon, lat, np.ma.masked_invalid(field))
    return np.concatenate(
        [np.stack([line[:-1], line[1:]], axis=1)
         for level in levels for line in gen.lines(level)] + [np.empty((0, 2, 2))])


def _add_segments(ax, segments, colors, linewidths, central):
    projected = _project(ax, segments[:, :, 0], segments[:, :, 1], central)
    ax.add_collection(LineCollection(projected, colors=colors, linewidths=linewidths,
                                     linestyles="solid"), autolim=False)


def contour_levels(ax, lat, lon, field, levels, color=CONTOUR_COLORS[0],
                   linewidth=CONTOUR_WIDTHS[0]):
    """Contour ``field`` at ``levels`` (e.g. its colorbar ticks) in one light style,
    for maps with no significance test."""
    central = _central_lon(ax)
    lat, lon, (field,), is_global = _prepare(lat, lon, field, central=central)
    _add_segments(ax, _contour_segments(lat, lon, field, levels, is_global, central),
                  color, linewidth, central)


def contour_significant(ax, lat, lon, field, pvalue, levels,
                        thresholds=SIGNIFICANCE_THRESHOLDS, colors=CONTOUR_COLORS,
                        linewidths=CONTOUR_WIDTHS):
    """Contour ``field`` at ``levels``, with line weight showing confidence.

    By default: black where ``pvalue`` <= 0.05, thin light grey where not.
    ``thresholds`` holds n p-value thresholds; ``colors`` and ``linewidths``
    hold n + 1 styles, from least to most confident. For example
    ``thresholds=(0.05, 0.01), colors=("0.75", "black", "black"),
    linewidths=(0.4, 0.7, 1.2)`` adds heavier black for p <= 0.01.

    The field is contoured once, and each segment takes the p-value of the grid
    cell nearest its midpoint, so a contour runs unbroken and changes style at
    the edge of a confidence region. A segment midway between cells (a common
    case) takes the largest of their p-values: it is shown as confident only if
    the cells on both sides are. NaN p-values are ignored, and segments with
    only NaN p-values nearby are left out. More confident segments are drawn
    on top.
    """
    thresholds = np.sort(np.atleast_1d(np.asarray(thresholds, dtype=float)))
    if len(colors) != thresholds.size + 1 or len(linewidths) != thresholds.size + 1:
        raise ValueError(f"{thresholds.size} thresholds need {thresholds.size + 1} "
                         f"colors and linewidths, least confident first")
    central = _central_lon(ax)
    lat, lon, (field, pvalue), is_global = _prepare(lat, lon, field, pvalue,
                                                    central=central)
    segments = _contour_segments(lat, lon, field, levels, is_global, central)
    mid = segments.mean(axis=1)
    if is_global:  # nearest cell may lie across the edge meridian
        wrapped = np.concatenate([[lon[-1] - 360.0], lon, [lon[0] + 360.0]])
        js = [(j - 1) % lon.size for j in _nearest(wrapped, mid[:, 0])]
    else:
        js = _nearest(lon, mid[:, 0])
    segment_p = np.fmax.reduce(  # fmax: NaN only where all candidates are NaN
        np.stack([pvalue[i, j] for i in _nearest(lat, mid[:, 1]) for j in js]), axis=0)
    keep = np.isfinite(segment_p)
    confidence = (segment_p[keep, None] <= thresholds[None, :]).sum(axis=1)
    order = np.argsort(confidence, kind="stable")
    _add_segments(ax, segments[keep][order], [colors[k] for k in confidence[order]],
                  [linewidths[k] for k in confidence[order]], central)


def significance_key(thresholds=SIGNIFICANCE_THRESHOLDS, names=CONTOUR_NAMES):
    """Legend text for ``contour_significant``, most confident first.

    ``names`` describes the n + 1 line styles, least confident first. The
    default gives "black contours: p ≤ 0.05; light grey contours: not significant".
    """
    thresholds = np.sort(np.atleast_1d(np.asarray(thresholds, dtype=float)))
    if len(names) != thresholds.size + 1:
        raise ValueError(f"{thresholds.size} thresholds need {thresholds.size + 1} names")
    # class k (k >= 1) is p <= thresholds[n - k]
    parts = [f"{names[k]} contours: p ≤ {thresholds[thresholds.size - k]:g}"
             for k in range(thresholds.size, 0, -1)]
    return "; ".join(parts + [f"{names[0]} contours: not significant"])


SIGNIFICANCE_CONTOUR_KEY = significance_key()
