# -*- coding: utf-8 -*-

from ..core.iplib import gdal, pd
from ..format.driver import VEFORProcessing, RAFORProcessing
from ..dataio.open import OpenVector 
from ..dataio.veds import DataSource
from ..core.check import ParentPath, IterOBJ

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
    
    VInfo = pd.DataFrame(columns = ['Layer']).astype('object')
    
    GMALayer = GMADataSource.GetLayer(0)

    VInfo.loc[0, 'Layer'] = GMALayer
    
    VInfo.loc[0, 'DataSource'] = GMADataSource
    VInfo.loc[0, 'GDALDataSet'] = GMADataSource._ToGDALDataSet()
    VInfo.loc[0, 'Projection'] = GMALayer.Projection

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
        '''获取每个 Vector 信息！'''      
        Infos = []
        for Input in self.Inputs:
            RInfo = ReadVectorInfo(Input)
            Infos.append(RInfo)
        
        InVectorInfo = pd.concat(Infos, ignore_index = True)
        
        return InVectorInfo
    
    def _CheckProj(self):
        '''坐标系检查'''
        ## 1.1 是否全部具有坐标系或全部没有坐标系
        InProj = self.InVectorInfo['Projection'].drop_duplicates().values
        if len(InProj) == 1:
            pass
        elif '' in InProj:
            raise TypeError('The input vector must all-include or all-exclude coordinate systems!')
        
        ## 1.2 将其他所有矢量都投影到第一个坐标系上
        BaseProj = self.InVectorInfo.loc[0, 'Projection']
        if BaseProj == '':
            return

        for i, D in self.InVectorInfo[1:].iterrows():
            
            if D['Projection'] != BaseProj and D['Projection'] != '':
                MLayer = D['Layer']
                MLayerNew = MLayer.Reproject(BaseProj)
                
                self.InVectorInfo.loc[i, 'Layer'] = MLayerNew
                self.InVectorInfo.loc[i, 'Projection'] = MLayerNew.Projection
                
                self.InVectorInfo.loc[i, 'DataSource'] = MLayerNew.ToDataSource
                self.InVectorInfo.loc[i, 'GDALDataSet'] = MLayerNew._ToGDALDataSet()

class VectorUpPro(VEFORProcessing):
    '''更新数据集，或创建外部数据！'''
    
    def __init__(self, Input, Mode = 0):
        
        GMADataSource = OpenNORVector(Input, Mode)
        self.OGRDataSource = GMADataSource._ToGDALDataSet()
        

class VeToRaPro(RAFORProcessing):
    '''栅格输入到矢量输出！'''
    
    def __init__(self, Input, Output, Format):
        
        super().__init__(Format)

        if Format == 'MEM':
            self.Output = ''
        else:
            self.Output = ParentPath(Output, self.Format)
            
        self.Input = Input
        self.DataSource = OpenNORVector(self.Input)
        
