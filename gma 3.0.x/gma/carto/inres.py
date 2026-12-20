# -*- coding: utf-8 -*-
"""内置制图资源：世界底图、标记路径与地图外观名表。"""

from .._algos.carto import resources as _res
from .._algos.carto import appearance as _ap

WorldLayer = _res.WorldLayer()
WorldDataset = _res.WorldDataset()
MarkerPath = _res.MarkerPath()

Composs = _ap.Composs
ScaleBar = _ap.ScaleBar