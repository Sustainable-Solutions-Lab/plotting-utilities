# plotting-utilities

Shared matplotlib helpers, kept in one package so that every project draws its
figures with the same code:

- **Axis scales** (`plotting_utilities.axis_scales`): tick marks and bounds for
  compressed (asinh / asinh2) axes, for amounts and for ratios labeled in
  percent change, and colorbars for ratios labeled the same way. Needs only
  numpy and matplotlib.
- **Colormaps** (`plotting_utilities.colormaps`): `SPECTRAL_WHITE`, a Spectral
  ramp with true white at its centre, for diverging fields where intermediate
  values matter.
- **Maps** (`plotting_utilities.maps`): global maps in which the weight of the
  contour lines shows statistical confidence: heavy black where a field is
  significant, light grey where it is not. Needs cartopy (the `maps` extra).

## Install

```bash
pip install "plotting-utilities[maps] @ git+https://github.com/Sustainable-Solutions-Lab/plotting-utilities.git"
```

or, in a `requirements.txt`:

```
plotting-utilities[maps] @ git+https://github.com/Sustainable-Solutions-Lab/plotting-utilities.git
```

Leave out `[maps]` if you need only the axis scales; then cartopy is not
installed. To pin a version, so that figures stay reproducible, append
`@<tag or commit>` to the URL. To edit the library while using it, clone it and
run `pip install -e "path/to/plotting-utilities[maps]"`.

Each part is imported on its own:

```python
from plotting_utilities.axis_scales import get_axis_bounds_and_ticks_ratio_compressed
from plotting_utilities.maps import draw_field, contour_significant
```

## Axis scales

Tick marks and axis bounds for **compressed plot axes**: axes that stay linear
near zero but squeeze the tails, so that small changes and enormous ones can be
read on the same plot.

It handles two kinds of data:

- **Ratios** (1.0 = no change), labeled as percent change. A ratio axis can run
  from -99.99999% to +10¹²% while ±20% still gets a readable share of it.
- **Amounts** (positive, negative or zero), labeled with the amounts themselves.

For each kind there are two compressed scales, **asinh** and **asinh2**,
alongside plain log (ratios) and linear axes.

![Ratio data on a log axis, an asinh axis and an asinh2 axis](docs/demo_compressed_ratio_axes.png)

*The same ratio data on three axes. On the plain log axis (left), groups A, B
and C, which differ by tens of percent, are squashed into a line by the "Wild"
group, which spans 18 orders of magnitude. asinh (middle) and asinh2 (right)
keep the interesting range readable and still show every point.*

### Quick start

A ratio axis compressed with asinh2:

```python
import numpy as np
import matplotlib.pyplot as plt
from plotting_utilities.axis_scales import get_axis_bounds_and_ticks_ratio_compressed, ratio_axis_transform

x = np.arange(200)
ratios = np.exp(np.random.default_rng(0).normal(0, 4, x.size))   # ratio data, 1.0 = no change
scale, kind = 0.3, 'asinh2'

fig, ax = plt.subplots()
ax.scatter(x, ratio_axis_transform(np.log(ratios), scale, kind), s=4)   # plot TRANSFORMED values
bounds, ticks, labels = get_axis_bounds_and_ticks_ratio_compressed(ratios, scale, kind)
ax.set_ylim(bounds)
ax.set_yticks(ticks)
ax.set_yticklabels(labels)        # labels are strings such as '-99.999%', '+50%', '$+10^{6}\%$'
ax.axhline(0, color='k', lw=0.8)  # 0 maps to 0, so the "no change" line needs no transform
```

The pattern is the same for every axis type in this package. You transform the
data yourself and plot the transformed values, so the y-axis runs in
transformed units. A `get_axis_bounds_and_ticks_*` function then supplies the
limits, the tick positions (in transformed units) and the labels (in original
units).

### The scales

#### Definitions

Let `z` be the quantity being compressed and `s > 0` the `scale`:

