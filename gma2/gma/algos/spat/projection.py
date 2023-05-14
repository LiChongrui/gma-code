# -*- coding: utf-8 -*-

class ProjPARUtils:
    '''All projection parameters.'''
    def __init__(self, **kwargs):
        
        from ..core.check import ValueType
        
        self.ProjPAR = {}
        
        AllProjPARs = self._GetAllProjPARs()
        for k, v in kwargs.items():
            if k in AllProjPARs:
                self.ProjPAR[AllProjPARs[k]] = ValueType(v, 'real')
                
        self._PARInWKT = ','.join([f'PARAMETER["{k}",{v}]' for k,v in self.ProjPAR.items()])
                
    def _GetAllProjPARs(self):
        
        ProjPARs = {'CentralLongitude':'longitude_of_center', 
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
        
        return ProjPARs               

class AlbersConicEqualArea(ProjPARUtils):
    '''Albers Conic Equal Area projection parameters.'''
    
    def __init__(self, CentralLongitude = 112, CentralLatitude = 0, FalseEasting = 0,
                 FalseNorthing = 0, StandardParallels1 = 25, StandardParallels2 = 47):
        ''''''
        self.Name = 'Albers_Conic_Equal_Area'
        
        super().__init__(CentralLongitude = CentralLongitude, 
                         CentralLatitude = CentralLatitude, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing, 
                         StandardParallels1 = StandardParallels1, 
                         StandardParallels2 = StandardParallels2)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT
   
# class TransverseMercator(ProjPARUtils):
#     '''Transverse Mercator projection parameters.'''
    
#     def __init__(self, OriginLatitude = 0, CentralMeridian = 0, FalseEasting = 0,
#                  FalseNorthing = 0, ScaleFactor = 1):
#         ''''''
#         self.Name = 'Transverse_Mercator'
        
#         super().__init__(OriginLatitude = OriginLatitude, 
#                          CentralMeridian = CentralMeridian, 
#                          FalseEasting = FalseEasting,
#                          FalseNorthing = FalseNorthing, 
#                          ScaleFactor = ScaleFactor)
        
#         self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT
        
class Aitoff(ProjPARUtils):
    '''Aitoff projection parameters.'''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Aitoff'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT

class AzimuthalEquidistant(ProjPARUtils):
    '''Azimuthal equidistant projection parameters.'''
    
    def __init__(self, CentralLongitude = 0, CentralLatitude = 0, FalseEasting = 0,
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Azimuthal_Equidistant'
        
        super().__init__(CentralLongitude = CentralLongitude, 
                         CentralLatitude = CentralLatitude,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT
        
class CylindricalEqualArea(ProjPARUtils):
    '''Cylindrical equal area projection parameters.'''
    
    def __init__(self, CentralMeridian = 0, StandardParallels1 = 30, FalseEasting = 0,
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Cylindrical_Equal_Area'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         StandardParallels1 = StandardParallels1,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT
        
class Bonne(ProjPARUtils):
    '''Bonne projection parameters.'''
    
    def __init__(self, CentralMeridian = 0, StandardParallels1 = 60, FalseEasting = 0,
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Bonne'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         StandardParallels1 = StandardParallels1,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT
         
class CassiniSoldner(ProjPARUtils):
    '''Cassini soldner projection parameters.'''
    
    def __init__(self,  OriginLatitude = 0, CentralMeridian = 0, FalseEasting = 0,
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Cassini_Soldner'
        
        super().__init__(OriginLatitude = OriginLatitude,
                         CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT

class CompactMiller(ProjPARUtils):
    '''Compact Miller projection parameters.'''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Compact_Miller'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT


###################### 先放点常用的
class Robinson(ProjPARUtils):
    '''Robinson projection parameters.'''
    
    def __init__(self, CentralLongitude = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Robinson'
        
        super().__init__(CentralLongitude = CentralLongitude, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT

class Mollweide(ProjPARUtils):
    '''Mollweide projection parameters.'''
    
    def __init__(self, CentralLongitude = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Mollweide'
        
        super().__init__(CentralLongitude = CentralLongitude, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT

class NaturalEarth(ProjPARUtils):
    '''Natural earth projection parameters.'''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Natural_Earth'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT

class EckertI(ProjPARUtils):
    '''Eckert I projection parameters.'''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Eckert_I'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT
        
class EckertII(ProjPARUtils):
    '''Eckert II projection parameters.'''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Eckert_II'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT      
        
class EckertIII(ProjPARUtils):
    '''Eckert III projection parameters.'''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Eckert_III'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT    

class EckertIV(ProjPARUtils):
    '''Eckert IV projection parameters.'''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Eckert_IV'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT   

class EckertV(ProjPARUtils):
    '''Eckert V projection parameters.'''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Eckert_V'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT  

class EckertVI(ProjPARUtils):
    '''Eckert VI projection parameters.'''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Eckert_VI'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT          
        
class LambertAzimuthalEqualArea(ProjPARUtils):
    '''Lambert Azimuthal Equal Area projection parameters.'''
    
    def __init__(self, CentralLongitude = 0, CentralLatitude = 0, FalseEasting = 0, 
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Lambert_Azimuthal_Equal_Area'
        
        super().__init__(CentralLongitude = CentralLongitude, 
                         CentralLatitude = CentralLatitude,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT
        

class Mercator2SP(ProjPARUtils):
    '''Mercator 2SP projection parameters.'''
    
    def __init__(self, CentralMeridian = 0, StandardParallels1 = 60, FalseEasting = 0, 
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Mercator_2SP'
        
        super().__init__(CentralMeridian = CentralMeridian,
                         StandardParallels1 = StandardParallels1,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT

class Equirectangular(ProjPARUtils):
    '''Equirectangular projection parameters.'''
    
    def __init__(self, CentralMeridian = 0, StandardParallels1 = 0, FalseEasting = 0, 
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Equirectangular'
        
        super().__init__(CentralMeridian = CentralMeridian,
                         StandardParallels1 = StandardParallels1,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT

class WinkelI(ProjPARUtils):
    '''Winkel I projection parameters.'''
    
    def __init__(self, CentralMeridian = 0, StandardParallels1 = 60, FalseEasting = 0, 
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Winkel_I'
        
        super().__init__(CentralMeridian = CentralMeridian,
                         StandardParallels1 = StandardParallels1,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT       
        
class WinkelII(ProjPARUtils):
    '''Winkel II projection parameters.'''
    
    def __init__(self, CentralMeridian = 0, StandardParallels1 = 60, FalseEasting = 0, 
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Winkel_II'
        
        super().__init__(CentralMeridian = CentralMeridian,
                         StandardParallels1 = StandardParallels1,
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT            
            
class EquidistantConic(ProjPARUtils):
    '''Equidistant Conic projection parameters.'''
    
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
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT          

class Sinusoidal(ProjPARUtils):
    '''Sinusoidal projection parameters.'''
    
    def __init__(self, CentralLongitude = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Sinusoidal'
        
        super().__init__(CentralLongitude = CentralLongitude, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT          

class Stereographic(ProjPARUtils):
    '''Stereographic projection parameters.'''
    
    def __init__(self, OriginLatitude = 0, CentralMeridian = 0, FalseEasting = 0,
                 FalseNorthing = 0, ScaleFactor = 1):
        ''''''
        self.Name = 'Stereographic'
        
        super().__init__(OriginLatitude = OriginLatitude, 
                         CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing, 
                         ScaleFactor = ScaleFactor)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT

class Polyconic(ProjPARUtils):
    '''Polyconic projection parameters.'''
    
    def __init__(self, OriginLatitude = 0, CentralMeridian = 0, FalseEasting = 0,
                 FalseNorthing = 0):
        ''''''
        self.Name = 'Polyconic'
        
        super().__init__(OriginLatitude = OriginLatitude, 
                         CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT

class Times(ProjPARUtils):
    '''Times projection parameters.'''
    
    def __init__(self, CentralMeridian = 0, FalseEasting = 0, FalseNorthing = 0):
        ''''''
        self.Name = 'Times'
        
        super().__init__(CentralMeridian = CentralMeridian, 
                         FalseEasting = FalseEasting,
                         FalseNorthing = FalseNorthing)
        
        self.ProjPARInWKT =  f'PROJECTION["{self.Name}"],' + self._PARInWKT