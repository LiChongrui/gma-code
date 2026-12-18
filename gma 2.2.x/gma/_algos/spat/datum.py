# -*- coding: utf-8 -*-

from .default import Ellips
from .base import error

class Ellipsoid:
    '''
    Define an ellipsoid.
    
    '''
    
    def __init__(self, Name = 'WGS84', UseDefault = True, SemiMajor = 6378137.0, InvFlattening = 298.2572236):
        '''
        **Optional
        ----------
        Name = str. Default 'WGS84'.
            Name of the new ellipsoid.
            
        UseDefault = bool. Default True.
            Whether to use the built-in ellipsoid. 
            
            True: it will search for the built-in ellipsoid according to 
            the Name parameter and ignore the other parameters.
            
            False: Name serves only as the name of the coordinate system.

        SemiMajor = float. Default 6378137.0.
            The semi-major axis of the ellipsoid.

        InvFlattening = float. Default 298.2572236.
            The inverse flattening of the ellipsoid.
        
        '''
        if UseDefault is True:
            try:
                def_ellipsoids = getattr(Ellips, Name)
                self.EllpsName = Name
                self.SemiMajor = def_ellipsoids['SemiMajor']
                self.InvFlattening = def_ellipsoids['InvFlattening']
            except:
                raise error.SpatRefError(f'"{Name}" is not the default ellipsoid.')  
        else:
            self.EllpsName = str(Name)
            self.SemiMajor = SemiMajor
            self.InvFlattening = InvFlattening
            
    def __str__(self):  
        return f'<Ellipsoid:{self.EllpsName}>'
    
    def __repr__(self):
        return f'<Ellipsoid:{self.EllpsName}>'              
            
        
class Datum(Ellipsoid):
    '''
    Define a datum.

    '''

    def __init__(self, Name = 'WGS_1984', EllipsoidName = 'WGS84', UseDefaultEllips = True, 
                 SemiMajor = 6378137.0, InvFlattening = 298.2572236):
        '''
        **Optional
        ----------
        Name = str. Default 'WGS_1984'.
            Name of the new datum.
            
        EllipsoidName = str. Default 'WGS84'.
            Name of the ellipsoid in datum.
            
        UseDefaultEllips = bool. Default True.
            Whether to use the built-in ellipsoid. 
            
            True: it will search for the built-in ellipsoid according to 
            the Name parameter and ignore the other parameters.
            
            False: EllipsoidName serves only as the name of the coordinate system.

        SemiMajor = float. Default 6378137.0.
            The semi-major axis of the ellipsoid.

        InvFlattening = float. Default 298.2572236.
            The inverse flattening of the ellipsoid.    
        
        '''
        self.DatumName = str(Name)
        
        super().__init__(Name = EllipsoidName, UseDefault = UseDefaultEllips, 
                         SemiMajor = SemiMajor, InvFlattening = InvFlattening)
         
    def __str__(self):  
        return f'<Datum:{self.DatumName}>'
    
    def __repr__(self):
        return f'<Datum:{self.DatumName}>'   