# -*- coding: utf-8 -*-

from osgeo import gdal, ogr
import pandas as pd
import numpy as np
from gma.relation import driver
import os

gdal.UseExceptions()

def Open(InFile, Mode = 0, Methed = 'gma'):
    '''
    简介
    ----------
    打开文件。打开栅格或矢量数据文件。
    
    参数
    ----------
    InFile: str。输入文件路径。

    **可选参数
    ----------
    Mode = int。读取模式，默认为只读（0）。也可为 1（可写模式）。参数设置错误则返回只读模式。
    
    Methed = str。打开方式（gma 或 osgeo）。默认以 gma 定义的方式打开。参数设置错误则以 gma 的方式打开。
    
    返回
    ----------    
    多维数据：返回子数据集列表；其他栅格：返回 RasterOpen。矢量数据：返回 VectorOpen。
    
    '''
    if Mode not in [0, 1]:
        Mode = 0
    
    InFile = str(InFile)
    if Methed.lower() == 'osgeo':
        try:
            return gdal.Open(InFile, Mode)
        except:
            pass
        OGRDS = ogr.Open(InFile, Mode)
        
        if OGRDS is None:
            INFO = '不能以 osgeo 的方式打开文件！请检查：1、文件路径是否正确。2、osgeo 是否支持此类型的数据！'
            raise RuntimeError(INFO) from None
        else:
            return OGRDS

    if os.path.exists(InFile) is False:
        raise RuntimeError(f'输入文件 {InFile} 不存在！') from None
    try:     
        INITDataSet = RasterOpen(InFile, Mode)
        SubDS = INITDataSet._RasterTran.GetSubDatasets()
        
        if SubDS == []:
            return INITDataSet
        else:
            return SubDS
    except:
        pass
    
    try:
        INITDataSet = VectorOpen(InFile, Mode)
        return INITDataSet
    except:
        raise RuntimeError(f'无法读取 {InFile} ！不支持的 栅格/矢量 数据格式！') from None
    
