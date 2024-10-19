# -*- coding: utf-8 -*-

from .base import GetDriverByName, get, check, np, env, Iterable
from .dtype import GetRasterDataTypeCode

def GetResolution(Resolution):
    
    if isinstance(Resolution, (int, float)):
        ResolutionX = ResolutionY = check.ValueType(Resolution, 'preal')
    elif isinstance(Resolution, Iterable):
        Resolution = [check.ValueType(R, 'preal') for R in Resolution[:2]]
        L = len(Resolution)
        if L == 1:
            ResolutionX = ResolutionY = Resolution[0]
        else:
            ResolutionX, ResolutionY = Resolution
    elif Resolution is None:
        ResolutionX = ResolutionY = None
    else:
        raise ValueError(f'Incorrect resolution:{Resolution}!')
        
    return ResolutionX, ResolutionY
    
def CreateVectorEx(Output = None, Format = None):
    ''''''
    if Output is None:
        Path = _MEMTempPath()
    else:
        Path = check.ParentPath(Output, Format)
  
    if Format is None:
        Format = env.Config.get("VeFormat", 'GPKG')

    VeFormat = get.GetVectorFormat(Format)
    
    Driver = GetDriverByName(VeFormat.Format)
    BaseDataSet = Driver.create(Path, 0, 0, 0, 0,
                                options = VeFormat.VLCOptions)
    
    return BaseDataSet

def CreateRasterEx(Shape = (1, 512, 512), Output = None, Format = None, 
                   DataType = 'Float32'):
    ''''''
    if Format is None:
        Format = env.Config.get("RaFormat", 'GTiff')
        
    if Output is None:
        Path = _MEMTempPath()
    else:
        Path = check.ParentPath(Output, Format)
        
    RaFormat = get.GetRasterFormat(Format) 

    Bands, Rows, Columns = Shape
    # 创建数据集
    Driver = GetDriverByName(RaFormat.Format)
    BaseDataSet = Driver.create(Path, Columns, Rows, Bands,
                                GetRasterDataTypeCode(DataType),
                                options = RaFormat.RCOptions)

    return BaseDataSet

def _RandintName(): 
    return f'{np.random.randint(1e7, 1e8)}'

_TempGDBPath = f'{env.WorkSpace}/GMA_Temp_GDB'

def _MEMTempPath(EXT = ''):
    '''Temp layer file path in work space. -> str'''
    if EXT is None:
        TempFormat = env.Config.get("VeFormat", 'GPKG')
        from ..format.get import GetVectorFormat
        TempDriver = GetVectorFormat(TempFormat)
        EXT = TempDriver.Extension

    return f'{env.WorkSpace}/{np.random.randint(1e7, 1e8)}{EXT}'
