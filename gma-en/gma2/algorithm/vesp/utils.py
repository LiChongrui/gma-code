# -*- coding: utf-8 -*-

from ..core.iplib import gdal, pd
from ..dataio.format import VEFORProcessing
from ..dataio.open import OpenVector 
from ..dataio.utils.veds import DataSource, Layer
from ..core.check import ParentPath, IterOBJ
from ..core import utils

# 回调数据和回调函数
CallBack = gdal.TermProgress_nocb
CallBackData = None

def OpenNORVector(Input, Mode = 0):
    '''打开普通矢量！'''
    
    ErrorInfo = 'Input has multiple layers! Please extract as single layer file first!'
    
    if isinstance(Input, DataSource):
        VEDataSource = Input
    else:
        VEDataSource = OpenVector(Input, Mode)
        
    if VEDataSource.LayerCount > 1:
        raise TypeError(ErrorInfo)
    else:
        return VEDataSource
    
def ReadVectorInfo(Input):
    '''打开矢量数据，并获取矢量参数'''

    GMADataSource = OpenNORVector(Input)

    VInfo = pd.DataFrame()

    VInfo.loc[0, 'DataSource'] = GMADataSource
    VInfo.loc[0, 'GDALDataSet'] = GMADataSource.ToGDALDataSet()
    VInfo.loc[0, 'Name'] = GMADataSource.Name
    VInfo.loc[0, 'Projection'] = GMADataSource.Projection
    VInfo.loc[0, 'GeomType'] = GMADataSource.GeomType

    return VInfo

class VectorPro(VEFORProcessing):
    
    def __init__(self, Inputs, Output, Format):

        super().__init__(Format)
        
        if Format == 'Memory':
            self.Output = ''
        else:
            self.Output = ParentPath(Output, self.Format)

        self.Inputs = IterOBJ(Inputs)
        
        self.DataSourcesInfo = self._GetDataSourcesInfo()

        # 所有输入矢量必须有或者没有坐标系
        self._CheckProj()
        
    def _GetDataSourcesInfo(self):
        '''获取每个 DataSource 信息！'''      
        Infos = []
        for Input in self.Inputs:
            RInfo = ReadVectorInfo(Input)
            Infos.append(RInfo)
        
        InDataSourcesInfo = pd.concat(Infos, ignore_index = True)
        
        return InDataSourcesInfo
    
    def _CheckProj(self):
        '''坐标系检查'''
        ## 1.1 是否全部具有坐标系或全部没有坐标系
        InProj = self.LayersInfo['Projection'].drop_duplicates().values
        if len(InProj) == 1:
            pass
        elif '' in InProj:
            raise TypeError('The input vector must all-include or all-exclude coordinate systems!')
            
