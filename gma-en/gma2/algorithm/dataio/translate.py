# -*- coding: utf-8 -*-

from ..core.spat import SpatialReference
from ..core.check import ValueType, INITBoundary
from ..core.iplib import ogr, gdal, np
from ..core import dtype
from .utils.veds import Layer, Feature
from .utils.rads import DataSet
from .utils import osgeo

from .create import CreateLayerFromFeature

def TranslateFeatureToDataSet(GMAFeature, Resolution = 1, Attribute = None, Boundary = None):
    '''将 Feature 转换为 DataSet！'''
    CreateLY = CreateLayerFromFeature('', 'Memory')
    
    GMALayer = CreateLY.Create(GMAFeature, '', None, None)
    
    return TranslateLayerToDataSet(GMALayer, Resolution, Attribute, Boundary)

def TranslateLayerToDataSet(GMALayer, Resolution = 1, Attribute = None, Boundary = None):
    '''将 Feature 转换为 DataSet！'''
    if isinstance(GMALayer, Layer) is False:
        raise TypeError('Please enter the gma Layer.') 
    Resolution = ValueType(Resolution, 'ureal') 
    Projection = GMALayer.Projection
    InSpat = SpatialReference(Projection)
    TypeCode = dtype.GMAToOGRCode(GMALayer.GeomType)
    
    # 1. 转换 GMALayer ==> ogr.Layer
    # 1.1 创建 ogr.Layer
    Driver = ogr.GetDriverByName('Memory')
    DS = Driver.CreateDataSource('')
    OGRLayer = DS.CreateLayer('', srs = InSpat._Spat, geom_type = TypeCode)
    
    # 1.2 将 GMLayer 字段配置更新到 ogr.Layer
    FieldsInfo = GMALayer.FieldsInfo
    DefnInfo = FieldsInfo[['Field Name', 'Data Type Code', 'Precision', 'Width']]
    DefnInfo = DefnInfo.set_index('Field Name').T.to_dict()
    OGRFieldsDefn = osgeo.CreateFieldDefn(DefnInfo)
    
    for OGRFD in OGRFieldsDefn:
        OGRLayer.CreateField(OGRFD)
    
    # 1.3 将 GMALayer 的 Feature 添加到 ogr.Layer
    for FT in GMALayer._LayeriNFO['Features']:
        if isinstance(FT, Feature):
            FT = osgeo._GMAFeatureToOGR(FT)

        OGRLayer.CreateFeature(FT)

    # 2. 创建数据集
    # 2.1 计算 X, Y 分辨率
    if Boundary is None:
        XMin, YMin, XMax, Ymax = GMALayer.Boundary
    else:
        XMin, YMin, XMax, Ymax = INITBoundary(Boundary)
        
    SH = Resolution * 0.5
    XLON = int(np.ceil((XMax - XMin + SH) / Resolution))
    YLAT = int(np.ceil((Ymax -SH - YMin) / Resolution))
    
    # 2.2 构建仿射变化
    Transform = (XMin, Resolution, 0, Ymax, 0, -Resolution)
    
    # 2.3 构建转换参数
    if Attribute in FieldsInfo['Field Name'].values:
        
        OGRFDT = FieldsInfo.loc[FieldsInfo['Field Name'] == Attribute, 'Data Type'].to_list()[0]
        GDALDTCode = dtype.OGRFieldDTToGDALCode(OGRFDT)
        
        GMADT = dtype.GDALCodeToGMA(GDALDTCode)
        if GMADT == 0:
            raise TypeError(f'Unsupported attribute data type {OGRFDT}!.') 
            
        # NoData = dtype.GetDefaultNoDataValue(GMADT)
        Options = {'options': [f'ATTRIBUTE={Attribute}']}  

    else:
        # NoData = 0
        Options = {'burn_values': [1]}
        GDALDTCode = 1

    # 2.4 创建栅格数据集
    GDALDataSet = gdal.GetDriverByName('MEM').Create('', XLON, YLAT, 1, GDALDTCode)
    GDALDataSet.SetProjection(Projection)
    GDALDataSet.SetGeoTransform(Transform) 
    GDALDataSet.GetRasterBand(1).SetNoDataValue(0)
    
    # 3. 转换
    gdal.RasterizeLayer(GDALDataSet, [1], OGRLayer, **Options) 
    
    return DataSet(GDALDataSet)
    