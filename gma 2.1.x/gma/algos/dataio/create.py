# -*- coding: utf-8 -*-

from .base import (CreateBaseFeature, OpenNumPyArray, FileFromMemBuffer, 
                   np, pd, arrpro, check, Iterable, env, tools)

from .utils import CreateVectorEx, _RandintName, _MEMTempPath
from . import dtype

from .spatref import SpatialReference

def CreateGeoDataBase(DBPath, Format = 'GPKG', **kwargs):
    '''创建数据库'''
    DBFormat = ['LIBKML', 'SQLite', 'ODS', 'GPKG', 'OpenFileGDB']
    if Format not in DBFormat:
        raise TypeError(f'Unsupported GeoDataBase Format! Please select one from {DBFormat}!')
        
    NewDS = CreateVectorEx(Output = DBPath, Format = Format)
    
    from .database import GeoDataBase
    return GeoDataBase(NewDS)

def CreateGeometry(GeomStrOrPoints, GeomType = 'Polygon', Proj = 'WGS84'):
    '''创建几何体'''
    Spat = SpatialReference(Proj)
      
    if isinstance(GeomStrOrPoints, (np.ndarray, tuple, list)) is False:
        from .base import CreateBaseGeometryFromStr
        OGRGeom = CreateBaseGeometryFromStr(GeomStrOrPoints) 
    else:
        GeomType = dtype.GetTranGeomTypeName(GeomType)
        if isinstance(GeomStrOrPoints, np.ndarray):
            GeomStrOrPoints = GeomStrOrPoints.tolist()
        elif isinstance(GeomStrOrPoints, tuple):
            GeomStrOrPoints = list(GeomStrOrPoints)
        
        from .base import CreateBaseGeometryFromPoints
        OGRGeom = CreateBaseGeometryFromPoints(GeomStrOrPoints, GeomType) 
    
    if OGRGeom is None:
        raise RuntimeError('Unable to create input as Feature!')
        
    if 'POLYGON' in OGRGeom.geom_type.upper():
        OGRGeom.close_rings()
    
    OGRGeom.set_spat_ref(Spat._spat_ref)
    OGRGeom = OGRGeom.self_tran(method = 'MakeValid')
    OGRGeom = OGRGeom.self_tran(method = 'Normalize')

    return OGRGeom

def CreateFeature(GeomStrOrPoints, GeomType = 'Polygon', Proj = 'WGS84', Fields = {}):
    '''创建Feature'''

    OGRGeom = CreateGeometry(GeomStrOrPoints, GeomType = GeomType, Proj = Proj)
    
    from .base import BaseFeatureDefn, CreateBaseFieldDefn
    
    FeatureDefn = BaseFeatureDefn() 
    ################## 创建字段定义
    set_fv = {}
    for k, v in Fields.items(): 
        v = list(tools.keep_iterable(v))
        if len(v) >= 2:
            v[1] = dtype.GetFieldDataTypeCode(v[1])
        oFieldID = CreateBaseFieldDefn(k, *v)
        FeatureDefn.add_field_defn(oFieldID)
        if v[0]:
            set_fv[k] = v[0]
    
    OGRFeature = CreateBaseFeature(FeatureDefn)
    ################## 设置字段值
    for k, v in set_fv.items(): 
        OGRFeature.set_field(k, v)
        
    OGRFeature.set_geom(OGRGeom)
    
    from .veds import Feature
    return Feature(OGRFeature)

def CreateLayer(*Features, Name = None, Proj = 'WGS84', GeomType = None, 
                Output = None, Format = None, **kwargs):
    '''创建 gma Layer！'''

    SpatRef = SpatialReference(Proj)

    GeomType = 0 if GeomType is None else dtype.GetGeomTypeCode(GeomType)
    Name = _RandintName() if Name is None else str(Name)

    BaseDataS = CreateVectorEx(Output, Format)

    BaseLayer = BaseDataS.create_layer(Name, srs = SpatRef._spat_ref,
                                       geom_type = GeomType, options = kwargs)
      
    Names = []
    def SetFeature(FT):
        if FT.SpatRef != SpatRef:
            FT = FT.Reproject(SpatRef)
            
        for i, fdn in FT._iter_fdn_():
            n = fdn.name
            if n not in Names:
                Names.append(n)
                BaseLayer.set_field(fdn)
        
        NewBaseFT = CreateBaseFeature(BaseLayer.feature_defn)
        NewBaseFT.set_from(FT._feature)

        BaseLayer.set_feature(NewBaseFT)

    for FT in Features:
        if isinstance(FT, Iterable):
            for ft in FT:
                SetFeature(ft)
        else:
            SetFeature(FT)

    from .veds import Layer
    return Layer(BaseDataS)

