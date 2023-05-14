# -*- coding: utf-8 -*-

from .default import Ellips
from ..core.check import ValueType

class Ellipsoid:
    '''Define an ellipsoid.'''
    
    def __init__(self, Name = 'WGS84', UseDefault = True, SemiMajor = 6378137.0, InvFlattening = 298.2572236):
        ''''''
        
        if UseDefault is True:
            try:
                DefEllipsoids = getattr(Ellips, Name)
                self.EllpsName = Name
                self.SemiMajor = DefEllipsoids['SemiMajor']
                self.InvFlattening = DefEllipsoids['InvFlattening']
            except:
                raise ValueError(f'"{Name}" is not the default ellipsoid.')  
        else:
            self.EllpsName = str(Name)
            self.SemiMajor = ValueType(SemiMajor, 'preal')
            self.InvFlattening = ValueType(InvFlattening, 'preal')
        
class Datum(Ellipsoid):
    '''Define a datum.'''

    def __init__(self, Name = 'WGS_1984', EllipsoidName = 'WGS84', UseDefaultEllips = True, 
                 SemiMajor = 6378137.0, InvFlattening = 298.2572236):
        ''''''
        self.DatumName = str(Name)
        
        super().__init__(Name = EllipsoidName, UseDefault = UseDefaultEllips, 
                                 SemiMajor = SemiMajor, InvFlattening = InvFlattening)
         
