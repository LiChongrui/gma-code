# -*- coding: utf-8 -*-

from .spatref import SpatialReference
from . import datum
from . import projection
from ..core.check import ValueType, INITBoundary
from .default import AngularUnits, PRIMEMs, LinearUnits

def GeogCS(Name = 'GMA GCS', AngularUnit = 'Degree', PRIMEM = 'Greenwich', Ellipsoid = 'WGS84', Datum = None, AreaOfUse = None):
    '''Geographic Coordinate System!'''
    
    Name = str(Name)
    
    ## 1. 角度单位
    if isinstance(AngularUnit, str):
        try:
            AngularUnitName = AngularUnit
            AngularUnit = getattr(AngularUnits, AngularUnit)
        except:
            raise ValueError(f'"{AngularUnit}" is not the default angular unit.')  
    else:
        AngularUnitName = 'GMA AngularUnit'
        AngularUnit = ValueType(AngularUnit, 'preal')
        
    ## 1. 子午线
    if isinstance(PRIMEM, str):
        try:
            PRIMEMName = PRIMEM
            PRIMEM = getattr(PRIMEMs, PRIMEM)
        except:
            raise ValueError(f'"{PRIMEM}" is not the default prime meridian.')  
    else:
        PRIMEMName = 'GMA PRIMEM'
        PRIMEM = ValueType(PRIMEM, 'real') 
        
    ## 3. 椭球体&基准面/若配置了基准面则自动忽略椭球体参数
    if Datum is None:
        if isinstance(Ellipsoid, datum.Ellipsoid):
            pass
        else:
            Ellipsoid = datum.Ellipsoid(Ellipsoid)
        EllpsName = Ellipsoid.EllpsName
        SemiMajor = Ellipsoid.SemiMajor
        InvFlattening = Ellipsoid.InvFlattening   
        DatumName = EllpsName
    elif isinstance(Datum, datum.Datum):
        EllpsName = Datum.EllpsName
        SemiMajor = Datum.SemiMajor
        InvFlattening = Datum.InvFlattening   
        DatumName = Datum.Name
    else:
        raise ValueError(f'"{Datum}" is not a GMA Datum.')      
        
    if AreaOfUse is None:
        AreaOfUse = ''
    else:
        UseBOU = INITBoundary(AreaOfUse)
        AreaOfUse = f',USAGE[BBOX[{UseBOU[1]},{UseBOU[0]},{UseBOU[3]},{UseBOU[2]}]]'

    WKT = ' GEOGCS["%s",DATUM["%s",SPHEROID["%s",%s,%s]],PRIMEM["%s",%s],UNIT["%s",%s]%s]'
    WKT = WKT % (Name, DatumName, EllpsName, SemiMajor, InvFlattening, 
                 PRIMEMName, PRIMEM, AngularUnitName, AngularUnit, AreaOfUse)

    return SpatialReference(WKT)

def ProjCS(Name = 'GMA PCS', LinearUnit = 'Meter', ProjMethod = 'AlbersConicEqualArea', GCS = 'WGS84'):
    '''Projected Coordinate System!'''

    Name = str(Name)
    
    ## 1. 投影方法
    if isinstance(ProjMethod, str):
        try:
            ProjM = getattr(projection, ProjMethod)()
            ProjPAR = ProjM.ProjPARInWKT
        except:
            raise ValueError(f'"{ProjMethod}" is not the default prime projection.')
    else:
        try:
            ProjPAR = ProjMethod.ProjPARInWKT
        except:
            raise ValueError(f'"{ProjMethod}" is not a GMA projection method.')
            
    ## 2. 线性单位        
    if isinstance(LinearUnit, str):
        try:
            LinearUnitName = LinearUnit
            LinearUnit = getattr(LinearUnits, LinearUnit)
        except:
            raise ValueError(f'"{LinearUnit}" is not the default prime meridian.')  
    else:
        LinearUnitName = 'GMA PRIMEM'
        LinearUnit = ValueType(LinearUnit, 'real') 
        
    ## 3. 地理坐标系    
    if isinstance(GCS, SpatialReference):
        Sapt = GCS
    else:
        Sapt = SpatialReference(GCS)
        if Sapt.Type != 'Geographic':
            raise ValueError(f'"{GCS}" cannot be resolved to a geographic coordinate system.')  

    GCSWKT = Sapt.Export()            
    
    WKT = 'PROJCS["%s",%s,%s,UNIT["%s",%s],AXIS["Easting",EAST],AXIS["Northing",NORTH]]'
    
    WKT = WKT % (Name, GCSWKT, ProjPAR, LinearUnitName, LinearUnit)
    
    return SpatialReference(WKT)
    