| `kind` | Forward: plotted value `u` | Inverse | Near 0 | Tails grow like |
|--------|----------------------------|---------|--------|-----------------|
| `'asinh'`  | `u = asinh(z / s)`        | `z = s · sinh(u)`       | `u ≈ z / s` | `ln |z|` |
| `'asinh2'` | `u = asinh(asinh(z / s))` | `z = s · sinh(sinh(u))` | `u ≈ z / s` | `ln ln |z|` |

`asinh(x) = ln(x + √(x² + 1))` is linear for `|x| ≪ 1` and behaves like
`sign(x) · ln(2|x|)` for `|x| ≫ 1`. Both transforms are therefore odd (`−z` maps
to `−u`), smooth, defined for every real `z` including zero and negatives, and
linear with slope `1/s` across `±s`. Beyond `±s`, asinh compresses
logarithmically and asinh2 compresses doubly logarithmically.

Unlike matplotlib's `symlog`, which joins a linear piece to two log pieces,
these transforms have no kink where the regimes meet.

#### What `z` is

- **Amounts:** `z` is the amount itself.
- **Ratios:** `z = ln(ratio)`, the natural-log ratio, **not** the percent
  change. Percent change is bounded below at -100% and unbounded above, so
  compressing it directly would give a lopsided axis. The log ratio is
  symmetric: doubling (+100%) and halving (-50%) sit at `±ln 2`. With
  `kind='log'`, ratio axes plot `z` itself with no compression.

#### Choosing `kind`

- `'log'` (ratios only): data spans no more than a few orders of magnitude.
- `'asinh'`: the tails run a few orders of magnitude past the interesting range.
- `'asinh2'`: the tails run *many* orders of magnitude past it (e.g. -99.99999%
  to +10¹²%). It gives the region around `±s` a much larger share of the axis.

#### Choosing `scale`

`scale` sets where the axis stops being linear: values well inside `±scale` are
spaced almost evenly, and values beyond it are compressed.

- **Ratios:** `scale` is in log-ratio units. `0.3` is a good default: either
  kind then stays within about 4% of linear across ±10%, and the transition
  happens around +35% / -26% (`e^±0.3`).
- **Amounts:** `scale` is in the data's units. A practical choice is a
  percentile of the magnitudes, e.g.
  `scale = np.percentile(np.abs(data), 97.5)` keeps about 95% of the data in
  the near-linear region.

#### Tick placement

Ticks are drawn from ladders of "nice" values: 1, 2, 5 × 10ⁿ for amounts and
percent increases, and -90%, -99%, -99.9%, … for collapses. For compressed axes
(both kinds for ratios; `asinh2` for amounts) the outermost tick is the first
nice value at or beyond the data, and `padding` adds only a small margin
beyond it. The fractional padding used for linear and log axes would, far out
on a compressed axis, push the outer tick orders of magnitude past the data.

![Amount data on asinh and asinh2 axes](docs/demo_compressed_amount_axes.png)

### For AI coding assistants

This section is for an AI assistant (Claude Code, Codex, Cursor, …) asked to
use these scales in another project. People may find it useful too. A user
might write:

> Read the README at https://github.com/Sustainable-Solutions-Lab/plotting-utilities
> and put the y-axis of the figures in `plot_results.py` on an asinh2 ratio
> scale.

How to integrate:

1. **Prefer installing over copying.** Add
   `plotting-utilities @ git+https://github.com/Sustainable-Solutions-Lab/plotting-utilities.git`
   to the project's dependencies and import from `plotting_utilities.axis_scales`. If the project
   can't take a git dependency, copy the whole `plotting_utilities/axis_scales/` folder into it
   and keep its `LICENSE` notice. Its modules import each other relatively.
2. **Do not reimplement the tick logic.** The transforms are one line each,
   but the tick ladders, the label formatting (e.g. `-99.99999%`,
   `$+10^{12}\%$`) and the padding rules carry subtle decisions. Call
   `get_axis_bounds_and_ticks_ratio_compressed`,
   `get_axis_bounds_and_ticks_ratio_pct` or `get_axis_bounds_and_ticks_arcsinh`.
   Only for a non-matplotlib or non-Python target (plotly, ggplot, JavaScript),
   port the transforms from the table above and port the tick code from
   `plotting_utilities/axis_scales/` rather than inventing a new tick scheme.
