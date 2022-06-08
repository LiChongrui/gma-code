# -*- coding: utf-8 -*-

import os

from osgeo import gdal, ogr
import numpy as np
from gma.relation import key
from gma import config
from gma.algorithm import dataio 

gdal.SetConfigOption('GTIFF_VIRTUAL_MEM_IO', 'IF_ENOUGH_RAM')
gdal.UseExceptions()

class FORProcessing:
    
    def __init__(self, Format):
        
        '''驱动和输入参数检查'''
        self.Format = str(Format)
        CFormat = config.VectorFormatInfo().TransformableFormats
        if self.Format not in CFormat:
            CreateFS = ', '.join(list(config.VectorFormatInfo().CreatableFormats))
            CopyFS = ', '.join(list(config.VectorFormatInfo().CopyableFormats))
            raise TypeError(f'不支持生成 {Format} 格式的文件！\n（支持创建的格式：{CreateFS}；\n支持复制的格式：{CopyFS}）')
        self._FormatSet = config.GetVectorFormat(Format)
        self.VLCOptions = key.GenVLCOptions(Format) 

    def _DeterminePAR(self, DataSet, **kwargs):
        '''检查图层和属性表字段数据类型！'''
        ###### 图层检查
        DSLYs = DataSet.LayerCount
        if DSLYs > 1 and config.GetVectorFormat('netCDF').MultiLayer != 'Yes':
            raise TypeError(f'输出驱动格式 {self.Format} 不支持多图层。输入图层数：{DSLYs}。')
            
        ###### 检查数据类型
        FSCDataType = self._FormatSet.CreationFieldDataType
        SupportedFDT = list(sum(FSCDataType.items(), ()))
        for LYs in range(DSLYs):
            LY = DataSet.GetLayer(LYs)
            SetedDT = list(LY.FieldDataTypes.values())
            if SetedDT == []:
                continue
            if set(SetedDT) & set(SupportedFDT) != set(SetedDT):
                raise TypeError(f'图层 {LYs} 不支持 {set(SetedDT) - set(SupportedFDT)} 类型的属性表!')
                
    def _OpenFs(self, InFiles, AllHavePROJ = False):
        '''打开并检查文件列表'''
        if isinstance(InFiles, list) is False:
            TP = 1
            InFiles = [InFiles]
        else:
            TP = 0
            
        Projection = []
        OGRDS = []
        LYs = 0
        for InFile in InFiles:
            DataSet = dataio.VectorOpen(InFile)
            P = [DataSet.GetLayer(LY).Projection for LY in range(DataSet.LayerCount)]
            if '' in P:
                P.remove('')
            Projection.append(P)
            LYs = LYs + DataSet.LayerCount
            OGRDS.append(DataSet.GetOGRDataSource())
        Projection = sum(Projection, [])
        
        if AllHavePROJ == False:
            Include = [0, LYs]
            Info = '全含或全不含'
        else:
            Include = [LYs]
            Info = '全含'
            
        if len(Projection) not in Include:
            raise TypeError(f'输入矢量的图层必须{Info}坐标系 ！')
        if TP == 1:
            OGRDS = OGRDS[0]
        
        return OGRDS

