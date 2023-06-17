# -*- coding: utf-8 -*-


from .dataio import *
from ..spmis.poly import *
from .spat import SpatialReference
from .format import VEFORProcessing, RAFORProcessing
from . import dtype
from ...relation.driver import RasterFormatInfo, VectorFormatInfo
from ...relation import initialize


def _CreateFieldDefn(FieldsDefn = {}):
    '''生成 OGR FieldDefn！'''
    
    if isinstance(FieldsDefn, dict) is False:
        FieldsDefn = {}    

    OGRFieldsDefn = []
    
    for Name, Defn in FieldsDefn.items():
        if isinstance(Defn, dict) is False:
            continue

        if 'Data Type Code' in Defn:
            try:
                FDefn = ogr.FieldDefn(Name, Defn['Data Type Code'])
                
                # FeatureDefn.AddFieldDefn(ogr.FieldDefn(Name, Defn['Data Type Code']))
            except:
                continue  
        if 'Precision' in Defn:
            try:
                FDefn.SetPrecision(Defn['Precision'])
            except:
                pass    
            
        if 'Width' in Defn:
            try:
                FDefn.SetWidth(Defn['Width'])
            except:
                pass   
        OGRFieldsDefn.append(FDefn)
  
    return OGRFieldsDefn

def _CreateOGRFeature(Points, Type = 'Polygon', Projection = 'WGS84', FieldsDefn = {}):
    '''创建 OGR Feature!'''

    OGRFieldsDefn = _CreateFieldDefn(FieldsDefn)
    
    FeatureDefn = ogr.FeatureDefn()
    for OGRFD in OGRFieldsDefn:
        FeatureDefn.AddFieldDefn(OGRFD)
    
    
    TypeCode = dtype.GMAToOGRCode(Type)
    Type = GMAToOGRDT(Type)
    
    FeatureDefn.SetGeomType(TypeCode)

    FT = ogr.Feature(FeatureDefn)
    
    Spat = SpatialReference(Projection)
    Proj = Spat.Export()
    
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
    
    return FT

def _GMAFeatureToOGR(GMAFeature):
    '''GMAFeature 转到 ogr Feature!'''
    FieldsInfo = GMAFeature.FieldsInfo
    
    DefnInfo = FieldsInfo[['Field Name', 'Data Type Code', 'Precision', 'Width']]
    DefnInfo = DefnInfo.set_index('Field Name').T.to_dict()
    
    OGRFeature = _CreateOGRFeature(GMAFeature.Points, 
                                   GMAFeature.GeomType, 
                                   GMAFeature.Projection,
                                   DefnInfo)
    Fields = GMAFeature.Fields
    for k, v in Fields.items():
        OGRFeature.SetField(k, v)
        
    return OGRFeature

def CreateFeature(Points, Type = 'Polygon', Projection = 'WGS84', FieldsDefn = {}):
    '''创建 Feature!'''
    OGRFT = _CreateOGRFeature(Points, Type, Projection, FieldsDefn)
    NewF = Feature(OGRFT)
    
    return NewF    

def TranslateFeatureToDataSet(GMAFeature, Resolution = 1, Attribute = None, Boundary = None):
    '''将 Feature 转换为 DataSet！'''
    CreateLY = CreateLayerFromFeature('Memory', '')
    
    GMALayer = CreateLY.Create(GMAFeature, '', None, None)
    
    return TranslateLayerToDataSet(GMALayer, Resolution, Attribute, Boundary)
    

def TranslateLayerToDataSet(GMALayer, Resolution = 1, Attribute = None, Boundary = None):
    '''将 Feature 转换为 DataSet！'''
    if isinstance(GMALayer, Layer) is False:
        raise TypeError('Please enter the gma Layer.') 

    initialize.CheckGEOPAR(Resolution = Resolution)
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
    OGRFieldsDefn = _CreateFieldDefn(DefnInfo)
    
    for OGRFD in OGRFieldsDefn:
        OGRLayer.CreateField(OGRFD)
    
    # 1.3 将 GMALayer 的 Feature 添加到 ogr.Layer
    for FT in GMALayer._LayeriNFO['Features']:
        if isinstance(FT, Feature):
            FT = _GMAFeatureToOGR(GMAFeature)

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
    