3. **Transform the data and plot the transformed values.** Do not use
   `ax.set_yscale(...)` with these functions: the returned ticks and bounds are
   in transformed units. Everything else drawn on the axis must be transformed
   the same way: reference lines, shaded bands, annotations, error bars. For
   ratios, that means `ratio_axis_transform(np.log(r), scale, kind)`. For
   amounts, `amount_to_arcsinh(a, scale, kind)`.
4. **Ratios: compress `ln(ratio)`, never the percent change.** If the data is
   given as percent change `p`, convert it with `ratio = 1 + p/100`.
5. **Set the labels from the returned strings.** Compressed-ratio labels come
   back as strings (some are LaTeX), because ticks such as
   `-(100 − 10⁻²⁰)%` can't be stored as a float. For a `kind='log'` ratio axis,
   format the returned percents with `format_percent`, not `f'{p:g}%'`, which
   keeps only six significant digits and turns -99.99999% into -100%.
6. **Use the same `scale` and `kind`** for the data, the ticks and every other
   element on the axis. When several panels must be compared, give them the
   same `scale`, and pass the combined data range so they share limits.
7. **Diverging colormaps:** for a colorbar on a compressed axis, pass
   `symmetric=True` so the limits are symmetric about 0 and the colormap's
   midpoint sits at 0%.
8. The ready-made `plot_*` functions below are conveniences for quick line and
   band plots. For anything else, use the `get_axis_bounds_and_ticks_*`
   functions with the project's own plotting code.

### Which function for which data

| Data | Ticks and bounds | Transform the data with | Ready-made plots |
|------|------------------|-------------------------|------------------|
| Linear | `get_axis_bounds_and_ticks` | nothing | — |
| Ratios, few orders of magnitude | `get_axis_bounds_and_ticks_ratio_pct` | `np.log(r)` | `plot_ratios`, `plot_ratios_shaded` |
| Ratios, huge range | `get_axis_bounds_and_ticks_ratio_compressed(..., kind='asinh' or 'asinh2')` | `ratio_axis_transform(np.log(r), scale, kind)` | `plot_ratios(..., kind=..., scale=...)`, `plot_ratios_shaded(...)` |
| Amounts (pos/neg/zero) | `get_axis_bounds_and_ticks_arcsinh(..., kind='asinh' or 'asinh2')` | `amount_to_arcsinh(a, scale, kind)` | `plot_amounts_arcsinh`, `plot_amounts_shaded_arcsinh` |
| Ratios shown as colors (maps, heatmaps) | `get_colorbar_ratio(r, kind='log', 'asinh' or 'asinh2')` | its `transform(r)` | — |

The inverses are `ratio_axis_inverse`, `arcsinh_to_amount` and, at the lowest
level, `asinh_transform` / `asinh_inverse`.

### API reference

#### `get_axis_bounds_and_ticks_ratio_compressed(data, scale, kind='asinh', padding=0.03, symmetric=False, n_ticks=9, min_exponent=0)`

For ratio data spanning more range than a plain log axis can show. Takes raw
ratios and returns `(bounds, ticks, labels)`: bounds and ticks in transformed
units, and labels as strings. Very deep collapses and very large increases are
written in powers of ten.

```python
bounds, ticks, labels = get_axis_bounds_and_ticks_ratio_compressed([1e-7, 1e10], scale=0.3, kind='asinh2')
# labels: ['-99.99999%', '-90%', '-50%', '-20%', '0%', '+20%', '+50%', '+200%', '$+10^{4}\\%$', '$+10^{12}\\%$']
```

- `padding` is a margin beyond the outermost ticks, which already sit at or beyond the data.
- `symmetric=True` makes the limits symmetric about 0.
- `n_ticks` is the target number of ticks.
- `min_exponent=-1` (or lower) adds sub-percent ticks (±0.1%, ±0.2%, ±0.5%) for data well inside ±1%.
- The lower-level `choose_compressed_ratio_ticks(zmin, zmax, scale, kind)` takes the data range as log ratios.

