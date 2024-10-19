# -*- coding: utf-8 -*-

from .utils import RasterTool

class BasicProMulti(RasterTool):
    
    def __init__(self, Inputs, Output = None, Format = 'GTiff'):
     
        super().__init__(Inputs, Output = Output, Format = Format)

    def BandSynthesis(self):
        '''
        波段合成。将单波段文件合成多波段文件。
        '''

        VRTXML = self.GMABuildVRT(self._base_dataset, '', 
                                  separate = True, bandList = [1])

        self.GMATranslate(VRTXML, self.Output, 
                          format = self.Format, 
                          creationOptions = self.RCOptions)
        
    def Mosaic(self, InNoData = None, OutNoData = None):
        '''
        【栅格镶嵌】。将多个栅格数据集合并到一个新的栅格数据集中。
        '''

        InNoData, OutNoData = self._get_nodata_(InNoData, OutNoData)
    
        self.GMAWarp(self._base_dataset, self.Output, 
                     format = self.Format,
                     srcNodata = InNoData,
                     dstNodata = OutNoData,
                     creationOptions = self.RCOptions)    


    def Deformation(self, CutLineFile = None, ResampleMethod = 'Nearest', 
                    Resolution = None, OutProjection = None, 
                    InNoData = None, OutNoData = None):
    
        '''
        【流程化处理】。完成镶嵌-裁剪-重采样-重投影-格式转换等其中一个或多个功能。
        '''
        
        OutProj = (self.GMASpatRef(OutProjection).Export() if OutProjection is 
                   not None else None)
        
        ResolutionX, ResolutionY = self.GMAGetXYRes(Resolution)
        
        if CutLineFile is None:
            Auto = False
        else:
            Auto = True
        InNoData, OutNoData = self._get_nodata_(InNoData, OutNoData, Auto)
        
        self.GMAWarp(self._base_dataset, self.Output,
                     format = self.Format,
                     cutlineDSName = CutLineFile,
                     cropToCutline = True,
                     srcNodata = InNoData,
                     dstNodata = OutNoData,
                     dstSRS = OutProj,
                     xRes = ResolutionX,
                     yRes = ResolutionY,
                     resampleAlg = ResampleMethod,
                     creationOptions = self.RCOptions)

