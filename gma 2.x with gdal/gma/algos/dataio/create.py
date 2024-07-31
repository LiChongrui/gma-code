# -*- coding: utf-8 -*-

from .base import (_ogr, _gdal, _gdal_array, BaseFeature, BaseFieldDefn, np, 
                   pd, arrpro, check, env, OpenEx, Iterable)

from .utils import _MEMTempPath, CreateVectorEx
from . import dtype
from .veds import Layer, Feature
from .rads import DataSet
from .open import Open
from .warp import VectorTranslate
from .spatref import SpatialReference

def CreateGeoDataBase(DBPath, Format = 'GPKG'):
    '''创建数据库'''

    DBFormat = ['LIBKML', 'SQLite', 'ODS', 'GPKG', 'OpenFileGDB']
    
    if Format not in DBFormat:
        raise TypeError(f'Unsupported GeoDataBase Format! Please select one from {DBFormat}!')

    Driver = _ogr.GetDriverByName(Format)
    _ogr.Driver_CreateDataSource(Driver, DBPath)

    return Open(DBPath, 1)

def CreateGeometry(GeomStrOrPoints, GeomType = None, Proj = 'WGS84'):
    '''创建几何体'''
    Spat = SpatialReference(Proj)
    
    def _from_str(GeomStr):
        CType = ['Wkt', 'Json', 'EsriJson', 'GML', 'Wkb']
        for Type in CType:
            try:
                OGRGeom = eval(f'_ogr.CreateGeometryFrom{Type}')(GeomStr)          
                if OGRGeom is not None:
                    if _ogr.Geometry_IsEmpty(OGRGeom) is False:
                        return OGRGeom
            except:
                pass
        raise RuntimeError('Unable to create input as Feature!')
        
    def _from_points(Points, GeomType):
        StrPoints = str(Points).replace('(', '[').replace(')', ']')
        for i in range(4):
            JSONP = '{"type":"%s", "coordinates":%s}' % (GeomType, f'{"[" * i}{StrPoints}{"]" * i}')
            OGRGeom = _ogr.CreateGeometryFromJson(JSONP)
            if OGRGeom is None:
                continue
            if _ogr.Geometry_IsEmpty(OGRGeom) is False:
                return OGRGeom
            
        raise RuntimeError('Unable to create input points as Feature!')  
        
    if isinstance(GeomStrOrPoints, (np.ndarray, tuple, list)) is False:
        OGRGeom = _from_str(GeomStrOrPoints) 
    else:
        if GeomType is None:
            GeomType = 'MultiPolygon'
        else:
            GeomType = dtype.GMAToOGRDT(GeomType)

        if isinstance(GeomStrOrPoints, np.ndarray):
            GeomStrOrPoints = GeomStrOrPoints.tolist()
        elif isinstance(GeomStrOrPoints, tuple):
            GeomStrOrPoints = list(GeomStrOrPoints)

        OGRGeom = _from_points(GeomStrOrPoints, GeomType) 
        
    if _ogr.Geometry_GetGeometryType(OGRGeom) in [3, 6]:
        _ogr.Geometry_CloseRings(OGRGeom)
    
    _ogr.Geometry_AssignSpatialReference(OGRGeom, Spat._spat_ref)
    
    return OGRGeom

def CreateFeature(GeomStrOrPoints, GeomType = None, Proj = 'WGS84'):
    '''创建Feature'''

    OGRGeom = CreateGeometry(GeomStrOrPoints, 
                             GeomType = GeomType, 
                             Proj = Proj)
    
    OGRFeature = BaseFeature(_ogr.new_FeatureDefn())
    
    _ogr.Feature_SetGeometry(OGRFeature, OGRGeom)
    
    return Feature(OGRFeature)

def CreateLayer(*Features, Name = 'GMALayer', Proj = 'WGS84', GeomType = None, 
                Output = None, Format = 'GPKG'):
    '''创建 gma Layer！'''

    SpatRef = SpatialReference(Proj)
    GeomType = 0 if GeomType is None else dtype.GMAToOGRCode(GeomType)
     
    from .base import get
    VeFormat = get.GetVectorFormat(Format)

    BaseDataSource = CreateVectorEx(Output, VeFormat)
    
    ENCODING = VeFormat.CreationOptions.get('ENCODING') 
    if ENCODING is None:
        opts = []
    else:
        opts = [f"ENCODING={ENCODING}"]
    OGRLayer = _ogr.DataSource_CreateLayer(BaseDataSource, Name, 
                                           srs = SpatRef._spat_ref,
                                           geom_type = GeomType,
                                           options = opts)
    
    def _CreateField(name, ftype, *args):
        FieldD = BaseFieldDefn(name, ftype) 
        if args:
            _ogr.FieldDefn_SetPrecision(FieldD, args[0])
            _ogr.FieldDefn_SetWidth(FieldD, args[1])
        try:
            _ogr.Layer_CreateField(OGRLayer, FieldD)
        except:
            pass
        return

    def SetFeature(FT):
        
        if isinstance(FT, Feature) is False:
            return
        if FT.SpatRef != SpatRef:
            FT = FT.Reproject(SpatRef)

        if len(FT.FieldsInfo) == 0:
            _CreateField('GmaFID', 0) 
            FTNew = BaseFeature(_ogr.Layer_GetLayerDefn(OGRLayer))
            _ogr.Feature_SetGeometry(FTNew, FT._geom)
            _ogr.Feature_SetField(FTNew, 'GmaFID', FT.FID)    
        else:
            for _, D in FT.FieldsInfo.iterrows():
                _CreateField(D['Field Name'], D['Data Type Code'],
                             D['Precision'], D['Width'])
                
            FTNew = BaseFeature(_ogr.Layer_GetLayerDefn(OGRLayer))
            _ogr.Feature_SetFrom(FTNew, FT._feature)
        
        try:
            _ogr.Layer_UpsertFeature(OGRLayer, FTNew)
        except:
            try:
                _ogr.Layer_CreateFeature(OGRLayer, FTNew)
            except:
                pass

    for FT in Features:
        if isinstance(FT, Iterable):
            for ft in FT:
                SetFeature(ft)
        else:
            SetFeature(FT)
 
    Path = _ogr.MajorObject_GetDescription(BaseDataSource)
    BaseDataSource = None
        
    return Layer(OpenEx(Path, 1))


