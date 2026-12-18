# -*- coding: utf-8 -*-

from . import resources as _res
from . import appearance as _app
from . import const as _const

WorldLayer = _res.WorldLayer()
WorldDataset = _res.WorldDataset()
MarkerPath = _res.MarkerPath()

@_const
class Composs:  
    Normal1 = _app.CompassNormal1
    Normal2 = _app.CompassNormal2
    Normal3 = _app.CompassNormal3

@_const
class ScaleBar:
    Normal1 = _app.ScaleBarNormal1



