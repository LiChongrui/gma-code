# -*- coding: utf-8 -*-

from .base import (CreateBaseFeature, OpenNumPyArray, FileFromMemBuffer, 
                   np, pd, arrpro, check, Iterable, env)

from .utils import CreateVectorEx, _RandintName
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

def CreateGeometry(GeomStrOrPoints, GeomType = 'Polygon', Proj = 'WGS84', **kwargs):
    '''创建几何体'''
    Spat = SpatialReference(Proj)
      
    if isinstance(GeomStrOrPoints, (np.ndarray, tuple, list)) is False:
        from .base import CreateGeometryFromStr
        OGRGeom = CreateGeometryFromStr(GeomStrOrPoints) 
    else:
        GeomType = dtype.GetGeomTypeName(GeomType)

        if isinstance(GeomStrOrPoints, np.ndarray):
            GeomStrOrPoints = GeomStrOrPoints.tolist()
        elif isinstance(GeomStrOrPoints, tuple):
            GeomStrOrPoints = list(GeomStrOrPoints)
            
        from .base import CreateGeometryFromPoints
        OGRGeom = CreateGeometryFromPoints(GeomStrOrPoints, GeomType) 
    
    if OGRGeom is None:
        raise RuntimeError('Unable to create input as Feature!')
        
    if 'POLYGON' in OGRGeom.geom_type.upper():
        OGRGeom.close_rings()
    
    OGRGeom.set_spat_ref(Spat._spat_ref)
    OGRGeom = OGRGeom.self_tran(method = 'MakeValid')
    OGRGeom = OGRGeom.self_tran(method = 'Normalize')

    return OGRGeom

def CreateFeature(GeomStrOrPoints, GeomType = 'Polygon', Proj = 'WGS84', **kwargs):
    '''创建Feature'''

    OGRGeom = CreateGeometry(GeomStrOrPoints, 
                             GeomType = GeomType, 
                             Proj = Proj)
    
    OGRFeature = CreateBaseFeature()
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
                                       geom_type = GeomType,)# options = opts)
      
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
            
    if (len(Names) == 0) and Features:
        BaseLayer.create_new_field('GmaFID', 0)

    from .veds import Layer
    return Layer(BaseDataS)

def CreateDataSetBase(Array, Projection = None, Transform = None, DataType = None, NoData = None, 
                      ComputeStatistics = False, Metadata = None, **kwargs):
    
    '''创建 gma DataSetBase！'''
    if isinstance(Array, np.ndarray) is False:
        Array = arrpro.ToNumericArray(Array)
    
    if Array.ndim not in [2, 3]:
        raise TypeError('The array must be 2 or 3 dimensional! '
                        f'Input dimension: {Array.ndim}!')
    elif Array.ndim == 2:
        Array = np.expand_dims(Array, 0)    
    
    if DataType is not None:
        NumpyDataType = dtype.RasterToNumpyDataType(DataType)
        Array = Array.astype(NumpyDataType)
    else:
        ## 对无法转换为 gma 识别的数据类型进行处理
        GmaDT = dtype.NumpyToRasterDataType(Array.dtype)
        NumpyDataType = dtype.RasterToNumpyDataType(GmaDT)
        
        if Array.dtype.type != NumpyDataType:
            Array = Array.astype(NumpyDataType)
 
    if NoData is None:
        GMADT = dtype.NumpyToRasterDataType(Array.dtype)
        NoData = dtype.GetDefaultNoDataValue(GMADT)
    else:
        NoData = check.ValueType(NoData, 'unfinite')
   
    BaseDataSet = OpenNumPyArray(Array, True) 
    if Projection is not None:
        Spat = SpatialReference(Projection)
        BaseDataSet.set_spat_ref(Spat._spat_ref) 
        
    if Transform is None:    
        Transform = (1, 1, 0, 1, 0, -1)
    BaseDataSet.set_geo_transform(Transform)  
    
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
            
    BaseDataSet.flush_cache()
    
    return BaseDataSet
    
def CreateDataSet(Array, Output = None, Projection = None, Transform = None,
                  DataType = None, NoData = None, Format = 'GTiff', 
                  ComputeStatistics = False, Metadata = None, **kwargs):
    '''创建 gma DataSet！'''
    
    BaseDataSet = CreateDataSetBase(Array, Projection, Transform, DataType, NoData, 
                                    ComputeStatistics, Metadata)
    
    from .rads import DataSet
    GMAResule = DataSet(BaseDataSet) 

    if Format is None:
        return GMAResule   
    else:     
        GMAResule.SaveAs(Output, Format)

def ReadDataFrameAsLayer(DataFrame, Projection = 'WGS84', KeepWKT = False, **kwargs):
    '''从 pandas DataFrame 创建 gma Layer！'''
    
    if isinstance(DataFrame, pd.DataFrame) is False:
        raise ValueError(f'{DataFrame} is not a pandas DataFrame!')
        
    BufCSV = DataFrame.to_csv(index = False)
    
    name = _RandintName()
    VirtualCSVPath = f"{env.WorkSpace}/{name}.csv"
    FileFromMemBuffer(VirtualCSVPath, BufCSV)
    Proj = SpatialReference(Projection).Export()

    from . import vrt
    vrt_ds_sql = vrt.VRTDataSource()
    VRTPars = vrt_ds_sql.add_file(VirtualCSVPath, NewName = name)
    VRTPars.set_item('LayerSRS', text = Proj)
    
    if not KeepWKT:
        VRTPars.set_OpenOptions(OpenOptions = {'KEEP_GEOM_COLUMNS':'No'})
    vrt_file = vrt_ds_sql.to_file()

    from .open import ReadVector
    NewLayer = ReadVector(vrt_file)
 
    return NewLayer
    
    ###########################################################################

    # ColNames = list(DataFrame.columns)
    # if set(ColNames) == set(['WKT']):
    #     DataFrame = DataFrame.reset_index()
    #     DataFrame.rename(columns = {'index':'GmaID'}, inplace = True)
    #     ColNames = list(DataFrame.columns)
        
    # if 'WKT' in ColNames:
    #     if KeepWKT is False:
    #         ColNames.remove('WKT')   
    #     GeomC = 'geometry AS geom,'
    # else:
    #     GeomC = ''
        
    # KeepField = '","'.join(map(str, ColNames))
    
    # BufCSV = DataFrame.to_csv(index = True)

    # name = _RandintName()
    # VirtualCSVPath = f"{env.WorkSpace}/{name}.csv"
    # FileFromMemBuffer(VirtualCSVPath, BufCSV)
    # Proj = SpatialReference(Projection).Export()

    # SQLStatement = f'''SELECT {GeomC}"{KeepField}" FROM "{name}"'''

    # from .open import Open

    # GDB = Open(VirtualCSVPath)
    # NewLayer = GDB.SQLQuery(SQLStatement, LayerSRS = Proj)
    
    # if env.VectorReadMode == 1:
    #     # ## 移除临时文件
    #     GDB._dataset.un_link()
    
    # return NewLayer# Layer(BaseDataSet)    
