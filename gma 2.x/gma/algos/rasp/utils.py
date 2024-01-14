# -*- coding: utf-8 -*-

from ..core.iplib import pd
from ..format.driver import VEFORProcessing, RAFORProcessing
from ..dataio.open import OpenRaster 
from ..dataio.rads import DataSet, MultiDataSets
from ..core.check import ParentPath, IterOBJ, ValueType
from ..core import utils

def OpenNORRaster(Input, Mode = 0):
    '''打开普通栅格！'''
    
    ErrorInfo = 'Input has multiple datasets! Please extract as single dataset file first!'
    
    if isinstance(Input, DataSet):
        return Input
    elif isinstance(Input, MultiDataSets):
        raise TypeError(ErrorInfo)
    
    RADataSet = OpenRaster(Input, Mode)
    
    if isinstance(RADataSet, MultiDataSets):
        raise TypeError(ErrorInfo)
    else:
        return RADataSet
    
def OpenMultiRaster(Input):
    '''打开多维栅格！'''
    ErrorInfo = 'The input file is not multi-dimensional!'
    
    if isinstance(Input, MultiDataSets):
        return Input
    elif isinstance(Input, DataSet):
        raise TypeError(ErrorInfo)
        
    MultiDataSet = OpenRaster(Input)
    
    if isinstance(MultiDataSet, MultiDataSets):
        return MultiDataSet   
    else:
        raise TypeError(ErrorInfo)
    
    
def ReadRasterInfo(Input):
    '''打开栅格数据，并获取栅格参数'''
    GMADataSet = OpenNORRaster(Input)
    
    RInfo = pd.DataFrame()
    RInfo.loc[0, 'Dataset'] = GMADataSet
    RInfo.loc[0, 'GDALDataset'] = GMADataSet._ToGDALDataset()
    RInfo.loc[0, 'Name'] = GMADataSet.Name
    RInfo.loc[0, 'Bands'] = GMADataSet.Bands
    RInfo.loc[0, 'Projection'] = GMADataSet.Projection
    RInfo.loc[0, 'DataType'] = GMADataSet.DataType
    RInfo.loc[0, 'NoData'] = GMADataSet.NoData
    RInfo.loc[0, 'Rows'] = GMADataSet.Rows
    RInfo.loc[0, 'Columns'] = GMADataSet.Columns

    return RInfo

class RasterUpPro(RAFORProcessing):
    '''更新数据集，或创建外部数据！'''
    
    def __init__(self, Input, Mode = 0):
        
        DataSet = OpenNORRaster(Input, Mode)

        super().__init__(DataSet.Driver)

        self.GDALDataSet = DataSet._ToGDALDataset()
        self.DataType = DataSet.DataType
        self.Input = Input


    def _CheckColorTable(self):
        
        SUPCTDataType = self.FormatPro.ColorTableDataTypes
        
        if SUPCTDataType == []:
            raise TypeError(f"Input {self.Format} file does not support color tables!")
        elif self.DataType not in SUPCTDataType:
            raise TypeError(f'''Input {self.Format} file supports color table for {SUPCTDataType} type only. Input data type: {self.DataType}!''')
        
class RasterPro(RAFORProcessing):
    '''普通栅格数据处理'''
    def __init__(self, Inputs, Output, Format):
        
        super().__init__(Format)
        
        if Format == 'MEM':
            self.Output = ''
        else:
            self.Output = ParentPath(Output, self.Format)
            
        self.Inputs = IterOBJ(Inputs)
        
        self.DataSetsInfo = self._GetDataSetsInfo()
        
        self.MemoryLimit = utils.GetAvailableFreeMemory()
        
        # 所有输入栅格必须有或者没有坐标系
        self._CheckProj()
        
    def _GetDataSetsInfo(self):
        '''获取每个 DataSet 信息！'''      
        Infos = []
        for Input in self.Inputs:
            RInfo = ReadRasterInfo(Input)
            Infos.append(RInfo)
        
        InDataSetsInfo = pd.concat(Infos, ignore_index = True)
        
        InCol = ['Bands', 'Rows', 'Columns']
        
        InDataSetsInfo[InCol] = InDataSetsInfo[InCol].astype(int)

        return InDataSetsInfo
    
    def _CheckProj(self):
        '''坐标系检查'''
        ## 1.1 是否全部具有坐标系或全部没有坐标系
        InProj = self.DataSetsInfo['Projection'].drop_duplicates().values
        if len(InProj) == 1:
            pass
        elif '' in InProj:
            raise TypeError('The input raster must all-include or all-exclude coordinate systems!')
            
    def _CheckInOutDT(self):
        '''输入输出数据交集'''
        ## 检查输入数据和输出驱动支持的数据是否有交集
        InDataSetsDT = self.DataSetsInfo['DataType'].drop_duplicates().values
        FormatDT = self.FormatInfo.loc[0, 'Creation Data Types'].split()
        if set(FormatDT) & set(InDataSetsDT) == set():
            raise TypeError(f'Format "{self.Format}" does not support {InDataSetsDT}. Supported {FormatDT}!')

    def _GetRSH(self, Resolution):
        
        if isinstance(Resolution, (float, int)):
            ResolutionX = ValueType(Resolution, 'preal')
            ResolutionY = ResolutionX
        else:
            if Resolution == False:
                ValueType(Resolution, 'preal')  
            Resolution = list(Resolution)
            Resolution = [ValueType(R, 'preal') for R in Resolution]
            if len(Resolution) == 1:
                ResolutionX = ResolutionY = Resolution[0]
            else:
                ResolutionX, ResolutionY = Resolution[:2]  
        
        return ResolutionX, ResolutionY

class MultiRAPro(RasterPro):
    '''多维数据集提取！''' 
    def __init__(self, Input, Output, Format):

        self.MultiDataSets = OpenMultiRaster(Input)
        
        MultiInfo = self.MultiDataSets.MDInfo
        DataSets = [self.MultiDataSets.GetDataSet(i) for i in range(len(MultiInfo))]
        
        super().__init__(DataSets, Output, Format)

        self.DataSetsInfo['VarName'] = self.DataSetsInfo['Name'].apply(lambda x:x.split(':')[-1])
        
            
class RaToVePro(VEFORProcessing):
    '''栅格输入到矢量输出！'''
    
    def __init__(self, Input, Output, Format):
        
        super().__init__(Format)

        if Format == 'Memory':
            self.Output = ''
        else:
            self.Output = ParentPath(Output, self.Format)
            
        self.Input = Input
        self.DataSet = OpenNORRaster(self.Input)
        
        # self.MemoryLimit = utils.GetAvailableFreeMemory()

    