def CreateDataSetBase(Array, Projection = None, Transform = None, DataType = None, NoData = None, 
                      ComputeStatistics = True, Metadata = None):
    
    '''创建 gma DataSetBase！'''

    Array = arrpro.ToNumericArray(Array)
    
    if Array.ndim not in [2, 3]:
        raise TypeError('The array must be 2 or 3 dimensional! '
                        f'Input dimension: {Array.ndim}!')
    elif Array.ndim == 2:
        Array = np.expand_dims(Array, 0)    
    
    if DataType is not None:
        NumpyDataType = dtype.GMAToNumpyDT(DataType)
        Array = Array.astype(NumpyDataType)
        
    ## gdal 无法识别 np.uintc 和 np.intc 两种数据标识
    if Array.dtype.type == np.uintc:
        Array = Array.astype(np.uint32)
    elif Array.dtype.type == np.intc:
        Array = Array.astype(np.int32)
        
    if NoData is None:
        GMADT = dtype.NumpyToGMADT(Array.dtype)
        NoData = dtype.GetDefaultNoDataValue(GMADT)
    else:
        NoData = check.ValueType(NoData, 'unfinite')
   
    BaseDataSet = _gdal_array.OpenNumPyArray(Array, True) 
    if Projection is not None:
        Spat = SpatialReference(Projection)
        _gdal.Dataset_SetSpatialRef(BaseDataSet, Spat._spat_ref) 
        
    if Transform is None:    
        Transform = (1, 1, 0, 1, 0, -1)
    _gdal.Dataset_SetGeoTransform(BaseDataSet, Transform)  
    
    if isinstance(Metadata, dict):
        _gdal.MajorObject_SetMetadata(BaseDataSet, Metadata)

    for i in range(len(Array)):
        BaseBand = _gdal.Dataset_GetRasterBand(BaseDataSet, i + 1)
        # 写入波段NoData
        _gdal.Band_SetNoDataValue(BaseBand, NoData)  
        # 写入波段统计量
        if ComputeStatistics:
            try:
                Statistics = _gdal.Band_ComputeStatistics(BaseBand, False)
                _gdal.Band_SetStatistics(BaseBand, *Statistics)
            except:
                pass
            
    _gdal.Dataset_FlushCache(BaseDataSet)    
    
    return BaseDataSet
    

def CreateDataSet(Array, Output = None, Projection = None, Transform = None,
                  DataType = None, NoData = None, Format = 'GTiff', 
                  ComputeStatistics = True, Metadata = None):
    '''创建 gma DataSet！'''
    
    BaseDataSet = CreateDataSetBase(Array, Projection, Transform, DataType, NoData, 
                                    ComputeStatistics, Metadata)
    
    GMAResule = DataSet(BaseDataSet) 
    GMAResule._numpy_data = Array
    
    if Format is None:
        return GMAResule   
    else:     
        if Output is None:
            Output = _MEMTempPath()
        else:
            Output = check.ParentPath(Output, Format)
        GMAResule.SaveAs(Output, Format)

def ReadDataFrameAsLayer(DataFrame, Projection = 'WGS84', KeepWKT = False):
    '''从 pandas DataFrame 创建 gma Layer！'''
    
    if isinstance(DataFrame, pd.DataFrame) is False:
        raise ValueError(f'{DataFrame} is not a pandas DataFrame!')
    
    ColNames = list(DataFrame.columns)
    if 'WKT' in ColNames:
        if KeepWKT is False:
            ColNames.remove('WKT')   
        GeomC = 'geometry AS geom,'
    else:
        GeomC = ''
   
    KeepField = '","'.join(map(str, ColNames))
    
    BufCSV = DataFrame.to_csv(index = True)
    VirtualCSVPath = f"{env.WorkSpace}/temp.csv"
    _gdal.FileFromMemBuffer(VirtualCSVPath, BufCSV)
    
    Proj = SpatialReference(Projection).Export()
    
    SQLStatement = f'''SELECT {GeomC}"{KeepField}" FROM "temp"'''

    BaseDataSet = VectorTranslate(VirtualCSVPath, _MEMTempPath(EXT = '.gpkg'),
                                  srcSRS = Proj, 
                                  dstSRS = Proj, 
                                  skipFailures = True,
                                  SQLDialect = "SQLITE",
                                  SQLStatement = SQLStatement,
                                  layerName = 'GMALayer')

    
    ## 移除临时文件
    _gdal.Unlink(VirtualCSVPath)
    
    return Layer(BaseDataSet)    