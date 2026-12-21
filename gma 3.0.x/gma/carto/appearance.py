# -*- coding: utf-8 -*-
'''
Cartography: build and register map appearances such as compasses and scale bars.

Subclass MapAppearanceBase, return the artists from build(), then register the class so
MapFrame.add_appearance finds it by name.

Examples
--------
>>> from gma.carto import appearance
>>> print(sorted(name for name in appearance.MAP_APPS if name.startswith('Compass')))
['CompassArrow', 'CompassRose', 'CompassStar']
'''

from .._algos.carto import appearance as _ap
from .._algos.carto.utils import LineCollection as _LineCollection
from .._algos.carto.utils import PlotText as _PlotText
from .._algos.carto.utils import PolyCollection as _PolyCollection

MapAppearance = _ap.MapAppearance
MapAppearanceBase = _ap.MapAppearanceBase
MAP_APPS = _ap.MAP_APPS
register_appearance = _ap.register_appearance

CompassBase = _ap.CompassBase
ScaleBarBase = _ap.ScaleBarBase

LineCollection = _LineCollection
PolyCollection = _PolyCollection
PlotText = _PlotText
