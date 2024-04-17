# -*- coding: utf-8 -*-

from ..core.iplib import gdal, np#, ogr
from ..core import dtype, check
from ..core.check import IterOBJ, DirPath
# from ..dataio.veds import Layer
from ..dataio.rads import DataSet
# from ..spat.spatref import SpatialReference
from .utils import VectorPro, VeToRaPro # , CallBack, CallBackData

class ExtToVector(VectorPro):
    
    def __init__(self, Input, Output, Format):
        '''矢量处理'''
        super().__init__([Input], Output, Format)
        self.GMALayer = self.InVectorInfo.loc[0, 'Layer']

        self.EXT = self.FormatPro.Extension
        
    def _CheckLayerField(self, FieldName):
        '''核对图层属性表与设置的属性表'''
        self.Output = DirPath(self.Output)
        if FieldName is None:
            return
        FieldInfo = self.GMALayer.FieldsInfo
        FieldName = IterOBJ(FieldName)
        
        if set(FieldName).issubset(set(FieldInfo['Field Name'])):
            pass
        else:
            NotFinds = set(FieldName) - set(FieldInfo['Field Name'])
            raise ValueError(f'Field name "{list(NotFinds)}" does not exist!')
        
        return FieldName
                    
    def SplitFeature(self, FieldName = None, Connector = ''):
        '''将矢量文件中的每个要素【拆分】为单个矢量文件。'''
        FieldName = self._CheckLayerField(FieldName)
        Connector = str(Connector)
        for i in range(self.GMALayer.FeatureCount):
            GMAFeature = self.GMALayer.GetFeature(i)
            Fields = GMAFeature.Fields
            if FieldName is not None:
                AddFields = [Fields[s] for s in FieldName if s in Fields]
                AddName = Connector.join(AddFields)
            else:
                AddName = i

            OutName = f'{self.Output}/{AddName}{self.EXT}' 

            GMAFeatureToLayer = GMAFeature.ToLayer()
            GMAFeatureToLayer.SaveAs(OutName, self.Format)

class ExtToRaster(VeToRaPro):
    
    def __init__(self, Input, Output, Format):
        '''矢量处理'''
        super().__init__(Input, Output, Format)
        self.GMALayer = self.DataSource.GetLayer(0)
        self.OGRLayer = self.GMALayer._GDALDataSet.GetLayer(0)
        self.Projection = self.GMALayer.Projection
        self.Boundary = self.GMALayer.Boundary
            
    def ToRaster(self, Resolution = 1, Boundary = None, Attribute = None, NoData = None):
        '''矢量【转栅格】。'''
        
        Resolution = check.ValueType(Resolution, 'preal') 

        # 2. 创建数据集
        # 2.1 计算 X, Y 分辨率
        if Boundary is None:
            XMin, YMin, XMax, Ymax = self.Boundary
        else:
            XMin, YMin, XMax, Ymax = check.INITBoundary(Boundary)
            
        SH = Resolution * 0.5
        XLON = int(np.ceil((XMax - XMin + SH) / Resolution))
        YLAT = int(np.ceil((Ymax -SH - YMin) / Resolution))
        
        # 2.2 构建仿射变化
        Transform = (XMin, Resolution, 0, Ymax, 0, -Resolution)
        
        FieldsInfo = self.GMALayer.FieldsInfo
        # 2.3 构建转换参数
        if Attribute is None:
            Options = {'burn_values': [1]}
            GMADT = 'Byte'
            GDALDTCode = 1
        elif Attribute in FieldsInfo['Field Name'].values:
            OGRFDT = FieldsInfo.loc[FieldsInfo['Field Name'] == Attribute, 'Data Type'].to_list()[0]
            GDALDTCode = dtype.OGRFieldDTToGDALCode(OGRFDT)
            if GDALDTCode == 0:
                raise TypeError(f'Unsupported attribute data type {OGRFDT}!') 
            GMADT = dtype.GDALCodeToGMA(GDALDTCode)
            Options = {'options': [f'ATTRIBUTE={Attribute}']}  
        else:
            raise TypeError(f'Attribute name "{Attribute}" does not exist, please choose one from {list(FieldsInfo["Field Name"])}!') 
            
        if NoData is None:   
            NoData = dtype.GetDefaultNoDataValue(GMADT)
        else:
            NoData = check.ValueType(NoData, 'real')
        
        # 2.4 创建栅格数据集
        GDALDataSet = gdal.GetDriverByName(self.Format).Create(self.Output, XLON, YLAT, 1, GDALDTCode,
                                                               options = self.RCOptions)
        GDALDataSet.SetProjection(self.Projection)
        GDALDataSet.SetGeoTransform(Transform) 
        GDALDataSet.GetRasterBand(1).SetNoDataValue(NoData)
        
        # 3. 转换
        gdal.RasterizeLayer(GDALDataSet, [1], self.OGRLayer, **Options) 
        
        GDALDataSet.FlushCache()
        