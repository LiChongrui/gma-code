# -*- coding: utf-8 -*-

from .map.exspat import (SpatRef,
                         AlbersEqualArea,
                         CustomGCS,
                         Mollweide,
                         Robinson)

from .algos.spat.geocrs import GeogCS, ProjCS

from .algos.spat import projection as ProjMethod

from .algos.spat.datum import Ellipsoid, Datum

from .algos.spat.default import AngularUnits, LinearUnits, PRIMEMs, Ellips