class RasterOpen:
    '''栅格操作。'''
    def __init__(self, RasterPath, Mode = 0):
        RasterPath = str(RasterPath)
        if os.path.exists(RasterPath):
            self._RasterPath = RasterPath
        else:
            raise RuntimeError(f'栅格文件 {RasterPath} 不存在！') from None

        if Mode == 1:
            UpdateFormat = driver.RasterFormatInfo().UpdatableFormats
            try:
                Driver = gdal.Info(self._RasterPath, format='json')['driverShortName']
            except:
                raise RuntimeError(f'无法读取 {RasterPath} ！不支持的栅格数据格式！') from None
                
            if Driver not in UpdateFormat:
                raise RuntimeError(f'栅格驱动格式 {Driver} 不支持更新！') from None
        elif Mode != 0:
            Mode = 0

        try:          
            self._RasterTran = gdal.Open(self._RasterPath, Mode)
        except:
            raise RuntimeError(f'无法读取 {RasterPath} ！不支持的栅格数据格式！') from None

    def GetGDALDataset(self):
        '''【获取 GDALDataset】。转到 gdal.GDALDataset。'''
        if self._RasterTran.GetSubDatasets() != []:
            raise RuntimeError(f'暂不支持具有子数据集的多维数据 ({self._RasterPath})！请先将子数据集分离！') from None

        return self._RasterTran
    
    @property
    def Info(self):
        '''【栅格信息】。类属性，获取栅格信息。'''
        return gdal.Info(self._RasterPath, format = 'json')
    
    @property
    def Metadata(self):
        '''【元数据】。类属性，获取栅格元数据。'''
        return self._RasterTran.GetMetadata_Dict()
    
    def GetBandMetadata(self, Band):
        '''【波段元数据】。类属性，获取某一波段的元数据。'''
        return self.GetBand(Band).GetMetadata_Dict()

    @property
    def Bands(self):
        '''【波段数】。类属性，获取栅格波段数。'''
        return self._RasterTran.RasterCount

    @property
    def Rows(self):
        '''【行数】。类属性，获取栅格行数（Y）。'''
        return self._RasterTran.RasterYSize

    @property
    def Columns(self):
        '''【列数】。类属性，获取栅格列数（X）。'''
        return self._RasterTran.RasterXSize

    @property
    def Projection(self):
        '''【坐标系/投影】。类属性，获取栅格坐标系/投影。'''
        return self._RasterTran.GetProjection()

    @property
    def GeoTransform(self):
        '''【仿射变换】。类属性，获取栅格仿射变换。'''
        return self._RasterTran.GetGeoTransform()

    def ToArray(self, LeftRow = 0, LeftColumn = 0, RowSize = None, ColumnSize = None, BandList = None):
        '''【转为数组】。将栅格数据读取为 Numpy 数组。
        
        **可选参数
        ----------
        LeftRow = int。需要读取数据的起始行。默认（0）为第一行。
        
        LeftColumn = int。需要读取数据的起始列。默认（0）为第一列。
        
        RowSize = int。从起始行开始读取的行数（数据窗口的行宽度）。默认（None）从起始行开始的全部行。
        
        ColumnSize = int。从起始列开始读取的列数（数据窗口的列宽度）。默认（None）从起始列开始的全部列。
        
        BandList = int 或 list。读取数据的波段编号或波段编号列表。默认（None）全部波段（编号从 1 开始）。
        
        返回
        ----------
        类型：array。
        
        '''
        Rows = self.Rows
        Columns = self.Columns

        def TestStart(Start, RC):
            '''初始值测试'''
            try:
                Start = round(Start)
                if Start < 0:
                    raise ValueError(f'起始值 {Start} 必须为非负数！') from None
                else:
                    Start = min([Start, RC])
                    return Start
            except:
                raise ValueError(f'起始值 {Start} 必须为非负数！') from None
                    
        def TestSize(Size, RC):
            '''初始值宽度'''
            try:
                Size = round(Size)
                if Size < 0:
                    raise ValueError(f'宽度({Size}) 必须为非负数！') from None
                else:
                    if Size > RC:
                        Size = RC
                    return Size
            except:
                raise ValueError(f'宽度({Size}) 必须为非负数！') from None            
                          
        LeftRow = TestStart(LeftRow, Rows)
        LeftColumn = TestStart(LeftColumn, Columns)
        if RowSize is None:
            RowSize = Rows - LeftRow
        else:
            RowSize = TestSize(RowSize, Rows)
        if ColumnSize is None:
            ColumnSize = Columns - LeftColumn
        else:
            ColumnSize = TestSize(ColumnSize, Columns)

        ColumnSize = min([ColumnSize, Columns - LeftColumn])
        RowSize = min([RowSize, Rows - LeftRow])        
    
        if BandList is None:
            pass
        else:
            if isinstance(BandList, list) is False:
                BandList = [BandList]
            for BL in BandList:
                if isinstance(BL, int) is False:
                    raise ValueError(f'波段设置 ({BandList}) 必须为正整数或正整数列表！') 
                elif BL < 1:
                    raise ValueError(f'波段设置 ({BandList}) 必须为正整数或正整数列表！')
            Bands = self.RasterTran.RasterCount
            WrongBandList = [B for B in BandList if B > Bands]
            if WrongBandList != []:
                raise ValueError(f'波段设置 {WrongBandList} 超过了最大允许的波段数（{Bands}）！')

        return self._RasterTran.ReadAsArray(xoff = LeftColumn, 
                                            yoff = LeftRow, 
                                            xsize = ColumnSize, 
                                            ysize= RowSize, 
                                            band_list = BandList)
    def GetBand(self, Band):
        '''【获取 Band】。将某一波段转到 gdal.Band。'''   
        try:
            return self._RasterTran.GetRasterBand(Band)
        except:
            raise ValueError(f'波段 {Band} 设置错误！波段数应在 [1, {self._RasterTran.RasterCount}] 之间！') from None
    
    def GetBandToArray(self, Band):
        '''【转换波段为数组】。将某一波段读取为 Numpy 数组。'''
        return self.GetBand(Band).ReadAsArray()

    @property
    def DataType(self):
        '''【数据类型】。类属性，获取栅格数据的数据类型。如果为多波段数据，则取所有波段数据类型的众数。'''
        DataTypeList = [self.GetBand(int(b + 1)).DataType for b in np.arange(self.Bands)]
        DataType = int(np.argmax(np.bincount(DataTypeList)))
        return DataType

    @property
    def NoData(self):
        '''【无效值】。类属性，获取栅格无效值。'''
        NoDataValue = self.GetBand(1).GetNoDataValue()
        return NoDataValue

    @property
    def Driver(self):
        '''【栅格驱动】。获取栅格数据驱动。'''
        Driver = self._RasterTran.GetDriver().ShortName
        return Driver