def CreateDataSet(Array, Output = None, Projection = None, GeoTransform = None,
                  DataType = None, NoData = None, Format = 'GTiff',
                  ComputeStatistics = False, Metadata = None, **kwargs):
    
    if 'Transform' in kwargs:
        print('Parameter "Transform" has been deprecated, please use "GeoTransform" instead.')
        GeoTransform = kwargs.pop('Transform')

    '''创建 gma DataSet！'''
    if isinstance(Array, np.ndarray) is False:
        Array = arrpro.ToNumericArray(Array)
    
    if Array.ndim not in [2, 3]:
        raise TypeError('The array must be 2 or 3 dimensional! '
                        f'Input dimension: {Array.ndim}!')
    elif Array.ndim == 2:
        Array = np.expand_dims(Array, 0)    

    if DataType is not None:
        NewNumpyDataType = dtype.RasterToNumpyDataType(DataType)
    else:
        NewNumpyDataType = dtype.RasterToNumpyDataType(Array.dtype)
    if Array.dtype != NewNumpyDataType:
        Array = Array.astype(NewNumpyDataType)
        
    if NoData is None:
        NoData = dtype.GetDefaultNoDataValue(Array.dtype)
    else:
        NoData = check.ValueType(NoData, 'unfinite')
   
    BaseDataSet = OpenNumPyArray(Array, True) 
    if Projection is not None:
        Spat = SpatialReference(Projection)
        BaseDataSet.set_spat_ref(Spat._spat_ref) 
        
    if GeoTransform is None:    
        GeoTransform = (1, 1, 0, 1, 0, -1)
    BaseDataSet.set_geo_transform(GeoTransform)  
    
    if isinstance(Metadata, dict):
        BaseDataSet.set_metadata(Metadata)

    for i in range(len(Array)):
        BaseBand = BaseDataSet.get_band(i + 1)
        # 写入波段NoData
        BaseBand.set_nodata(NoData)  
        # 写入波段统计量
        if ComputeStatistics:
            try:
                Statistics = BaseBand.get_statistics(False)
                BaseBand.set_statistics(*Statistics)
            except:
                pass
            
    from .rads import GMARasterTranslate
    
    GMAResult = GMARasterTranslate(BaseDataSet, Output, Format, **kwargs)
    
    return GMAResult

def CreateLayerFromDataFrame(DataFrame, Projection = 'WGS84', KeepWKT = False, **kwargs):
    '''从 pandas DataFrame 创建 gma Layer！'''
    
    if isinstance(DataFrame, pd.DataFrame) is False:
        raise ValueError(f'{DataFrame} is not a pandas DataFrame!')
    
    ## 自动确定几何类型
    if 'WKT' in DataFrame.columns:
        GeomTypes = DataFrame['WKT'].apply(lambda x:x.split('(')[0].strip())
        GeomType = GeomTypes.value_counts().idxmax()
        kwargs['GeometryType'] = dtype.GetWKBGeomTypeName(GeomType)

    BufCSV = DataFrame.to_csv(index = False)
    
    name = _RandintName()
    VirtualCSVPath = f"{env.WorkSpace}/{name}.csv"
    FileFromMemBuffer(VirtualCSVPath, BufCSV)
    Proj = SpatialReference(Projection).Export()

    from . import vrt
    vrt_ds_sql = vrt.VRTDataSource()
    
    kwargs['LayerSRS'] = Proj
    VRTPars = vrt_ds_sql.add_file(VirtualCSVPath, NewName = name, **kwargs)

    if not KeepWKT:
        VRTPars.set_OpenOptions(OpenOptions = {'KEEP_GEOM_COLUMNS':'No'})
    vrt_file = vrt_ds_sql.to_file()

    from .open import ReadVector
    NewLayer = ReadVector(vrt_file)
 
    return NewLayer  

def BuildVirtualRasterDataSet(GMADataSets, **kwargs):
    
    from .warp import BuildVRT, OpenEx
    from .rads import DataSet
    
    GMADataSets = tools.keep_iterable(GMADataSets)
    thisDS = [ds._dataset if isinstance(ds, DataSet) else OpenEx(ds) for ds in GMADataSets]
    output = _MEMTempPath('.vrt') 
    
    kwargs['separate'] = True
    resDS = BuildVRT(thisDS, output, **kwargs)
    
    return DataSet(resDS)

def BuildVirtualVectorDataBase(GMALayers, **kwargs):

    from .vrt import VRTDataSource
    from .veds import Layer
    from .open import Open
    from .database import GeoDataBase

    layers = []
    for ly in tools.keep_iterable(GMALayers):
        if isinstance(ly, Layer):
            layers.append(ly)
        else:
            if isinstance(ly, GeoDataBase):
                gdb = ly
            else:
                gdb = Open(ly)
            for l in gdb.iteritems('Layer'):
                layers.append(l)

    vrt_ds = VRTDataSource()
    for i, ly in enumerate(layers):
        vrt_ds.add_layer(ly, NewName = ly.Name, **kwargs)

    return Open(vrt_ds.to_file())