#### `get_axis_bounds_and_ticks_ratio_pct(data, padding=0.0, symmetric=False, buffer=0.05)`

For ratio data (1.0 = no change, 2.0 = +100%, 0.5 = -50%) on a plain log axis.
Returns `(bounds, ticks, pct_labels)`: bounds and ticks in `ln(ratio)` units,
and the tick values as float percents.

```python
from plotting_utilities.axis_scales import get_axis_bounds_and_ticks_ratio_pct, format_percent

bounds, ticks, pcts = get_axis_bounds_and_ticks_ratio_pct([0.5, 3.0])
ax.plot(x, np.log(ratios))
ax.set_ylim(bounds)
ax.set_yticks(ticks)
ax.set_yticklabels([format_percent(p) for p in pcts])
```

#### `get_axis_bounds_and_ticks_arcsinh(data, scale, padding=0.0, symmetric=False, buffer=0.05, kind='asinh')`

For amount data (positive, negative or zero). Returns
`(bounds, ticks, amount_labels)`: bounds and ticks in transformed units, and
the tick values as floats.

```python
from plotting_utilities.axis_scales import get_axis_bounds_and_ticks_arcsinh, amount_to_arcsinh

bounds, ticks, amounts = get_axis_bounds_and_ticks_arcsinh([-5, 100], scale=2, kind='asinh2')
ax.plot(x, amount_to_arcsinh(values, 2, 'asinh2'))
ax.set_ylim(bounds)
ax.set_yticks(ticks)
ax.set_yticklabels([f'{a:g}' for a in amounts])
```

#### `get_axis_bounds_and_ticks(data, padding=0.0)`

For linear axes: returns `(bounds, ticks)` with "nice" round tick spacing,
anchored at zero when the range spans zero.

#### `plot_ratios(x_data, ratio_data, x_axis_label, y_axis_label, title, padding=0.05, colors=None, kind='log', scale=None)`

Plots each column of `ratio_data` (ratios, 1.0 = no change) as a line on a
ratio axis labeled in percent change. `kind` is `'log'`, `'asinh'` or
`'asinh2'`; the compressed kinds need `scale` (in log-ratio units). `colors`
is an optional list of matplotlib colors, one per column. Returns `(fig, ax)`.

```python
fig, ax = plot_ratios(x, ratios, x_axis_label='Year', y_axis_label='Change',
                      title='Two series', kind='asinh2', scale=0.3)
```

#### `plot_ratios_shaded(x_data, ratio_data, ..., color=None, kind='log', scale=None)`

Plots ratio data with shaded uncertainty bands, in a single color. The number
of columns sets the style:

| Columns | Rendering |
|---------|-----------|
| 1 | Solid line |
| 3 | Shaded band + median line |
| 5 | Two nested bands (lighter outer, darker inner) + median line |
| 7 | Two nested bands + thin outer lines + median line |

#### `plot_amounts_arcsinh(x_data, amount_data, scale, ..., colors=None, kind='asinh')` and `plot_amounts_shaded_arcsinh(x_data, amount_data, scale, ..., color=None, kind='asinh')`

The amount-data counterparts of `plot_ratios` and `plot_ratios_shaded`, on an
asinh or asinh2 axis.

#### `get_colorbar_ratio(ratio_data, kind='log', scale=None, symmetric=True, padding=0.0)`

The colorbar counterpart of the ratio axes, for maps and heatmaps of ratios
(1.0 = no change). Takes the ratios, or just `[min, max]` of the color range
wanted, and returns `RatioColorbar(transform, norm, ticks, labels)`: color
`transform(r)` with `norm`, and label the colorbar ticks in percent change.
`symmetric=True` (the default) centres the color range on 0%, so a diverging
colormap puts white at no change. `transform` returns NaN for ratios ≤ 0.

