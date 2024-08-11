# -*- coding: utf-8 -*-

from .base import _gdal, _ogr, get, check, json, np, io, env, Iterable, os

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
    
def CreateVectorEx(Output = None, Format = 'GPKG'):
    ''''''
    if Output is None:
        Path = _MEMTempPath()
    else:
        Path = check.ParentPath(Output, Format)
        
    VeFormat = get.GetVectorFormat(Format)    

    Driver = _ogr.GetDriverByName(VeFormat.Format)
    BaseDataSource = _ogr.Driver_CreateDataSource(Driver, Path, 
                                                  options = VeFormat.VLCOptions)
    
    return BaseDataSource

def CreateRasterEx(Shape = (1, 512, 512), Output = None, Format = 'GTiff', 
                   DataType = 'Float32'):
    ''''''
    if Output is None:
        Path = _MEMTempPath()
    else:
        Path = check.ParentPath(Output, Format)
        
    RaFormat = get.GetRasterFormat(Format) 

    Bands, Rows, Columns = Shape 
    # 创建数据集
    Driver = _gdal.GetDriverByName(RaFormat.Format)
    BaseDataSet = _gdal.Driver_Create(Driver, Path, Columns, Rows, Bands, 
                                     _gdal.GetDataTypeByName(DataType),
                                     options = RaFormat.RCOptions)

    return BaseDataSet

def LoadJson(JsonText):
    ''''''
    try:
        JsonDict = eval(JsonText)
    except:
        JsonDict = json.load(io.StringIO(JsonText))
    return JsonDict
        
def _MEMTempPath(EXT = ''):
    '''Temp layer file path in work space. -> str'''
    if EXT is None:
        TempFormat = env.Config.get("VeFormat", 'GPKG')
        from ..format.get import GetVectorFormat
        TempDriver = GetVectorFormat(TempFormat)
        EXT = TempDriver.Extension

    OutputTempFile = env.Config.get("TempFile")
    if OutputTempFile:
        Ext = '.' + OutputTempFile.split(os.path.extsep)[-1]
        while os.path.exists(OutputTempFile) is True:
            try:
                os.remove(OutputTempFile)
            except:
                OutputTempFile = OutputTempFile[:-len(Ext)] + '_1' + Ext
        return OutputTempFile + EXT

    return f'{env.WorkSpace}/{np.random.randint(1e7, 1e8)}{EXT}'