class VEProcessing(FORProcessing):
    
    def __init__(self, Format):
        '''矢量处理'''
        FORProcessing.__init__(self, Format)  
        
    def _LayerField(Layer, OutNameField):
        '''核对图层属性表与设置的属性表'''
        if OutNameField is None:
            return
        elif isinstance(OutNameField, list) is False:
            OutNameField = [OutNameField]
        if isinstance(Layer, ogr.Layer) is False:
            raise TypeError('输入图层错误！')
            
        try:
            FNames = Layer.GetFeature(0).keys()
        except:
            FNames = Layer.GetFeature(1).keys()
            
        DHFeild = [FN for FN in OutNameField if FN not in FNames]
        if DHFeild != []:
            raise ValueError(f'输入图层不含 {", ".join(DHFeild)} 字段！')

    def Split(self, InFile, OutPath, OutNameField = None, Separator = None):
        '''将矢量文件中的每个要素【拆分】为单个矢量文件。'''
        EXT = self._FormatSet.Extension
        
        OGRDataSets = VEProcessing._OpenFs(self, InFile)
        
        def _LayerPRS(Layer):
            '''处理每个图层'''
            global LYName, Spat, VectorType, FieldCount, LayerDefn
            
            Spat = Layer.GetSpatialRef()
            VectorType = Layer.GetGeomType()
            LayerDefn = Layer.GetLayerDefn()
            FieldCount = LayerDefn.GetFieldCount()
            
            Feature = Layer.GetNextFeature()
            
            if OGRDataSets.GetLayerCount() > 1:
                LYName = Layer.GetName() + "_"
            else:
                LYName = ''
            while Feature:
                if Feature is None:
                    pass
                else:
                    _SplitFeature(Feature)
                Feature = Layer.GetNextFeature()
            
        
        def _SplitFeature(Feature):
            '''生成拆分的要素'''
            if OutNameField is None:
                Fid = Feature.GetFID()
                OutName, OutLayerName = f"{LYName}{str(Fid)}", str(Fid)
            else:
                if isinstance(OutNameField, list):
                    OutLayerName = Feature.GetFieldAsString(OutNameField[0])
                    OutName = ''
                    for Name in OutNameField:
                        if OutName != '' and Separator is not None:
                            OutName = OutName + str(Separator)
                        OutName = OutName + Feature.GetFieldAsString(Name)
                else:
                    OutLayerName = Feature.GetFieldAsString(OutNameField)
                    OutName = LYName + OutLayerName

            OutFilePath = f"{OutPath}\\{OutName}{EXT}"
            while os.path.exists(OutFilePath):
                OutFilePath = OutFilePath.replace(EXT, "_1" + EXT)

            OutData = ogr.GetDriverByName(self.Format).CreateDataSource(OutFilePath)
            LCOptions = key.GenVLCOptions(self.Format)
            OutLayer = OutData.CreateLayer(OutLayerName, srs = Spat, geom_type = VectorType,
                                           options = LCOptions)

            for FieldIndex in range(FieldCount):

                FieldDefn = LayerDefn.GetFieldDefn(FieldIndex)
                OutLayer.CreateField(FieldDefn)

            OutLayer.CreateFeature(Feature)
            
        for L in range(OGRDataSets.GetLayerCount()):
            Layer = OGRDataSets.GetLayer(L)
            VEProcessing._LayerField(Layer, OutNameField)
            _LayerPRS(Layer)


Open = dataio.VectorOpen

def Check(InFile):
    '''【检查】文件每个要素的有效性。'''
    VDataset = Open(InFile).GetOGRDataSource()
    Invalid = {}
    InvalidFeatureCount = 0

    LayerCount = VDataset.GetLayerCount()
    for LNumber in range(LayerCount):

        Layer = VDataset.GetLayerByIndex(LNumber)
        InvalidFID = []

        Feature = Layer.GetNextFeature()
        while Feature is not None:
            FGeometry = Feature.GetGeometryRef()
            if not ogr.Geometry.IsValid(FGeometry):
                InvalidFID.append(Feature.GetFID())

            Feature = Layer.GetNextFeature()

        Invalid.update({Layer.GetName(): InvalidFID})
        InvalidFeatureCount = InvalidFeatureCount + len(InvalidFID)

    if not InvalidFID:
        return 'Pass'
    else:
        Result = {'Invalid number': InvalidFeatureCount, 'Invalid layer&FID': Invalid}
        return Result