class VectorOpen:
    
    def __init__(self, VectorPath, Mode = 0):
        VectorPath = str(VectorPath)
        if os.path.exists(VectorPath):
            pass
        else:
            raise RuntimeError(f'矢量文件 {VectorPath} 不存在！') from None  
            
        if Mode != 1:
            Mode = 0
        
        try:      
            self._VectorTran = ogr.Open(VectorPath, Mode)
        except:
            raise RuntimeError(f'无法读取 {VectorPath} ！不支持的矢量数据格式!') from None
        
        if self._VectorTran is None:
            if Mode == 1: 
                VDS = ogr.Open(VectorPath)
                if VDS is not None:
                    Driver = VDS.GetDriver().GetName()
                    raise RuntimeError(f'矢量驱动格式 {Driver} 不支持更新！') from None
                else:
                    raise RuntimeError(f'无法读取 {VectorPath} ！不支持的矢量数据格式!') from None
            else:
                raise RuntimeError(f'无法读取 {VectorPath} ！不支持的矢量数据格式!') from None

    @property
    def Metadata(self):
        '''【元数据】。类属性，获取矢量数据的元数据。'''
        return self._VectorTran.GetMetadata_Dict()
            
    @property
    def Driver(self):
        '''【矢量驱动】。类属性，获取矢量数据驱动。'''
        return self._VectorTran.GetDriver().GetName()
    
    @property
    def LayerCount(self):
        '''【图层数】。类属性，获取矢量数据的图层数量。'''
        return self._VectorTran.GetLayerCount()
    
    @property
    def LayerNames(self):
        '''【图层名】。类属性，获取矢量数据每个图层的名称。''' 
        LayerCount = self._VectorTran.GetLayerCount()
        LayersName = [self._VectorTran.GetLayer(i).GetName() for i in range(LayerCount)]
        return LayersName
    
    def GetLayer(self, ID):
        '''【打开图层】。打开某一图层。'''
        return Layer(self._VectorTran, ID)  
    
    def GetOGRDataSource(self):
        '''【获取 DataSource】。转到 ogr.DataSource。'''
        return self._VectorTran
        