class CreateLayerFromFeature(VEFORProcessing):
    '''从 Feature 创建 Layer！'''
    def __init__(self, Format, OutFile):
        super().__init__(Format)
        
        self._CCreationFormat()
        if self.Format == 'Memory':
            self.OutFile = str(OutFile)
        else:
            self.OutFile = initialize.SUPCNFilePath(OutFile, self.Format)   
            
    def _CCreationFormat(self):
        '''创建格式检查'''
        CFormat = VectorFormatInfo().CreatableFormats
        # CFormat.remove('VRT')  
        if self.Format not in CFormat:
            CFormatS = ', '.join(list(CFormat))
            raise ValueError(f'Does not support saving arrays as "{self.Format}" format! (Supported format to write out: {CFormatS})')
    
    def _CSpatRef(self, Projection):
        '''坐标系'''    
        CSpatRef = SpatialReference(Projection)

        return CSpatRef
    
    def _CreateLayer(self, OGRFeatures, FieldsInfo, Name = ''):
        '''生成  Layer!'''
        Driver = ogr.GetDriverByName(self.Format)
        DS = Driver.CreateDataSource(self.OutFile)

        OGRLayer = DS.CreateLayer(str(Name), srs = self.InSpat._Spat, 
                                  geom_type = self.TypeCode) 
        
        for i, D in FieldsInfo.iterrows():
            
            # 创建字段
            FieldD = ogr.FieldDefn(D['Field Name'], D['Data Type Code'])
            FieldD.SetPrecision(D['Precision'])
            FieldD.SetWidth(D['Width'])

            # 添加字段到 Layer
            OGRLayer.CreateField(FieldD)
        
        for OGRF in OGRFeatures:

            OGRLayer.CreateFeature(OGRF)

        return Layer(OGRLayer)
     
    def Create(self, *Features, Name = '', Projection = 'WGS84', Type = 'Polygon'):
        '''创建图层'''
        Features = list(Features)

        for i in range(len(Features) - 1, -1, -1):
            F = Features[i]
            if isinstance(F, Feature) is False:
                Features.remove(F)
                
        if Features:
           
            F0 = Features[0]
            
            if Projection is None:
                Projection = F0.Projection

            if Type is None:
                Type = F0.GeomType
                
            self.InSpat = self._CSpatRef(Projection)
            self.TypeCode = dtype.GMAToOGRCode(Type)
            self.Type = Type
                
            FieldsInfo = F0.FieldsInfo

            OGRFeatures = [_GMAFeatureToOGR(F) for F in Features]
                
            LYNew = self._CreateLayer(OGRFeatures, FieldsInfo, Name = str(Name))
      
            return LYNew     

class CreateDataSetFromArray(RAFORProcessing):
    '''根据数组创建数据集！'''
    def __init__(self, Format, OutFile):
        
        super().__init__(Format)
        
        self._CCreationFormat()
        if self.Format == 'MEM':
            self.OutFile = str(OutFile)
        else:
            self.OutFile = initialize.SUPCNFilePath(OutFile, self.Format)   
            
    def _CCreationFormat(self):
        '''创建格式检查'''
        CFormat = RasterFormatInfo().CreatableFormats
        CFormat.remove('VRT')  
        if self.Format not in CFormat:
            CFormatS = ', '.join(list(CFormat))
            raise ValueError(f'Does not support saving arrays as "{self.Format}" format! (Supported format to write out: {CFormatS})')
            
            
    def _CDataType(self, DataType, Array):
        '''数据类型'''
        if DataType is not None:
            DTCode = dtype.GMADTToGDALCode(DataType)
        else:
            NPDataType = Array.dtype.name
            DataType = dtype.NumpyToGMADT(NPDataType)
            DTCode = dtype.GMADTToGDALCode(DataType)     
            
        return DTCode, DataType
    
    def _CTransform(self, Transform):
        '''仿射变换'''
        if Transform is not None:
            Transform = ToNumericArray(Transform)
            if (Transform.ndim == 1)&(np.isnan(Transform).any() == False)&(Transform.size == 6):
                Transform = tuple(Transform)
            else:
                raise TypeError('The affine transformation must be a 6 data tuple!') 
        else:
            Transform = (0, 1, 0, 0, 0, -1)
            
        return Transform
    
    def _CProjection(self, Projection):
        '''坐标系'''    
        if Projection is not None:
            Projection = SpatialReference(Projection).Export()
        else:
            Projection = ''
        
        return Projection
    
    
    def _CNoData(self, NoData, DataType):
        '''输出无效值'''      
    
        if isinstance(NoData, (int, float)):
            pass
        else:
            NoData = dtype.GetDefaultNoDataValue(DataType)
        
        return NoData
    
    def Create(self, Array, DataType = None, Transform = None, Projection = None, NoData = None):
        '''创建数据集'''
        
        Array = ToNumericArray(Array).squeeze()
        
        DTCode, DataType = self._CDataType(DataType, Array)
        
        Transform = self._CTransform(Transform)
        
        Projection = self._CProjection(Projection)
        
        NoData = self._CNoData(NoData, DataType)
        
        if Array.ndim not in [2, 3]:
            raise TypeError(f'The output array must be 2-dimensional or 3-dimensional! Input dimension: {DataArray.ndim}!')
        if Array.ndim == 2:
            Array = np.expand_dims(Array, 0)

        Bands, Rows, Columns = Array.shape    
    
        # 创建数据集
        Driver = gdal.GetDriverByName(self.Format)
        GDALDataSet = Driver.Create(self.OutFile, Columns, Rows, Bands, DTCode)
        GDALDataSet.SetGeoTransform(Transform)   
        GDALDataSet.SetProjection(Projection) 
        
        # 写入波段
        for i in range(Bands):
            # 写入数据
            GDALDataSet.GetRasterBand(i + 1).SetNoDataValue(NoData)
            GDALDataSet.GetRasterBand(i + 1).WriteArray(Array[i])
            GDALDataSet.GetRasterBand(i + 1).ComputeStatistics(False)
        GDALDataSet.FlushCache()
        
        return DataSet(GDALDataSet)
    
