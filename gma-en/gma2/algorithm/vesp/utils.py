# -*- coding: utf-8 -*-

from ..core.iplib import gdal, pd
from ..core.format import VEFORProcessing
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
        return VEDataSource.Get
    
def ReadVectorInfo(Input):
    '''打开矢量数据，并获取矢量参数'''

    GMADataSource = OpenNORVector(Input)
    GMALayer = GMADataSource.GetLayer(0)

    VInfo = pd.DataFrame()

    VInfo.loc[0, 'DataSource'] = GMADataSource
    VInfo.loc[0, 'GDALDataSet'] = GMADataSource.ToGDALDataSet()

    VInfo.loc[0, 'Layer'] = GMALayer
    VInfo.loc[0, 'Name'] = GMALayer.Name
    VInfo.loc[0, 'Projection'] = GMALayer.GetLayerProjection
    VInfo.loc[0, 'GeomType'] = GMALayer.GeomType

    return VInfo

class VectorPro(VEFORProcessing):
    
    def __init__(self, Inputs, Output, Format):

        super().__init__(Format)
        
        if Format == 'Memory':
            self.Output = ''
        else:
            self.Output = ParentPath(Output, self.Format)

        self.Inputs = IterOBJ(Inputs)
        
        self.InVectorInfo = self._GetVectorInfo()

        # 所有输入矢量必须有或者没有坐标系
        self._CheckProj()
        
    def _GetVectorInfo(self):
        '''获取每个 Layer 信息！'''      
        Infos = []
        for Input in self.Inputs:
            RInfo = ReadVectorInfo(Input)
            Infos.append(RInfo)
        
        InLayerInfo = pd.concat(Infos, ignore_index = True)
        
        return InLayerInfo
    
    def _CheckProj(self):
        '''坐标系检查'''
        ## 1.1 是否全部具有坐标系或全部没有坐标系
        InProj = self.LayersInfo['Projection'].drop_duplicates().values
        if len(InProj) == 1:
            pass
        elif '' in InProj:
            raise TypeError('The input vector must all-include or all-exclude coordinate systems!')
            