class Layer:
    
    def __init__(self, VectorTran, ID):
        try:
            self._Layer = VectorTran.GetLayer(ID)
        except:
            raise RuntimeError(f'无法读取 {ID} 图层！') from None
        
        if self._Layer is None:
            raise RuntimeError(f'无法读取 {ID} 图层！图层为空！')
            
    @property
    def Metadata(self):
        '''【元数据】。类属性，获取图层的元数据。'''
        return self._Layer.GetMetadata_Dict()
    
    
    @property
    def GeomType(self):
        '''【几何类型】。类属性，获取图层的几何类型。'''
        GT = self._Layer.GetGeomType()
        return ogr.GeometryTypeToName(GT)
        
    @property
    def FeatureCount(self):
        '''【要素数】。类属性，获取图层要素的数量。'''
        FutureCount = self._Layer.GetFeatureCount()
        return FutureCount 
    
    @property
    def Projection(self):
        '''【坐标系/投影】。类属性，获取图层坐标系/投影。'''
        Project = self._Layer.GetSpatialRef()
        if Project is None:
            return ''
        else:
            return Project.ExportToWkt()
    
    @property
    def Boundary(self):
        '''【四至边界】。类属性，获取图层的左、右、下、上边界。'''
        Boundary = self._Layer.GetExtent()
        return Boundary
    
    def _GetFirstFeature(self):
        '''获取第一个图层和对应的 ID'''
        FU = self._Layer.GetFeature(0)
        FFID = 0
        if FU is None:
            FU = self.Layer.GetFeature(1)
            FFID = 1
        return FU, FFID
    
    @property
    def FieldsInfo(self):
        '''【字段信息】。类属性，获取属性表字段信息。'''
        FU = self._GetFirstFeature()[0]
        FI = pd.DataFrame()

        for f in range(FU.GetFieldCount()):
            FDR = FU.GetFieldDefnRef(f)
            FI.loc[f, 'Field Name'] = FDR.GetName()
            FI.loc[f, 'Data Type'] = FDR.GetTypeName()
            FI.loc[f, 'Precision'] = FDR.GetPrecision()
            FI.loc[f, 'Width'] = FDR.GetWidth()    
            
        FI = FI.astype(dict(zip(FI.columns, ['object', 'object', 'int64', 'int64'])))

        return FI
    
    def GetAttributeTable(self):
        '''【获取属性表】。获取图层属性表。'''
        FutureCount =self._Layer.GetFeatureCount()
        AT = pd.DataFrame()
        FU, FFID = self._GetFirstFeature()
        FieldNames = FU.keys()

        AT.at[0, FieldNames] = FU.items().values()
        for F in range(1 + FFID, FutureCount + FFID):
            FU = self._Layer.GetFeature(F)
            AT.at[F - FFID, FieldNames] = FU.items().values()

        FeildTypes = [_ToDFType(FU.GetFieldType(i)) for i in FieldNames] 
        AT = AT.astype(dict(zip(FieldNames, FeildTypes)))
        return AT
    
    def GetFuture(self, FID):
        '''【获取要素】。获取某一要素。'''
        return Future(self._Layer, FID)    
    
    
class Future:
    
    def __init__(self, Layer, FID):
        try:
            self._Future = Layer.GetFeature(FID)
            self._Geometry = self._Future.GetGeometryRef()
            
        except:
            raise RuntimeError(f'无法读取 {FID} 要素！') from None
        
        if self._Future is None:
            raise RuntimeError(f'无法读取 {FID} 图层！图层为空！')
    
    @property
    def GeometryCount(self):
        '''【几何数量】。类属性，获取构成要素几何的数量。'''
        return self._Geometry.GetGeometryCount()
                  
    @property
    def Area(self):
        '''【面积】。类属性，获取要素（当前坐标系单位）的面积。'''
        if self.GeometryCount == 0:
            A = self._Geometry.Area()
        elif self.GeometryCount == 1:
            A = self._Geometry.Boundary().Area()
        else: 
            A = sum([self._Geometry.GetGeometryRef(i).Area()
                     for i in range(self.GeometryCount)])       
        return A
    
    @property
    def Length(self):
        '''【长度】。类属性，获取要素（当前坐标系单位）的长度。'''
        if self.GeometryCount == 0:
            L = self._Geometry.Length()
        elif self.GeometryCount == 1:
            L = self._Geometry.Boundary().Length()
        else:
            L = sum([self._Geometry.GetGeometryRef(i).Boundary().Length()
                     for i in range(self.GeometryCount)])      
        return L
    
    @property
    def Points(self):
        '''【折点坐标】。类属性，获取组成要素所有折点的坐标。'''
        if self.GeometryCount == 0:
            P = self._Geometry.GetPoints() 
        elif self.GeometryCount == 1:
            P = [self._Geometry.Boundary().GetPoints()]
        else:          
            P = [self._Geometry.GetGeometryRef(i).Boundary().GetPoints()
                 for i in range(self.GeometryCount)]
            
        return P
    
    @property
    def Fields(self):
        '''【字段】。类属性，获取要素的属性表字段。'''
        return self._Future.items()
     

def _ToDFType(DataType):
    
    if DataType in ['Int',0]:
        DT = 'Int32'
    elif DataType in ['Int64', 12]:
        DT = 'Int64'
    elif DataType in ['DateTime', 11]: 
        DT = 'datetime64[ns]'
    elif DataType in ['Real', 2]: 
        DT = 'float64'
    elif DataType in [3, 7, 13]:
        DT = 'category'
    else:
        DT = 'object'
        
    return DT