def ToRaster(InFile, OutFile, Resolution, Attribute = None, OutNoData = None, OutFormat = 'GTiff'):
    '''
    简介
    ----------
    矢量【转栅格】。

    参数
    ----------
    InFile: str。输入矢量文件路径。

    OutFile: str。输出栅格文件路径。

    **可选参数
    ----------
    Attribute = int。进行转换的矢量数据的字段。如果未设置（None），则生成由 0 和 1 组成的栅格。0 是 nodata 值。

    OutNoData = float。输出栅格的值无效。默认不设置（None）无效值。如果 Attribute 不为 None 且 OutNoData 未设置，则 OutNoData 修改为无穷大（inf）。

    OutFormat = str。输出文件格式，默认为 'GTiff'。其他格式详见 gma.rasp.ToOtherFormat 函数。

    '''
    
    InDataSet = Open(InFile)
    LY = InDataSet.GetLayer(0)
    
    if Attribute is None:
        outputType = 1
        burnValues = 1
        OutNoData = 0
    elif Attribute not in LY.FieldNames:
        raise ValueError(f'输入矢量的字段中不含有设置的字段 {Attribute} ！')
    else:
        FieldDType = LY.FieldDataTypes[Attribute]
        TypeCOM = {0:4,2:6,12:5}
        if FieldDType in TypeCOM.keys():
            outputType = TypeCOM[FieldDType]
        else:
            outputType = 0
        
        if OutNoData == None:
            OutNoData = np.inf
            
        burnValues = None
        
    RCOptions = key.GenRCOptions(OutFormat)

    Options = gdal.RasterizeOptions(format = OutFormat,
                                    outputType = outputType,
                                    xRes = Resolution,
                                    yRes = Resolution,
                                    creationOptions = RCOptions,
                                    attribute = Attribute,
                                    noData = OutNoData,
                                    burnValues = burnValues)
    
    gdal.Rasterize(OutFile, InFile, options = Options)

def Reproject(InFile, OutFile, Projection, OutFormat = 'ESRI Shapefile'):
    '''矢量【重投影】'''
    Open(InFile)
    LCOptions = key.GenVLCOptions(OutFormat)

    Options = gdal.VectorTranslateOptions(format = OutFormat,
                                          dstSRS = Projection,
                                          layerCreationOptions = LCOptions)

    gdal.VectorTranslate(OutFile, InFile, options = Options)

class VectorGEOProcessing:
    '''一些矢量处理'''
    def __init__(self, InFile, MethodFile, OutFile, OutFormat):
        self.InFile = InFile
        self.MethodFile = MethodFile
        self.OutFile = OutFile
        self.OutFormat = OutFormat

        gdal.PopErrorHandler()

    def GetLayers(self):
        self.InDataSet = Open(self.InFile).GetOGRDataSource()
        self.InLayer = self.InDataSet.GetLayer()
        InLayerName = self.InLayer.GetName()

        Proj = self.InLayer.GetSpatialRef()
        GeoType = self.InLayer.GetGeomType()

        self.MethodDataSet = ogr.Open(self.MethodFile)
        self.MethodLayer = self.MethodDataSet.GetLayer()

        self.oDS = ogr.GetDriverByName(self.OutFormat).CreateDataSource(self.OutFile)
        LCOptions = key.GenVLCOptions(self.OutFormat)

        self.oLayer = self.oDS.CreateLayer(InLayerName, srs = Proj,
                                           geom_type = GeoType, options = LCOptions)

    def Clip(self):
        VectorGEOProcessing.GetLayers(self)
        ogr.Layer.Clip(self.InLayer, self.MethodLayer, self.oLayer,
                       options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES'],
                       callback = gdal.TermProgress_nocb)

    def Erase(self):
        VectorGEOProcessing.GetLayers(self)
        ogr.Layer.Erase(self.InLayer, self.MethodLayer, self.oLayer,
                        options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES'],
                        callback = gdal.TermProgress_nocb)

    def Intersection(self):
        VectorGEOProcessing.GetLayers(self)
        ogr.Layer.Intersection(self.InLayer, self.MethodLayer, self.oLayer,
                               options = ['SKIP_FAILURES=YES','PROMOTE_TO_MULTI=YES',
                                          'INPUT_PREFIX=L1_','METHOD_PREFIX=L2_'],
                               callback = gdal.TermProgress_nocb)

    def Union(self):
        VectorGEOProcessing.GetLayers(self)
        ogr.Layer.Union(self.InLayer, self.MethodLayer, self.oLayer,
                        options = ['SKIP_FAILURES=YES','PROMOTE_TO_MULTI=YES',
                                   'INPUT_PREFIX=L1_','METHOD_PREFIX=L2_'],
                        callback = gdal.TermProgress_nocb)

    def Update(self):
        VectorGEOProcessing.GetLayers(self)
        ogr.Layer.Update(self.InLayer, self.MethodLayer, self.oLayer,
                         options = ['SKIP_FAILURES=YES','PROMOTE_TO_MULTI=YES'],
                         callback = gdal.TermProgress_nocb)

    def SymDifference(self):
        VectorGEOProcessing.GetLayers(self)
        ogr.Layer.SymDifference(self.InLayer, self.MethodLayer, self.oLayer,
                         options = ['SKIP_FAILURES=YES','PROMOTE_TO_MULTI=YES'],
                         callback = gdal.TermProgress_nocb)

