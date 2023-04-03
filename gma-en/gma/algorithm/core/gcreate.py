# -*- coding: utf-8 -*-


from .dataio import *
from ..spmis.poly import *
from .spat import SpatialReference
from .format import VEFORProcessing, RAFORProcessing
from . import dtype
from ...relation.driver import RasterFormatInfo, VectorFormatInfo
from ...relation import initialize

def CreateFeature(Points, Type = 'Polygon', Projection = 'WGS84'):
    '''创建 Feature!'''
    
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

def CreatMaskDataSetFromFeature(GMAFeature, Resolution = 1):
    
    '''根据输入 Feature 生成掩膜数组！'''
    if isinstance(GMAFeature, Feature) is False:
        raise TypeError('Please enter the gma feature.') 
        
    initialize.CheckGEOPAR(Resolution = Resolution)
        
    Projection = GMAFeature.Projection    
    InSpat = SpatialReference(Projection)._Spat    
    GType = GMAToOGRCode(GMAFeature.GeomType)

    # 创建图层
    Driver = ogr.GetDriverByName('Memory')
    DS = Driver.CreateDataSource('')
    LY = DS.CreateLayer('', srs = InSpat, geom_type = GType)
    
    # 定义要素
    FeatureDefn = ogr.FeatureDefn()
    FeatureDefn.SetGeomType(GType)
    
    # 写入要素    
    FU = ogr.Feature(FeatureDefn)
    FU.SetGeometry(GMAFeature._Geometry)
    LY.CreateFeature(FU)
    

    # 计算 X, Y 分辨率
    XMin, YMin, XMax, Ymax = GMAFeature.Boundary
    SH = Resolution * 0.5
    XLON = int(np.ceil((XMax - XMin + SH) / Resolution))
    YLAT = int(np.ceil((Ymax -SH - YMin) / Resolution))
    
    # 构建仿射变化
    Transform = (XMin, Resolution, 0, Ymax, 0, -Resolution)

    # 创建栅格数据集
    MaskDataSet = gdal.GetDriverByName('MEM').Create('', XLON, YLAT, 1, 1)
    MaskDataSet.SetProjection(Projection)
    MaskDataSet.SetGeoTransform(Transform)   
    
    # 转换
    gdal.RasterizeLayer(MaskDataSet, [1], LY, burn_values = [1]) 
    
    # 获取掩膜数组
    # MaskArray = MaskDataSet.ReadAsArray().astype(np.bool8)
    
    return DataSet(MaskDataSet)


class CreateLayer(VEFORProcessing):
    '''内核崩溃！！！下一步需要重构 Layer 类！'''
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
            
    def Create(self, *Features, Name = '', Projection = 'WGS84', Type = 'Polygon'):
        '''创建图层'''
        
        Features = list(Features)

        for i in range(len(Features) - 1, -1, -1):
            F = Features[i]
            if isinstance(F, Feature) is False:
                Features.remove(F)
                
        if Features:
            Driver = ogr.GetDriverByName(self.Format)
            DS = Driver.CreateDataSource(self.OutFile)
            
            F0 = Features[0]
            InSpat = self._CSpatRef(Projection)
            
            TypeCode = GMAToOGRCode(Type)

            LY = DS.CreateLayer(str(Name), srs = InSpat._Spat, geom_type = TypeCode)
            
            FeatureDefn = ogr.FeatureDefn()
            FeatureDefn.SetGeomType(TypeCode)
            
            for F in Features:
                F = F.Reproject(InSpat.Export())
                # 写入要素    
                FU = ogr.Feature(FeatureDefn)
                FU.SetGeometry(F._Geometry)
                LY.CreateFeature(FU)
        
            return Layer(LY)
        

class CreateDataSet(RAFORProcessing):
    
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
            NoData = GetDefaultNoDataValue(DataType)
        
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
    
