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

    TempPars = env.VectorTempPars
    if Format is None:
        if 'Format' in TempPars:
            Format = TempPars['Format']
        else:
            Format = env.GeoConfig.get("VeFormat", 'GPKG')    
    VeFormat = get.GetVectorFormat(Format)
    if Output is None:
        if 'Output' in TempPars:
            Path = TempPars['Output']
        else:
            Path = _MEMTempPath()
    else:
        Path = check.ParentPath(Output, Format)    

    Driver = GetDriverByName(VeFormat.Format)
    BaseDataSet = Driver.create(Path, 0, 0, 0, 0,
                                options = VeFormat.VLCOptions)
    
    env.VectorTempPars = {}
    
    return BaseDataSet

def CreateRasterEx(Shape = (1, 512, 512), Output = None, Format = None, 
                   DataType = 'Float32'):
    ''''''
    TempPars = env.RasterTempPars 
    if Format is None:
        if 'Format' in TempPars:
            Format = TempPars['Format']
        else:
            Format = env.GeoConfig.get("RaFormat", 'GTiff')   
    RaFormat = get.GetRasterFormat(Format)     
    if Output is None:
        if 'Output' in TempPars:
            Path = TempPars['Output']
        else:
            Path = _MEMTempPath()
    else:
        Path = check.ParentPath(Output, Format)

    Bands, Rows, Columns = Shape
    # 创建数据集
    Driver = GetDriverByName(RaFormat.Format)
    BaseDataSet = Driver.create(Path, Columns, Rows, Bands,
                                GetRasterDataTypeCode(DataType),
                                options = RaFormat.RCOptions)
    
    env.RasterTempPars = {}

    return BaseDataSet

def _RandintName(): 
    return f'{np.random.randint(1e7, 1e8)}'

def _MEMTempPath(EXT = ''):
    '''Temp layer file path in work space. -> str'''
    if EXT is None:
        TempFormat = env.GeoConfig.get("VeFormat", 'GPKG')
        from ..format.get import GetVectorFormat
        TempDriver = GetVectorFormat(TempFormat)
        EXT = TempDriver.Extension

    return f'{env.WorkSpace}/{np.random.randint(1e7, 1e8)}{EXT}'