class BasicProSingle(RasterTool):
    
    def __init__(self, Inputs, Output = None, Format = 'GTiff'):

        if isinstance(Inputs, str):
            Inputs = [Inputs]      

        super().__init__(*Inputs, Output = Output, Format = Format)
        self._check_single_dataset_()

    def Clip(self, CutLineFile, CropToCutline = True, InNoData = None, OutNoData = None):
        '''
        按矢量裁剪栅格。
        '''

        InNoData, OutNoData = self._get_nodata_(InNoData, OutNoData, Auto = True)
        
        self.GMAWarp(self._base_dataset, self.Output,
                     format = self.Format,
                     cutlineDSName = CutLineFile,
                     srcNodata = InNoData,
                     dstNodata = OutNoData,
                     creationOptions = self.RCOptions,
                     cropToCutline = CropToCutline)
    
    def ToOtherFormat(self):
        '''
        格式转换。将一种栅格数据集转换为其他格式。
        '''

        self.GMAWarp(self._base_dataset, self.Output,
                     format = self.Format,
                     creationOptions = self.RCOptions)
        

    def Resample(self, Resolution, Method = 'Nearest', InNoData = None, OutNoData = None):
        '''
        【重采样】。更改栅格数据的空间分辨率。
        '''

        ResolutionX, ResolutionY = self.GMAGetXYRes(Resolution)
        InNoData, OutNoData = self._get_nodata_(InNoData, OutNoData)
        
        self.GMAWarp(self._base_dataset, self.Output,
                     format = self.Format,
                     creationOptions = self.RCOptions,
                     xRes = ResolutionX, 
                     yRes = ResolutionY, 
                     srcNodata = InNoData,
                     dstNodata = OutNoData,
                     resampleAlg = Method
                     )
          
    def Reproject(self, OutProjection, InNoData = None, OutNoData = None):
        '''
        【重投影】。将空间数据从一种坐标系投影到另一种坐标系。
        '''

        OutSpatRef = self.GMASpatRef(OutProjection)
        OutProj = OutSpatRef.Export()

        InNoData, OutNoData = self._get_nodata_(InNoData, OutNoData)
         
        self.GMAWarp(self._base_dataset, self.Output,
                     dstSRS = OutProj,
                     format = self.Format,
                     creationOptions = self.RCOptions,
                     srcNodata = InNoData,
                     dstNodata = OutNoData,
                     )        
        
 
    def OrthophotoCorrection(self, DEM = None, ResampleMethod = 'Nearest'):
        '''
        【正射校正】。根据有理多项式系数（RPC）对影像进行正射校正。
        '''

        if DEM is None:
            TFO = ''
        elif isinstance(DEM, str):
            TFO = [r'RPC_DEM=%s' % DEM]
        else:
            DEM = self.ValueType(DEM, 'real')
            TFO = ['RPC_HEIGHT=%s' % DEM]
        
        Info = str(self.GMADataSets[0].Metadata).lower()
        
        if 'rpc ' in Info or "'rpc'" in Info:
            pass
        else:
            raise ValueError('RPC (Rational Polynomial Coefficients) metadata for the input raster not found!'+
                             'The input raster must have an internal RPC or an external .rpb or _RPC.txt file describing the RPC in the same path.') 
        
        InNoData, OutNoData = self._get_nodata_(None, None, Auto = True)
        
        self.GMAWarp(self._base_dataset, self.Output,
                     format = self.Format,
                     rpc = True,
                     transformerOptions = TFO,
                     resampleAlg = ResampleMethod,
                     creationOptions = self.RCOptions,
                     srcNodata = InNoData,
                     dstNodata = OutNoData,
                     ) 

        
    def ChangeDataType(self, DataType):
        '''
        【数据类型转换】。转换栅格数据的数据类型。
        '''

        GDALCode = self.GMADTToGDALCode(DataType)
        
        self.GMAWarp(self._base_dataset, self.Output,
                     format = self.Format,
                     creationOptions = self.RCOptions,
                     outputType = GDALCode,
                     )         

    def GenerateOVR(self, Force = False, MINSize = 10, ResampleMethod = 'Nearest', BlockSize = 128):
        '''
        【构建栅格金字塔】。为 GTiff 文件构造 .ovr 栅格金字塔，或为其他类型的栅格数据强制构造 .ovr 金字塔 。
        '''
        
        if self.GMADataSets[0].Driver == 'GTiff' or Force == True:
            
            Input = self._gdal.MajorObject_GetDescription(self.GMADataSets[0]._dataset)

            OVRFile = Input + '.ovr'  
            
            if self.os.path.exists(OVRFile):
                self.os.remove(OVRFile)
    
            if self.os.path.getsize(Input) / 1024 ** 2 < MINSize:
                return

            if self.GMADataSets[0].DataType in ['Float32', 'Float64', 'CFloat32', 'CFloat64']:
                PREDICTOR = '3'
            else:
                PREDICTOR = '2'
            
            Compress = 'DEFLATE'

            self._gdal.SetConfigOption('COMPRESS_OVERVIEW', Compress)
            self._gdal.SetConfigOption('TIFF_USE_OVR', 'True')
            self._gdal.SetConfigOption('PREDICTOR_OVERVIEW', PREDICTOR)
    
            Rows = self.GMADataSets[0].Rows
            Columns = self.GMADataSets[0].Columns
    
            MIN = min(Rows, Columns)
            MAX = max(Rows, Columns)
    
            Level = int(self.np.log2(MIN / BlockSize)  + (MAX // MIN) // 5)
    
            OverviewList = [int(2 ** i) for i in range(1, Level + 1)]
            
            OVRDriver = self.GMAGetRAFormat('GTiff')
            
            self._gdal.Dataset_BuildOverviews(self.GMADataSets[0]._dataset,
                                              resampling = ResampleMethod,
                                              options = OVRDriver.RCOptions,
                                              overviewlist = OverviewList,
                                              callback = self.env.CallBack)
    
    def AddColorTable(self, TemplateFile = None, ColorTable = None):
        '''
        【添加色彩映射表】。为栅格数据添加色彩映射。
        '''
        Band = 1 
        BaseTable = self.GMADataSets[0].GetColorTable(Band)

        # 读取模板数据的色彩映射表
        if TemplateFile is not None:
            TemplateDataSet = self.GMAOpen(TemplateFile)
            TFTable = TemplateDataSet.GetColorTable(Band)
            for k, v in TFTable.items():
                BaseTable[k] = v
  
        # 更新色彩映射表
        if ColorTable is not None:
            if isinstance(ColorTable, dict):
                for k, v in ColorTable.items():
                    k = self.ValueType(k, 'int')
                    ColorVUInt8 = self.np.clip([self.ValueType(c, 'int') for c in v],
                                               0, 255)
                    if len(ColorVUInt8) not in [3, 4]:
                        raise TypeError(f"The color configuration {v} must be "
                                        "(R, G, B) or (R, G, B, A)!")  
                    BaseTable[k] = v
            else:
                raise TypeError("The color table must be a dict: "
                                "{value: color(R, G, B, A)}!")
           
        if BaseTable:
            CTable = self.GMABaseColorTable()
            for k, v in BaseTable.items():
                CTable.SetColorEntry(k, tuple(v))
            
            BandShaw = self._gdal.Dataset_GetRasterBand(self.GMADataSets[0]._dataset, 
                                                        Band)
            
            self._gdal.Band_SetColorTable(BandShaw, CTable)
            self._gdal.Band_SetRasterColorInterpretation(BandShaw, 2)
            
            self._gdal.Band_FlushCache(BandShaw)
        self._gdal.Dataset_FlushCache(self.GMADataSets[0]._dataset)    
            
