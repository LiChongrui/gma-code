# -*- coding: utf-8 -*-

from ..core.iplib import gdal, ET
from .utils import RasterPro, CallBack, CallBackData
from ..dataio.rads import DataSet
from . import tools

class FusionPro(RasterPro):
    '''
    【影像融合】。
    '''

    def __init__(self, InPanchromatic, InMultispectral, Output, OutFormat = 'GTiff'):
        # 检查路径和格式
        super().__init__([InPanchromatic, InMultispectral], Output, OutFormat)
        
        self.InPanchromatic = self.DataSetsInfo.loc[0, 'GDALDataset']
        
        self.GDALMultiDs = self.DataSetsInfo.loc[1, 'GDALDataset']


    def Pansharpen(self, ResampleMethod = None, SpatAdjust = None, Bands = None,
                   NumThreads = None, BitDepth = None, InNoData = None):
        '''
        【Pansharp】融合。
        '''
        if ResampleMethod is not None:
            ResampleMethod = tools.GetResampleMethod(ResampleMethod)

        AllBandsNumbers = self.GDALMultiDs.RasterCount
        
        if Bands is not None:
            IBands = list(set(Bands) - set(range(1, AllBandsNumbers + 1)))
            if IBands != []:
                raise TypeError(f'The band value of the multispectral data setting {IBands} exceeds the maximum value'+
                                f' of the input multispectral data {AllBandsNumbers}!')
        else:
            Bands = list(range(1, AllBandsNumbers + 1))

       
        PanRelative = '0'
        
        # 根节点
        Root = ET.Element('VRTDataset')
        Root.set('subClass',"VRTPansharpenedDataset")

        ## 参数节点
        PANOptions = ET.SubElement(Root, "PansharpeningOptions")

        ### 算法
        Algorithm = ET.SubElement(PANOptions, "AlgorithmOptions")
        Weights = ET.SubElement(Algorithm, "Weights")
        Weights.text = ','.join([str(1 / len(Bands)) for b in Bands])
        
        ### 重采样
        if ResampleMethod is not None:
            REM = ET.SubElement(PANOptions, "Resampling")
            REM.text = ResampleMethod
            
        ### 多线程
        if NumThreads is not None:
            NumT = ET.SubElement(PANOptions, "NumThreads")
            NumT.text = str(NumThreads)            
            
        ### 位深
        if BitDepth in range(1, 32):
            BitD = ET.SubElement(PANOptions, "BitDepth")
            BitD.text = str(BitDepth)
            
        ### 无效值
        if InNoData is not None:
            ND = ET.SubElement(PANOptions, "NoData")
            ND.text = str(InNoData)            
        
        ### 空间坐标系调整
        if SpatAdjust is not None:
            SEA = ET.SubElement(PANOptions, "SpatialExtentAdjustment")
            SEA.text = str(SpatAdjust)   
            
        ### 全色影像
        PanB = ET.SubElement(PANOptions, "PanchroBand")
        #### 资源点
        PBSourceF = ET.SubElement(PanB, "SourceFilename")
        PBSourceF.set('relativeToVRT', PanRelative)
        PBSourceF.text = self.InPanchromatic.GetDescription()

        PBSourceB = ET.SubElement(PanB, "SourceBand")
        PBSourceB.text = '1'   
        
        ### 多光谱影像
        for i in range(len(Bands)):
            SpeB = ET.SubElement(PANOptions, "SpectralBand")
            SpeB.set('dstBand',str(i + 1))

            SNSourceF = ET.SubElement(SpeB, "SourceFilename")
            SNSourceF.set('relativeToVRT', PanRelative)
            SNSourceF.text = self.GDALMultiDs.GetDescription()

            SNSourceB = ET.SubElement(SpeB, "SourceBand")
            SNSourceB.text = str(Bands[i])

        VRTXml = str(ET.tostring(Root), encoding = 'UTF-8')
     
        Options = gdal.TranslateOptions(format = self.Format,
                                        creationOptions = self.RCOptions,
                                        callback = CallBack, 
                                        callback_data = CallBackData)

        GDALResult = gdal.Translate(self.Output, VRTXml, options = Options)
        GDALResult.FlushCache()
          
        return DataSet(GDALResult)