```python
from plotting_utilities.axis_scales import get_colorbar_ratio
from plotting_utilities.colormaps import SPECTRAL_WHITE

cb = get_colorbar_ratio(ratios)            # or kind='asinh2', scale=0.3
mesh = ax.pcolormesh(x, y, cb.transform(ratios), cmap=SPECTRAL_WHITE, norm=cb.norm)
cbar = fig.colorbar(mesh, ticks=cb.ticks, extend='both')
cbar.set_ticklabels(cb.labels)             # '-50%', '0%', '+100%', ...
```

## Maps

`plotting_utilities.maps` draws global maps with the conventions first used in
`amoc-analysis` and `extreme-departures`:

- **Equal Earth projection** (`map_axes`).
- **Simplified coastlines**: the Natural Earth 110 m set, simplified to about
  1 degree and without small islands, so vector PDFs stay small
  (`draw_coastlines`).
- **Confidence shown by line weight, never by stippling or hatching.** The
  field is contoured at its colorbar ticks (`colorbar_levels`). Each piece of
  contour is drawn in heavy black where the field is significant (p ≤ 0.05 by
  default) and in thin light grey where it is not (`contour_significant`). A
  contour runs unbroken and changes weight where it leaves the significant
  region. More than one threshold can be given, for example heavier black
  still where p ≤ 0.01.
