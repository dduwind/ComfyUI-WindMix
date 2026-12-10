# ComfyUI-WindMix — `nodes` package.
#
# Holds the efficiency-derived nodes (wind_efficiency_nodes.py), shared helpers
# (wind_utils.py, windmix_adv_encode.py), and the XY Plot engine
# (windmix_xy_plot_nodes.py). Modules inside use relative imports
# (e.g. `from .wind_utils import *`), so `nodes` must be a proper package —
# hence this __init__.py.
