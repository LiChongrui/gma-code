# -*- coding: utf-8 -*-

class ProjPARUtils:
    '''All projection method.'''
    def __init__(self, **kwargs):
        
        wkt_pars = []
        for n, v in kwargs.items():
            wkt_pars.append(self._get_proj_par_(n, v))
      
        self._par_in_wkt = ','.join(wkt_pars)
        
        if 'CentralLongitude' in kwargs:
            CL = kwargs['CentralLongitude']
        elif 'CentralMeridian'in kwargs:
            CL = kwargs['CentralMeridian']
        else:
            CL = 0
            
        self.AeraOfUse = [-180 + CL, -90, 180 + CL, 90]
             
    _all_proj_pars = {'CentralLongitude':'longitude_of_center', 
                    'CentralLatitude':'latitude_of_center', 
                    'FalseEasting': 'false_easting', 
                    'FalseNorthing': 'false_northing',
                    'StandardParallels1': 'standard_parallel_1',
                    'StandardParallels2': 'standard_parallel_2',
                    'ScaleFactor': 'scale_factor',
                    'OriginLatitude': "latitude_of_origin",
                    'CentralMeridian': "central_meridian",
                    'ScaleFactor':"scale_factor"
                     } 
    
    def _get_proj_par_(self, n, v):
        
        k = self._all_proj_pars[n]
 
        if 'latitude' in k or 'parallel' in k: # ±90
            if v < -90 or v > 90:  
                raise ValueError('Latitude value must be between -90° and 90°.')
        elif 'longitude' in k or 'meridian' in k: # ±180
            if v < -180 or v > 180:
                raise ValueError('Longitude value must be between -180° and 180°.')
        else: # >0
            pass

        return f'PARAMETER["{k}",{v}]'

    
    def __str__(self):  
        return f'<ProjMethod:{self.__class__.__name__}>'
    
    def __repr__(self):
        return f'<ProjMethod:{self.__class__.__name__}>'      
    
class AlbersConicEqualArea(ProjPARUtils):
    '''
    Albers Conic Equal Area projection method.

    **Optional
    ----------
    CentralLongitude = float. Default 0.
        The central longitude.
        
    CentralLatitude = float. Default 0.
        The central latitude.

    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.

    CentralLongitude = float. Default 0.
        The central longitude.

    StandardParallels1 = float. Default 25.
        The first standard parallels latitude of correct scale.  
        
    StandardParallels2 = float. Default 47.
        The second standard parallels latitude of correct scale.  
    
    '''
    
    def __init__(self, CentralLongitude = 0, CentralLatitude = 0, FalseEasting = 0,
                 FalseNorthing = 0, StandardParallels1 = 25, StandardParallels2 = 47):
        ''''''
        self.Name = 'Albers_Conic_Equal_Area'
        
        super().__init__(CentralLongitude = CentralLongitude, 
                         CentralLatitude = CentralLatitude, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing, 
                         StandardParallels1 = StandardParallels1, 
                         StandardParallels2 = StandardParallels2)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt


class TransverseMercator(ProjPARUtils):
    '''
    Transverse Mercator projection method.
    
    **Optional
    ----------
    CentralMeridian = float. Default 0.
        The central meridian.
        
    OriginLatitude = float. Default 0.
        The origin latitude.

    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.

    ScaleFactor = float. Default 1.
        The scale factor

    '''
    
    def __init__(self, CentralMeridian = 0, OriginLatitude = 0, FalseEasting = 0,
                  FalseNorthing = 0, ScaleFactor = 1):
        ''''''
        self.Name = 'Transverse_Mercator'
        
        super().__init__(OriginLatitude = OriginLatitude, 
                          CentralMeridian = CentralMeridian, 
                          FalseEasting = FalseEasting,
                          FalseNorthing = FalseNorthing, 
                          ScaleFactor = ScaleFactor)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt
        
        self.AeraOfUse = [-15 + CentralMeridian, -90, 15 + CentralMeridian, 90]

        
class Aitoff(ProjPARUtils):
    '''
    Aitoff projection method.
    
    **Optional
    ----------
    CentralMeridian = float. Default 0.
        The central meridian.

    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.    
    
    '''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Aitoff'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt

