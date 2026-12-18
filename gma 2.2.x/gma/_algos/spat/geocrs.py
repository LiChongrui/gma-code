# -*- coding: utf-8 -*-

from . import datum
from . import projm
from .exspat import SpatRef
from .base import error
from .default import AngularUnits, Primems, LinearUnits

def GeogCS(Name = 'GMA GCS', AngularUnit = 'Degree', Primem = 'Greenwich', Ellipsoid = 'WGS84', 
           Datum = None, AeraOfUse = None):
    '''
    Create a geographic coordinate system!
    
    **Optional
    ----------
    Name = str. Default 'GMA GCS'.
        Name of the new geographical coordinate system.
        
    AngularUnit = float or str. Default 'Degree'.
        Angular unit value. See more default angular units: AngularUnits class!
        If you need to customize the angle unit, you can enter a real number.

    Primem = float or str. Default 'Greenwich'.
        Prime meridian. See more default prime meridians: PRIMEMs class! 
        If you need to customize the prime meridian, you can enter a real number.

    Ellipsoid = str or a class of Ellipsoid. Default 'WGS84'.
        Ellipsoid. See more default prime ellipsoids: Ellips class! 
        If you need to customize the ellipsoid, please use the Ellipsoid class to initialize.

    Datum = None or a class of Datum. Default None.
        Datum. If None, the ellipsoid is automatically configured based on the datum. 
        If it is a class of Datum, the parameter of Ellipsoid will be ignored.
        
    AeraOfUse = list or None. Default None.
        Geographic areas of [West, South, East, North]. Default(None) is the world extent.
        
    Returns
    ----------
    SpatialReference.       
    
    '''
    
    name = str(Name)
    
    ## 1. 角度单位
    if isinstance(AngularUnit, str):
        angular_unit_name = AngularUnit
        angular_unit = getattr(AngularUnits, AngularUnit, None)
        if angular_unit is None:
            raise error.SpatRefError(f'"{AngularUnit}" is not the default angular unit.')  
    else:
        angular_unit_name = 'GMA AngularUnit'
        angular_unit = AngularUnit
        
    ## 1. 子午线
    if isinstance(Primem, str):
        primem_name = Primem
        primem = getattr(Primems, Primem, None)
        if angular_unit is None:
            raise error.SpatRefError(f'"{Primem}" is not the default primem meridian.')   
    else:
        primem_name = 'GMA PRIMEM'
        primem = Primem
        
    ## 3. 椭球体&基准面/若配置了基准面则自动忽略椭球体参数
    if Datum is None:
        if isinstance(Ellipsoid, datum.Ellipsoid):
            ellipsoid = Ellipsoid
        else:
            ellipsoid = datum.Ellipsoid(Ellipsoid)
        ellps_name = ellipsoid.EllpsName
        semi_major = ellipsoid.SemiMajor
        inv_flattening = ellipsoid.InvFlattening   
        datum_name = ellps_name
    elif isinstance(Datum, datum.Datum):
        ellps_name = Datum.EllpsName
        semi_major = Datum.SemiMajor
        inv_flattening = Datum.InvFlattening   
        datum_name = Datum.DatumName
    else:
        raise error.SpatRefError(f'"{Datum}" is not a GMA Datum.')      
        
    if AeraOfUse is None:
        aera_of_use = ''
    else:
        use_bou = AeraOfUse
        aera_of_use = f',USAGE[BBOX[{use_bou[1]},{use_bou[0]},{use_bou[3]},{use_bou[2]}]]'

    wkt = ' GEOGCS["%s",DATUM["%s",SPHEROID["%s",%s,%s]],PRIMEM["%s",%s],UNIT["%s",%s]%s]'
    wkt = wkt % (name, datum_name, ellps_name, semi_major, inv_flattening, 
                 primem_name, primem, angular_unit_name, angular_unit, aera_of_use)

    return SpatRef(wkt)

def ProjCS(Name = 'GMA PCS', LinearUnit = 'Meter', ProjMethod = 'AlbersConicEqualArea', GCS = 'WGS84',
           AeraOfUse = None):
    '''
    Create a projected coordinate system!
    
    **Optional
    ----------
    Name = str. Default 'GMA PCS'.
        Name of the new projected coordinate system.
        
    LinearUnit = float or str. Default 'Meter'.
        Linear unit value. See more default linear units: LinearUnits class!
        If you need to customize the linear unit, you can enter a real number.

    ProjMethod = a class of a default projection method or str(class name). Default 'AlbersConicEqualArea'.
        Projection method. If it is the name of a projection method class, it will refer 
        to the default projection parameters of the projection method. See more projection 
        method class: projection module!

    GCS = str, int or SpatialReference. Default 'WGS84'.
        Geographic coordinate system in the projected coordinate system. Can be EPSG, WKT, Proj4, 
        and other types of coordinate characters or a SpatialReference class.
        
    AeraOfUse = list or None. Default None.
        Geographic areas of [West, South, East, North]. Default(None) is the maximum range 
        defined in the projection method.
        
    Returns
    ----------
    SpatialReference.      

    '''

    name = str(Name)
    
    ## 1. 投影方法
    if isinstance(ProjMethod, str):
        sel_proj_m = getattr(projm, ProjMethod, None)
        if sel_proj_m is None:
            raise error.SpatRefError(f'"{ProjMethod}" is not the default prime projection.')

        proj_m = sel_proj_m()
        proj_par = proj_m.ProjPARInWKT
       
    else:
        proj_par = getattr(ProjMethod, 'ProjPARInWKT', None)
        if proj_par is None:
            raise error.SpatRefError(f'"{ProjMethod}" is not a GMA projection method.') 
        proj_m = ProjMethod
     
    ## 2. 线性单位        
    if isinstance(LinearUnit, str):
        linear_unit = getattr(LinearUnits, LinearUnit, None)
        if linear_unit is None:
            raise error.SpatRefError(f'"{LinearUnit}" is not the default prime meridian.')   
        linear_unit_name = LinearUnit
    else:
        linear_unit_name = 'GMA PRIMEM'
        linear_unit = LinearUnit
   
    ## 3. 地理坐标系    
    spat = SpatRef(GCS)
    if 'geographic' not in spat.Type:
        raise error.SpatRefError(f'"{GCS}" cannot be resolved to a geographic coordinate system.') 
    gcs_wkt = spat.Export() 
    
    ## 4.坐标系的使用区域
    if AeraOfUse is None:
        use_bou = proj_m.AeraOfUse
    else:
        use_bou = AeraOfUse
    aera_of_use = f',USAGE[BBOX[{use_bou[1]},{use_bou[0]},{use_bou[3]},{use_bou[2]}]]'
    
    wkt = ' PROJCS["%s",%s,%s,UNIT["%s",%s],AXIS["Easting",EAST],AXIS["Northing",NORTH]%s]'
    
    wkt = wkt % (name, gcs_wkt, proj_par, linear_unit_name, linear_unit, aera_of_use)

    return SpatRef(wkt)
    