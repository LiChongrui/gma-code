# -*- coding: utf-8 -*-


from .dataio import *
from ..spmis.poly import *
from .spat import SpatialReference
from .dtype import *

def CreateFeature(Points, Type = 'Polygon', Projection = 'WGS84'):
    '''
    Create a gma Feature.
    
    Parameters
    ----------
    Points,: list.
        The input points. Must be a list!

    **Optional
    ----------
    Type = str. Default 'Polygon'.
        Feature type! It can be 'Point', 'MultiPoint', 'Line', 'MultiLine', 'MultiPolygon' or 'Polygon'.
    
    Projection = str or int. Default 'WGS84'.
        The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters.
    
    Returns
    ----------
    Type: Feature.
    
    '''
    
    if Type not in GeometryType.keys():
        raise ValueError(f'Please select one type from {str(list(GeometryType.keys()))}!') 
        
    Type = GeometryType[Type]
    
    Spat = SpatialReference(Projection)
    Proj = Spat.Export()
    
    FeatureDefn = ogr.FeatureDefn()
    FeatureDefn.SetGeomType(ogr.wkbPolygon)
    
    FT = ogr.Feature(FeatureDefn)
    
    JSONP = {"type":Type, "coordinates": Points}
    JSONP['crs']  = {'type':'name', "properties":{ "name": Projection} }   
    GEOM = ogr.CreateGeometryFromJson(str(JSONP))
    
    def CGEOM(Points):

        for i in range(3):
            Points = [Points]
            JSONP["coordinates"] = Points
            GEOM = ogr.CreateGeometryFromJson(str(JSONP))
            
            if GEOM is None:
                continue
            elif GEOM.IsEmpty() is False:
                break

        if GEOM is None:
            raise RuntimeError('Unable to create input points as Feature!')    
        elif GEOM.IsEmpty():   
            raise RuntimeError('Unable to create input points as Feature!')  

        return GEOM
    
    if GEOM is None:
        GEOM = CGEOM(Points)
    elif GEOM.IsEmpty():
        GEOM = CGEOM(Points)

    FT.SetGeometry(GEOM)   
    NewF = Feature(FT)
    
    return NewF


def CreateLayer(Name = '',  Projection = 'WGS84'):
    
    # 初始化坐标系
    InSpat = SpatialReference(Projection)._Spat
    
    # 创建图层
    Driver = ogr.GetDriverByName('GPKG')
    DS = Driver.CreateDataSource('')
    LY = DS.CreateLayer(str(Name), srs = InSpat, geom_type = ogr.wkbUnknown)
    
    return Layer(LY)

# def CreateDataSet(Bands, Rows, Columns, DataType = 'Float32', Transform = None, Projection = None):
#    '''创建栅格数据集'''
#
#    DTCode = GMADTToGDALCode(DataType)
#    
#    # 创建图层
#    Driver = gdal.GetDriverByName('MEM')
#
#    GDALDataset = Driver.Create("", Columns, Rows, Bands, DTCode)
#
#    if Projection is not None:
#        Projection = SpatialReference(Projection).Export()
#        GDALDataset.SetProjection(Projection)
#    if Transform is not None:
#        GDALDataset.SetGeoTransform(Transform)
#    
#    return DataSet(GDALDataset)


def ReadArrayAsDataSet(Array, DataType = 'Float32', Transform = None, Projection = None, NoData = None):
    '''
    Read NumPy arrays as gma DataSet.
    
    Parameters
    ----------
    Points,: list.
        The input points. Must be a list!

    **Optional
    ----------
    DataType = int or str. Default None.
        A code or string tag for the output raster data type. The default is determined 
        according to the data type of the written array (None). For other types, 
        see rasp.ChangeDataType.

    Transform = tuple. Default None.
        Affine transformation of the output raster. The affine transformation is not 
        specified by default (None).

    Projection = str or int. Default 'WGS84'.
        The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters. The default is no coordinate system!

    NoData = float. Default None.
        Invalid value for output raster. The default is not specified (None).
    
    Returns
    ----------
    Type: DataSet.
    
    '''
    Array = ToNumericArray(Array).squeeze()

    Shape = Array.shape
    if len(Shape) == 3:
        Bands = Shape[0]
    elif len(Shape) == 2:
        Bands = 1
    else:
        raise TypeError(f'The output array must be 2-dimensional or 3-dimensional! Input dimension: {DataArray.ndim}!')
    Columns = Shape[-1]
    Rows = Shape[-2]

    DTCode = GMADTToGDALCode(DataType)

    if isinstance(NoData, (int, float)):
        pass
    else:
        NoData = GetDefaultNoDataValue(DataType)
    
    # 创建数据集
    Driver = gdal.GetDriverByName('MEM')
    GDALDataSet = Driver.Create("", Columns, Rows, Bands, DTCode)

    if Transform is not None:
        Projection = SpatialReference(Projection).Export()
        GDALDataSet.SetProjection(Projection)
    if Transform is not None:
        Transform = ToNumericArray(Transform)
        if (Transform.ndim == 1)&(np.isnan(Transform).any() == False)&(Transform.size == 6):
            Transform = tuple(Transform)
        else:
            raise TypeError('The affine transformation must be a 6 data tuple!')
        GDALDataSet.SetGeoTransform(Transform)

    for i in range(Bands):
        # 写入数据
        
        GDALDataSet.GetRasterBand(i + 1).SetNoDataValue(NoData)
        
        if Bands == 1:
            GDALDataSet.GetRasterBand(i + 1).WriteArray(Array)
        else:
            GDALDataSet.GetRasterBand(i + 1).WriteArray(Array[i])

        GDALDataSet.GetRasterBand(i + 1).ComputeStatistics(False)
    
    return DataSet(GDALDataSet)