class AzimuthalEquidistant(ProjPARUtils):
    '''
    Azimuthal equidistant projection method.
    
    **Optional
    ----------
    CentralLongitude = float. Default 0.
        The central longitude.
        
    CentralLatitude = float. Default 0.
        The central latitude.    
    
    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.    
    
    '''
    
    def __init__(self, CentralLongitude = 0, CentralLatitude = 90, FalseEasting = 0,
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Azimuthal_Equidistant'
        
        super().__init__(CentralLongitude = CentralLongitude, 
                         CentralLatitude = CentralLatitude,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt
        
class CylindricalEqualArea(ProjPARUtils):
    '''
    Cylindrical equal area projection method.
    
    **Optional
    ----------
    CentralMeridian = float. Default 0.
        The central meridian.
        
    StandardParallels1 = float. Default 60.
        The first standard parallels latitude of correct scale.       
        
    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.
        
    '''
    
    def __init__(self, CentralMeridian = 0, StandardParallels1 = 30, FalseEasting = 0,
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Cylindrical_Equal_Area'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         StandardParallels1 = StandardParallels1,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt
        
class Bonne(ProjPARUtils):
    '''
    Bonne projection method.
    
    **Optional
    ----------
    CentralMeridian = float. Default 0.
        The central meridian.
        
    StandardParallels1 = float. Default 60.
        The first standard parallels latitude of correct scale.       
        
    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.
        
    '''
    
    def __init__(self, CentralMeridian = 0, StandardParallels1 = 60, FalseEasting = 0,
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Bonne'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         StandardParallels1 = StandardParallels1,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt
         
class CassiniSoldner(ProjPARUtils):
    '''
    Cassini soldner projection method.
    
    **Optional
    ----------
    CentralMeridian = float. Default 0.
        The central meridian.
        
    OriginLatitude = float. Default 0.
        The origin latitude.     
        
    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.    
    
    '''
    
    def __init__(self, CentralMeridian = 0, OriginLatitude = 0, FalseEasting = 0,
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Cassini_Soldner'
        
        super().__init__(OriginLatitude = OriginLatitude,
                         CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt
        
        self.AeraOfUse = [-30 + CentralMeridian, -90, 30 + CentralMeridian, 90]
        

class CompactMiller(ProjPARUtils):
    '''
    Compact Miller projection method.
    
    **Optional
    ----------
    CentralMeridian = float. Default 0.
        The central meridian.   
        
    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.        
    
    '''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Compact_Miller'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt

######################
class Robinson(ProjPARUtils):
    '''
    Robinson projection method.
    
    **Optional
    ----------
    CentralLongitude = float. Default 0.
        The central longitude.
        
    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.        
    
    '''
    
    def __init__(self, CentralLongitude = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Robinson'
        
        super().__init__(CentralLongitude = CentralLongitude, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt

class Mollweide(ProjPARUtils):
    '''
    Mollweide projection method.
    
    **Optional
    ----------
    CentralLongitude = float. Default 0.
        The central longitude.
        
    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.     
    
    '''
    
    def __init__(self, CentralLongitude = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Mollweide'
        
        super().__init__(CentralLongitude = CentralLongitude, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt

class EckertI(ProjPARUtils):
    '''
    Eckert I projection method.

    **Optional
    ----------    
    CentralMeridian = float. Default 0.
        The central meridian.
    
    FalseEasting = float. Default 0.
        X offset from planar origin.
    
    FalseNorthing = float. Default 0.
        Y offset from planar origin.
    
    '''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Eckert_I'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt
        
class EckertII(ProjPARUtils):
    '''
    Eckert II projection method.
    
    **Optional
    ----------    
    CentralMeridian = float. Default 0.
        The central meridian.
    
    FalseEasting = float. Default 0.
        X offset from planar origin.
    
    FalseNorthing = float. Default 0.
        Y offset from planar origin.
        
    '''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Eckert_II'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt  
        
class EckertIII(ProjPARUtils):
    '''
    Eckert III projection method.
    
    **Optional
    ----------    
    CentralMeridian = float. Default 0.
        The central meridian.
    
    FalseEasting = float. Default 0.
        X offset from planar origin.
    
    FalseNorthing = float. Default 0.
        Y offset from planar origin.    
    
    '''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Eckert_III'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt   

class EckertIV(ProjPARUtils):
    '''
    Eckert IV projection method.
    
    **Optional
    ----------    
    CentralMeridian = float. Default 0.
        The central meridian.
    
    FalseEasting = float. Default 0.
        X offset from planar origin.
    
    FalseNorthing = float. Default 0.
        Y offset from planar origin.    
    
    '''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Eckert_IV'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt 

class EckertV(ProjPARUtils):
    '''
    Eckert V projection method.
    
    **Optional
    ----------    
    CentralMeridian = float. Default 0.
        The central meridian.
    
    FalseEasting = float. Default 0.
        X offset from planar origin.
    
    FalseNorthing = float. Default 0.
        Y offset from planar origin.
        
    '''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Eckert_V'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt  

class EckertVI(ProjPARUtils):
    '''
    Eckert VI projection method.
    
    **Optional
    ----------    
    CentralMeridian = float. Default 0.
        The central meridian.
    
    FalseEasting = float. Default 0.
        X offset from planar origin.
    
    FalseNorthing = float. Default 0.
        Y offset from planar origin.    
    
    '''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Eckert_VI'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt   

class Equirectangular(ProjPARUtils):
    '''
    Equirectangular projection method.
    
    **Optional
    ----------    
    CentralMeridian = float. Default 0.
        The central meridian.
    
    StandardParallels1 = float. Default 0.
        The first standard parallels latitude of correct scale.  
    
    FalseEasting = float. Default 0.
        X offset from planar origin.
    
    FalseNorthing = float. Default 0.
        Y offset from planar origin.
        
    '''
    
    def __init__(self, CentralMeridian = 0, StandardParallels1 = 0, FalseEasting = 0, 
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Equirectangular'
        
        super().__init__(CentralMeridian = CentralMeridian,
                         StandardParallels1 = StandardParallels1,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt

class WinkelI(ProjPARUtils):
    '''
    Winkel I projection method.
    
    **Optional
    ----------    
    CentralMeridian = float. Default 0.
        The central meridian.
    
    StandardParallels1 = float. Default 60.
        The first standard parallels latitude of correct scale.  
    
    FalseEasting = float. Default 0.
        X offset from planar origin.
    
    FalseNorthing = float. Default 0.
        Y offset from planar origin.
    
    '''
    
    def __init__(self, CentralMeridian = 0, StandardParallels1 = 60, FalseEasting = 0, 
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Winkel_I'
        
        super().__init__(CentralMeridian = CentralMeridian,
                         StandardParallels1 = StandardParallels1,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt     
        
class WinkelII(ProjPARUtils):
    '''
    Winkel II projection method.
    
    **Optional
    ----------    
    CentralMeridian = float. Default 0.
        The central meridian.
    
    StandardParallels1 = float. Default 60.
        The first standard parallels latitude of correct scale.  
    
    FalseEasting = float. Default 0.
        X offset from planar origin.
    
    FalseNorthing = float. Default 0.
        Y offset from planar origin.
    
    '''
    
    def __init__(self, CentralMeridian = 0, StandardParallels1 = 60, FalseEasting = 0, 
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Winkel_II'
        
        super().__init__(CentralMeridian = CentralMeridian,
                         StandardParallels1 = StandardParallels1,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt         
        
class WinkelTripel(ProjPARUtils):
    '''
    Winkel Tripel projection method.
    
    **Optional
    ----------    
    CentralMeridian = float. Default 0.
        The central meridian.
    
    StandardParallels1 = float. Default 60.
        The first standard parallels latitude of correct scale.  
    
    FalseEasting = float. Default 0.
        X offset from planar origin.
    
    FalseNorthing = float. Default 0.
        Y offset from planar origin.
    
    '''
    
    def __init__(self, CentralMeridian = 0, StandardParallels1 = 60, FalseEasting = 0, 
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Winkel_Tripel'
        
        super().__init__(CentralMeridian = CentralMeridian,
                         StandardParallels1 = StandardParallels1,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt      
            
class EquidistantConic(ProjPARUtils):
    '''
    Equidistant Conic projection method.
    
    **Optional
    ----------    
    CentralLongitude = float. Default 0.
        The central longitude.
        
    CentralLatitude = float. Default 0.
        The central latitude. 
    
    FalseEasting = float. Default 0.
        X offset from planar origin.
    
    FalseNorthing = float. Default 0.
        Y offset from planar origin.    
        
    StandardParallels1 = float. Default 60.
        The first standard parallels latitude of correct scale.  
        
    StandardParallels2 = float. Default 60.
        The second standard parallels latitude of correct scale.          

    '''
    
    def __init__(self, CentralLongitude = 0, CentralLatitude = 0, FalseEasting = 0,
                 FalseNorthing = 0, StandardParallels1 = 60, StandardParallels2 = 60):
        ''''''
        self.Name = 'Equidistant_Conic'
        
        super().__init__(CentralLongitude = CentralLongitude, 
                         CentralLatitude = CentralLatitude, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing, 
                         StandardParallels1 = StandardParallels1, 
                         StandardParallels2 = StandardParallels2)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt     

class Sinusoidal(ProjPARUtils):
    '''
    Sinusoidal projection method.
    
    **Optional
    ----------    
    CentralLongitude = float. Default 0.
        The central longitude.
    
    FalseEasting = float. Default 0.
        X offset from planar origin.
    
    FalseNorthing = float. Default 0.
        Y offset from planar origin.        
    
    '''
    
    def __init__(self, CentralLongitude = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Sinusoidal'
        
        super().__init__(CentralLongitude = CentralLongitude, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt    
        
class VanDerGrinten(ProjPARUtils):
    '''
    Van der Grinten projection method.
    
    **Optional
    ----------    
    CentralMeridian = float. Default 0.
        The central meridian.
    
    FalseEasting = float. Default 0.
        X offset from planar origin.
    
    FalseNorthing = float. Default 0.
        Y offset from planar origin.        
    
    '''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'VanDerGrinten'
        
        super().__init__(CentralMeridian = CentralMeridian,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt 


# class Stereographic(ProjPARUtils):
#     '''Stereographic projection method.'''
    
#     def __init__(self, OriginLatitude = 0, CentralMeridian = 0, FalseEasting = 0,
#                   FalseNorthing = 0, ScaleFactor = 1):
#         ''''''
#         self.Name = 'Stereographic'
        
#         super().__init__(OriginLatitude = OriginLatitude, 
#                           CentralMeridian = CentralMeridian, 
#                           FalseEasting = FalseEasting,
#                           FalseNorthing = FalseNorthing, 
#                           ScaleFactor = ScaleFactor)
        
#         self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt
        
#         self.AeraOfUse = [-60 + CentralMeridian, -90, 60 + CentralMeridian, 90]

class Polyconic(ProjPARUtils):
    '''
    Polyconic projection method.
    
    **Optional
    ----------
    CentralMeridian = float. Default 0.
        The central meridian.
        
    OriginLatitude = float. Default 0.
        The origin latitude.

    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.    
    
    '''
    
    def __init__(self, CentralMeridian = 0, OriginLatitude = 0, FalseEasting = 0,
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Polyconic'
        
        super().__init__(OriginLatitude = OriginLatitude, 
                         CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.AeraOfUse = [-80 + CentralMeridian, -90, 80 + CentralMeridian, 90]
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt

class Times(ProjPARUtils):
    '''
    Times projection method.
    
    **Optional
    ----------
    CentralMeridian = float. Default 0.
        The central meridian.

    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.    
        
    '''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Times'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt
        
class GallStereographic(ProjPARUtils):
    '''
    Gall Stereographic projection method.
    
    **Optional
    ----------
    CentralMeridian = float. Default 0.
        The central meridian.

    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.        
    
    '''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Gall_Stereographic'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt
        
class GoodeHomolosine(ProjPARUtils):
    '''
    Goode Homolosine projection method.
    
    **Optional
    ----------
    CentralMeridian = float. Default 0.
        The central meridian.

    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.    
    
    '''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Goode_Homolosine'

        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt
        
class LambertAzimuthalEqualArea(ProjPARUtils):
    '''
    Lambert Azimuthal Equal Area projection method.
    
    **Optional
    ----------
    CentralMeridian = float. Default 0.
        The central meridian.
        
    CentralLatitude = float. Default 90.
        The central latitude.

    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.   
        
    '''
    
    def __init__(self, CentralLongitude = 0, CentralLatitude = 90, FalseEasting = 0, 
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Lambert_Azimuthal_Equal_Area'
        
        super().__init__(CentralLongitude = CentralLongitude, 
                         CentralLatitude = CentralLatitude,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt
        
class LambertConformalConic2SP(ProjPARUtils):
    '''
    Lambert Conformal Conic 2SP projection method.
    
    **Optional
    ----------
    CentralMeridian = float. Default 0.
        The central meridian.
        
    OriginLatitude = float. Default 0.
        The origin latitude.

    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.  

    StandardParallels1 = float. Default 60.
        The first standard parallels latitude of correct scale.  
        
    StandardParallels2 = float. Default 60.
        The second standard parallels latitude of correct scale.  

    '''
    
    def __init__(self, CentralMeridian = 0, OriginLatitude = 0, FalseEasting = 0, 
                 FalseNorthing = 0, StandardParallels1 = 60, StandardParallels2 = 60):
        ''''''
        self.Name = 'Lambert_Conformal_Conic_2SP'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         OriginLatitude = OriginLatitude,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing,
                         StandardParallels1 = StandardParallels1,
                         StandardParallels2 = StandardParallels2
                         )
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt
        
        if StandardParallels1 >= 0:
            self.AeraOfUse = [-180 + CentralMeridian, -75, 180 + CentralMeridian, 90]  
        else:
            self.AeraOfUse = [-180 + CentralMeridian, -90, 180 + CentralMeridian, 85]   
            
class Loximuthal(ProjPARUtils):
    '''
    Loximuthal projection method.
    
    **Optional
    ----------
    CentralMeridian = float. Default 0.
        The central meridian.
        
    OriginLatitude = float. Default 0.
        The origin latitude.

    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.      
    
    '''
    
    def __init__(self, CentralMeridian = 0, OriginLatitude = 0, FalseEasting = 0, 
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Loximuthal'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         OriginLatitude = OriginLatitude,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt
        
class Mercator(ProjPARUtils):
    '''
    Mercator 1sp projection method.
    
    **Optional
    ----------
    CentralMeridian = float. Default 0.
        The central meridian.

    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.   

    ScaleFactor = float. Default 1.
        The scale factor.
    
    '''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0,
                  FalseNorthing = 0, ScaleFactor = 1):
        ''''''
        self.Name = 'Mercator_1SP'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing,
                         ScaleFactor = ScaleFactor)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt
        
        self.AeraOfUse = [-180 + CentralMeridian, -85.06, 180 + CentralMeridian, 85.06]        
        
class Mercator2SP(ProjPARUtils):
    '''
    Mercator 2SP projection method.
    
    **Optional
    ----------
    CentralMeridian = float. Default 0.
        The central meridian.
        
    StandardParallels1 = float. Default 60.
        The first standard parallels latitude of correct scale.  

    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.   
         
    '''
    
    def __init__(self, CentralMeridian = 0, StandardParallels1 = 60, FalseEasting = 0, 
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Mercator_2SP'
        
        super().__init__(CentralMeridian = CentralMeridian,
                         StandardParallels1 = StandardParallels1,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt
        
        self.AeraOfUse = [-180 + CentralMeridian, -85.06, 180 + CentralMeridian, 85.06]        
        
class NaturalEarth(ProjPARUtils):
    '''
    Natural earth projection method.
    
    **Optional
    ----------
    CentralMeridian = float. Default 0.
        The central meridian.

    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.  
        
    '''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Natural_Earth'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt

class NaturalEarthII(ProjPARUtils):
    '''
    Natural earth II projection method.
    
    **Optional
    ----------
    CentralMeridian = float. Default 0.
        The central meridian.

    FalseEasting = float. Default 0.
        X offset from planar origin.

    FalseNorthing = float. Default 0.
        Y offset from planar origin.      

    '''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Natural_Earth_II'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._par_in_wkt
        