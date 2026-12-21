# -*- coding: utf-8 -*-
'''
Built-in cartographic resources: world base layer, marker paths and the table of map
appearance names.

Examples
--------
>>> from gma.carto import inres
>>> print(inres.Composs.Normal1.__name__)
CompassNormal1
>>> print(inres.ScaleBar.Alternating.__name__)
ScaleBarAlternating
>>> ly = inres.WorldLayer.Country
>>> print(ly.name, len(ly), ly.gtype)
GMA_World_Country_50m 239 MultiPolygon
>>> print(inres.WorldDataset.DEM.shape)
(1, 900, 1800)
>>> print(inres.MarkerPath.Heart(size = 2).vertices.shape)
(100, 2)
'''

from .._algos.carto import resources as _res
from .._algos.carto import appearance as _ap

WorldLayer = _res.WorldLayer()
WorldDataset = _res.WorldDataset()
MarkerPath = _res.MarkerPath()

Composs = _ap.Composs
ScaleBar = _ap.ScaleBar