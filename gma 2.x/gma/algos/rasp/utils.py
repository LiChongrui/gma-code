# -*- coding: utf-8 -*-

from ..format.driver import VEFORProcessing, RAFORProcessing
from ..dataio.open import Open
from ..dataio.rads import DataSet
from ..core.check import ParentPath, IterOBJ, ValueType
from ..core import utils

def OpenRasterAsMultiDS(Input, Nor = True, **kwargs):
    '''读取输入栅格数据的所有数据集！ -> list'''
    
    if isinstance(Input, DataSet):
        return [Input]

    GDB = Open(Input, **kwargs)
    NumDS = GDB.DataSetCount
    
    if NumDS == 0:
        ErrorInfo = 'Input has no dataset! Please check the raster data!'
        raise TypeError(ErrorInfo)
        
    if Nor == True and NumDS != 1:
        ErrorInfo = 'Input has multiple datasets! Please extract as single dataset file first!'
        raise TypeError(ErrorInfo)
    elif Nor != True and NumDS == 1:
        ErrorInfo = 'The input file is not multi-dimensional!'
        raise TypeError(ErrorInfo)
        
    MDS = [GDB.GetDataSet(i) for i in range(GDB.DataSetCount)]

    return MDS
    
class RasterUpPro(RAFORProcessing):
    '''更新数据集，或创建外部数据！'''
    
    def __init__(self, Input, **kwargs):
        
        self.DataSet = OpenRasterAsMultiDS(Input, Nor = True, **kwargs)[0]

        super().__init__(self.DataSet.Driver)

    def _CheckColorTable(self):
        
        SUPCTDataType = self.FormatPro.ColorTableDataTypes
        
        if SUPCTDataType == []:
            raise TypeError(f"Input {self.Format} file does not support color tables!")
        elif self.DataSet.DataType not in SUPCTDataType:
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
        
        # 限制内存大小
        self.MemoryLimit = None# utils.GetAvailableFreeMemory()
        
        ## 读取所有数据集
        self.DataSets = sum([OpenRasterAsMultiDS(f) for f in self.Inputs], [])
        
        # 所有输入栅格必须有或者没有坐标系
        self._CheckProj()

    def _CheckProj(self):
        '''坐标系检查'''
        ## 1.1 是否全部具有坐标系或全部没有坐标系
        InProj = set([DS.Projection for DS in self.DataSets])
        
        if len(InProj) == 1:
            pass
        elif '' in InProj:
            raise TypeError('The input raster must all-include or all-exclude coordinate systems!')
            
    def _CheckInOutDT(self):
        '''输入输出数据交集'''
        ## 检查输入数据和输出驱动支持的数据是否有交集
        InDataSetsDT = set([DS.DataType for DS in self.DataSets])
        
        FormatDT = set(self.FormatPro.CreationDataTypes)
        
        if FormatDT & InDataSetsDT == set():
            
            raise TypeError(f'Format "{self.Format}" does not support {InDataSetsDT}. Supported {FormatDT}!')

    def _GetRSH(self, Resolution):
        
        if isinstance(Resolution, (float, int)):
            ResolutionX = ValueType(Resolution, 'preal')
            ResolutionY = ResolutionX
        elif Resolution is None:
            ResolutionY = ResolutionX = None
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

        self.DataSets = OpenRasterAsMultiDS(Input, Nor = False)

        super().__init__(self.DataSets, Output, Format)
        
    def _CheckBands(self):
        '''检查所有数据波段是否一致'''
        Bands = set([DS.Bands for DS in self.DataSets])
        if len(Bands) != 1:
            raise RuntimeError('All input rasters must contain the same number of bands!')
 
class RaToVePro(VEFORProcessing):
    '''栅格输入到矢量输出！'''
    
    def __init__(self, Input, Output, Format):
        
        super().__init__(Format)

        if Format == 'Memory':
            self.Output = ''
        else:
            self.Output = ParentPath(Output, self.Format)
            
        self.DataSet = OpenRasterAsMultiDS(Input, Nor = True)[0]

    