def ToOtherFormat(InFile, OutFile, OutFormat = 'ESRI Shapefile'):
    '''矢量【格式转换】。'''
    Open(InFile)
    LCOptions = key.GenVLCOptions(OutFormat)

    Options = gdal.VectorTranslateOptions(format = OutFormat,
                                          layerCreationOptions = LCOptions)

    gdal.VectorTranslate(OutFile, InFile, options = Options)
     
class GeometricProcessing:
    '''几何要素处理'''
    def __init__(self, InFile, OutFile = None, OnlyHeal = False, Tolerance = 0):
        self.DS = Open(InFile, 1).GetOGRDataSource()
        if OutFile is not None:
            Drive = self.DS.GetDriver()
            self.DS = Drive.CopyDataSource(self.DS, OutFile)
        self.Tolerance = Tolerance
        self.LCount = self.DS.GetLayerCount()
        self.OnlyHeal = OnlyHeal
                    
    def _SimplifyFeature(self, F):
        '''简化几何的基础方法'''
        FU = self.LY.GetFeature(F)
        NN = FU.GetGeometryRef()
        # 删除空面
        if NN is None:
            self.LY.DeleteFeature(F)  
            return 
        
        if self.CM is not None:
            if getattr(NN, self.CM)() < 1e-8:
                self.LY.DeleteFeature(F)
            return
        
        if self.OnlyHeal is True and NN.IsValid() is True:
            return
         
        NNValid = NN.Simplify(self.Tolerance)
        
        FU.SetGeometry(NNValid)
        self.LY.SetFeature(FU)
                           
    def Simplify(self):
        '''简化几何'''
        # 可能涉及到删除要素，为保持未简化要素 ID 不变，故采用倒序。
        for F in np.arange(self.FCount, 0, -1) - 1:
            GeometricProcessing._SimplifyFeature(self, F)
    
    ## 主过程（以后其他矢量操作函数都可以通过主过程调用）  
    def Processing(self, PROMethod = 'Simplify'):
        '''图层处理'''
        for L in range(self.LCount):
            self.LY = self.DS.GetLayer(L)
            
            LYType = self.LY.GetGeomType()
            if LYType in [3, 6]:
                self.CM = 'GetArea'
            elif LYType in [2, 4, 101]:
                self.CM = 'Length'
            else:
                self.CM = None
 
            self.FCount = self.LY.GetFeatureCount()
            getattr(GeometricProcessing, PROMethod)(self)    
        self.DS.FlushCache() 
    