- **Diverging fields** (trends, differences) use a diverging colormap such as
  `RdBu_r` or `SPECTRAL_WHITE` (see [Colormaps](#colormaps)) with symmetric
  bounds, so white is 0.
- **Ratio fields** (1.0 = no change) are colored by ln(ratio), with a colorbar
  labeled in percent change (`get_colorbar_ratio`). Its ticks also serve as the
  contour levels.

![Two maps of a synthetic trend field with contours whose weight shows confidence](docs/demo_maps.png)

*A synthetic trend field. Left: the default style. Right: three confidence
classes, with the heaviest lines where p ≤ 0.01. Uncertainty in this example
grows toward the poles, so the contours turn light grey as they run poleward.*

### Quick start

```python
import matplotlib.pyplot as plt
from plotting_utilities.maps import (SIGNIFICANCE_CONTOUR_KEY, colorbar_levels,
                                     contour_significant, draw_coastlines,
                                     draw_field, map_axes)

# lat, lon: 1-D cell centres; trend, pvalue: 2-D (lat, lon) arrays
bound = 2.0
levels = colorbar_levels(-bound, bound)

fig = plt.figure()
ax = map_axes(fig, 1, 1, 1)
mesh = draw_field(ax, lat, lon, trend, cmap="RdBu_r", vmin=-bound, vmax=bound)
contour_significant(ax, lat, lon, trend, pvalue, levels)
draw_coastlines(ax)
fig.colorbar(mesh, ax=ax, orientation="horizontal", ticks=levels)
ax.set_title(SIGNIFICANCE_CONTOUR_KEY, fontsize=8)
```

For three confidence classes:

```python
contour_significant(ax, lat, lon, trend, pvalue, levels,
                    thresholds=(0.05, 0.01),
                    colors=("0.75", "black", "black"),
                    linewidths=(0.4, 0.7, 1.4))
key = significance_key((0.05, 0.01), ("light grey", "black", "heavy black"))
```

### Grids

A field is a 2-D `(lat, lon)` array on 1-D `lat` and `lon` cell centres. Pass
numpy arrays; for an xarray DataArray `da`, pass
`da["lat"].values, da["lon"].values, da.values`.

- Spacing need not be even, and latitude may run either way.
- Longitude may run -180 … 180 or 0 … 360. A grid that spans all longitudes is
  treated as global: it is drawn and contoured across the map's edge meridian,
  so there is no gap or stray line at the edge, whatever the projection's
  central longitude.
- A regional grid must not cross the map's edge meridian (180° on a map
  centred on 0°). For a Pacific region, use a map centred on the Pacific:
  `map_axes(fig, 1, 1, 1, projection=ccrs.EqualEarth(central_longitude=180))`.

### Functions

| Function | What it does |
|----------|--------------|
| `map_axes(fig, *args, projection=PROJECTION)` | A global map axes (Equal Earth by default); `args` as in `add_subplot`. |
| `draw_field(ax, lat, lon, field, **kwargs)` | Filled field. Projects the cell corners once and calls `pcolormesh` in map coordinates, much faster than Cartopy's `pcolormesh(transform=...)`. `kwargs` go to `pcolormesh`. |
| `draw_coastlines(ax, color="black", linewidth=0.5)` | Simplified coastlines. |
| `colorbar_levels(vmin, vmax, max_ticks=8)` | Round values within the color range: use them as the colorbar ticks and as the contour levels. |
| `contour_significant(ax, lat, lon, field, pvalue, levels, thresholds=(0.05,), colors=("0.75", "black"), linewidths=(0.4, 0.7))` | Contours whose color and weight show confidence. Each segment takes the p-value of the grid cell nearest its midpoint; a segment midway between cells takes the largest of their p-values, so it is shown as confident only if the cells on both sides are. NaN p-values are ignored. |
| `contour_levels(ax, lat, lon, field, levels, color="0.75", linewidth=0.4)` | Light contours only, for maps with no significance test. |
| `significance_key(thresholds=(0.05,), names=("light grey", "black"))` | Legend text, e.g. "black contours: p ≤ 0.05; light grey contours: not significant". `SIGNIFICANCE_CONTOUR_KEY` holds the default. |

For an AI assistant adding maps to another project: use these functions rather
than stippling, hatching or `pcolormesh(transform=...)`, and give every panel
of a figure the same `bound`, so they share colors and contour levels.

## Colormaps

`plotting_utilities.colormaps` holds `SPECTRAL_WHITE`: matplotlib's Spectral
ramp (red, orange, yellow, green, blue) with pure white at its centre. On a
diverging field it tells intermediate values apart better than a two-hue map
such as `RdBu`, because the hue keeps changing along each half, while values
near the centre still fade to white.

![The same ratio map in RdBu and in SPECTRAL_WHITE](docs/demo_ratio_maps.png)

*The same synthetic ratio field in `RdBu` (left) and `SPECTRAL_WHITE` (right),
colored by ln(ratio) with a percent-change colorbar (`get_colorbar_ratio`).
On the right, -30% and -60% differ in hue as well as in depth of color.*

```python
from plotting_utilities.colormaps import SPECTRAL_WHITE, SPECTRAL_WHITE_R

mesh = ax.pcolormesh(x, y, values, cmap=SPECTRAL_WHITE, vmin=-b, vmax=b)
```

- Low values are red and high values blue. Use `SPECTRAL_WHITE_R` for the
  reverse, e.g. warming in red.
- Give it bounds symmetric about the centre value (0, or a ratio of 1), so
  that white falls there.
- Importing the module also registers both with matplotlib, as
  `"spectral_white"` and `"spectral_white_r"`.
- Spectral is not designed to be colour-blind safe: red-green colour-blind
  readers find its red and green sides hard to tell apart. Don't let a
  figure's message rest on that contrast alone; the percent labels and
  contours help.

## Examples

Run these from the repository root:

- `examples/demo_compressed_axes.py`: log vs asinh vs asinh2 for ratios, and
  asinh vs asinh2 for amounts. Writes the two figures in `docs/`.
- `examples/demo_plot.py`, `examples/demo_plot_shaded.py`: `plot_ratios` and
  `plot_ratios_shaded` with 1, 3, 5 and 7 columns. Write to `plots/`.
- `examples/demo_arcsinh_scatterplot.py`: an asinh scatter plot of amounts.
  Writes to `plots/`.
- `examples/demo_ratio_maps.py`: a ratio map with a percent-change colorbar,
  in `RdBu` and `SPECTRAL_WHITE`. Writes `docs/demo_ratio_maps.png`. Needs
  the `maps` extra.
- `examples/demo_maps.py`: a map with confidence shown by contour weight, in
  the default style and with three confidence classes. Writes
  `docs/demo_maps.png`. Needs the `maps` extra.

## License

MIT. See [LICENSE](LICENSE).
