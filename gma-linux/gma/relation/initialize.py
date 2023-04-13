# -*- coding: utf-8 -*-

import os
from . import key, constants
from osgeo import osr
import numpy as np

class InTypeError(Exception):

    def __init__(self, Values = None, Type = None):
        self.Values = Values
        self.Type = Type

    def __str__(self):

        if self.Type in ['str', 'uint', 'int', 'pint', 'ureal', 'preal', 'real', 'bool']:
            return f'The parameter "{self.Values}" must be {self.Type}！'
        elif self.Type == 'path':
            return f'The path "{self.Values}" does not exist!'
        elif self.Type == 'format':
            return f'Unsupported format "{self.Values}"!'
        elif self.Type == 'method':
            return f'Unsupported method "{self.Values}"!'
        elif self.Type == 'projection':
            return f'Unsupported coordinate system "{self.Values}"!'
        elif self.Type == 'block':
            return f'Unsupported block "{self.Values}"! Block size is an integer between 64 ~ 4096!'
        elif self.Type == 'thread':
            return f'Unsupported number of threads "{self.Values}"! The number of threads must be a positive integer or "ALL_CPUS"!'
        elif self.Type == 'datatype':
            return f'Data type "{self.Values}" Error! The data type must be: {key.DataType}!'
        elif self.Type == 'array':
            return 'The data is not an array or cannot be forced into an array!'
        else:
            return f'Unknown type: "{self.Type}"!'

def INITUint(UnitName, Type = 'Mass'):
    '''检查单位名，并返标准单位到输入单位的换算值'''
    DefinedUint = getattr(constants, Type)
    if UnitName not in DefinedUint.keys() :
        raise ValueError(f"Unit {UnitName} is Undefined! Supported units: {', '.join(list(DefinedUint.keys()))}!")
    else:
        return DefinedUint[UnitName]


def INITDataType(DataType):
    '''初始化数据类型。并返回数据类型代码。'''
    DT = key.SupportedDataType.RasterDataType
    if DataType not in list(sum(DT.items(), ())):
        raise TypeError(f'Unsupported data type: {DataType} !')
    else:
        if isinstance(DataType, str):
            DataType = DT[DataType]

    return DataType

def INITDataArray(*args):
    '''初始化数组数据。'''
    NUMArray = len(args)
    args = list(args)

    for i in range(NUMArray):

        try:
            if isinstance(args[i], np.ndarray):
                DataArray = args[i]
            else:
                DataArray = np.array(args[i])
        except MemoryError:
            raise MemoryError('Low memory!' ) from None
        except:
           raise ValueError('Inconsistent number or shape of input data elements!' ) from None
        if NUMArray == 1:
            return DataArray
        else:
            args[i] = DataArray

    return args

def INITFillingMethod(Method):
    '''初始化缺失数据插补方法'''
    Methods = key.FillingMethod
    if Method not in Methods:
        raise ValueError('Unsupported method %s.' % Method)
        
    return Method

def ValueType(Value, Type):
    '''数据类型检查'''
    # 字符串
    if Type == 'str':
        if isinstance(Value, str) is False:
            raise InTypeError(Value, Type)
    # 整型数类
    elif Type in ['uint', 'pint', 'int']:
        if isinstance(Value, int) is False:
            raise InTypeError(Value, Type)
        elif Type == 'uint':
            if Value < 0:
                raise InTypeError(Value, Type)
        elif Type == 'pint':
            if Value <= 0:
                raise InTypeError(Value, Type)
    # 布尔型
    elif Type == 'bool':
        if isinstance(Value, bool) is False:
            raise InTypeError(Value, Type)
    # 实数类
    elif Type in ['unfinite', 'rnumber', 'pnumber', 'prnumber',
                  'ureal', 'preal', 'real']:
        
        ## 放弃旧的定义，使用新的，但旧的依旧可用
        if Type == 'rnumber':
            Type = 'real'
        elif Type == 'prnumber':
            Type = 'ureal'
        elif Type == 'pnumber':
            Type = 'preal'
        
        if isinstance(Value, (int, float)) is False:
            raise InTypeError(Value, Type)
        if np.isfinite(Value):
            if Type == 'preal': # 正数
                if Value <= 0:
                    raise InTypeError(Value, Type)
            elif Type == 'ureal': # 非负实数
                if Value < 0:
                    raise InTypeError(Value, Type)
        elif Type == 'unfinite': # 包含无效值 nan 或 inf
            pass
        else: # 实数
            raise InTypeError(Value, Type)
    # 其他
    else:
        raise InTypeError(Value, Type)
    
    return Value


####### 路径和字符
def ChineseStr(String):
    '''中文字符检查'''
    for CH in str(String):
        if (u'\u4e00' <= CH <= u'\u9fff'):
            return True
    return False
    
                          
def SUPCNFilePath(Path, Format = None):
    '''输出文件路经检查'''
    if isinstance(Path, str) is False:
        raise InTypeError(Path, 'path')
        
    if Format in ['netCDF']:
        if ChineseStr(Path) == True:
            raise TypeError(f'Drive format {Format} does not support Chinese path: {Path}!' )

    DirPath = os.path.dirname(Path)
    
    if os.path.isdir(DirPath) is False:
        raise InTypeError(DirPath, 'path')
        
    return Path
                
def SUPCNDirPath(Path, Format = None):
    '''输出文件夹路经检查'''
    if isinstance(Path, str) is False:
        raise InTypeError(Path, 'path')
    if os.path.isdir(Path) is False:
        raise InTypeError(Path, 'path')
    # 不支持中文的驱动
    if Format in ['netCDF']:
        if ChineseStr(Path) == True:
            raise TypeError(f'Drive format {Format} does not support Chinese path: {Path}!' )
            
    return Path
    
###### 地理参数检查
class Check:
    
    '''rasp、vesp相关参数检查'''
    ## 下版废弃
    def InFiles(Paths):
        '''输入路经检查'''
        if isinstance(Paths, list) is False:
            Paths = [str(Paths)]
        for F in Paths:
            if os.path.exists(F) is False:
                raise InTypeError(F, 'path')
    ## 下版废弃            
    def OutFile(Path):
        '''输出文件路经检查'''
        if isinstance(Path, str) is False:
            raise InTypeError(Path, 'path')

        Path = os.path.dirname(Path)

        if os.path.exists(Path) is False:
            raise InTypeError(Path, 'path')
        
    ## 下版废弃
    def OutDirPath(Path):
        '''输出文件夹路经检查'''
        if os.path.exists(str(Path)) is False:
            raise InTypeError(Path, 'path')
            
    ## 下版废弃
    def RasterFormat(RasterFormat):
        '''栅格驱动检查'''
        if RasterFormat not in key.RasterFormat:
            raise InTypeError(RasterFormat, 'format')

    def Projection(Projection):
        '''坐标系检查'''
        if osr.GetUserInputAsWKT(str(Projection)) in [5, 6]:
            raise InTypeError(Projection, 'projection')

    def Bands(Bands):
        '''波段检查'''
        if isinstance(Bands, list) is False:
            Bands = [Bands]
        for B in Bands:
            ValueType(B, 'pint')

    def CutLineFile(CutLineFile):
        '''矢量文件路径检查'''
        Check.InFiles(CutLineFile)

    def InNoData(InNoData):
        '''输入文件的无效值检查'''
        ValueType(InNoData, 'unfinite')

    def OutNoData(OutNoData):
        '''输入文件的无效值检查'''
        ValueType(OutNoData, 'unfinite')

    def MaskBoundary(MaskBoundary):
        '''掩膜参数检查'''
        ValueType(MaskBoundary, 'bool')

    def Resolution(Resolution):
        '''重采样分辨率'''
        ValueType(Resolution, 'pnumber')

    def ResampleMethod(ResampleMethod):
        '''重采样方法'''
        if ResampleMethod not in sum(key.ResampleMethod.items(), ()):
            raise InTypeError(ResampleMethod, 'method')

    def Variable(Variable):
        '''多维变量检查'''
        if isinstance(Variable, list) is False:
            Variable = [Variable]
        for V in Variable:
            ValueType(V, 'str')

    def Dimension(Dimension):
        '''维度设置检查'''
        if isinstance(Dimension, list) is False:
            Dimension = [Dimension]
        for D in Dimension:
            ValueType(D, 'pint')
            
    ## 下版废弃
    def VectorFormat(VectorFormat):
        '''矢量文件格式'''
        if VectorFormat not in key.driver.VectorFormatInfo().CreatableFormats:
            raise InTypeError(VectorFormat, 'format')

    def Force(Force):
        '''强制生成金字塔检查'''
        ValueType(Force, 'bool')

    def NumThreads(NumThreads):
        '''多线程设置检查'''
        if isinstance(NumThreads, int):
            if NumThreads <= 0:
                raise InTypeError(NumThreads, 'thread')
        elif NumThreads != 'ALL_CPUS':
            raise InTypeError(NumThreads, 'thread')
            
            
    ###### 图层检查
    def LayerID(ID):
        '''图层ID检查'''
        try:
            ID = int(ID)
            ValueType(ID, 'uint')
        except:
            raise InTypeError(ID, 'uint') from None
    
            
    ###### 属性表字段相关检查
    def OutNameField(OutNameField):
        '''字段名称检查'''
        if isinstance(OutNameField, list):
            for s in OutNameField:
                ValueType(s, 'str')
        elif isinstance(OutNameField, str) is False:
            raise InTypeError(OutNameField, 'str')

    def Separator(Separator):
        '''字段分隔符设置检查'''
        if isinstance(Separator, str) is False:
            raise InTypeError(Separator, 'str')

    def Attribute(Attribute):
        '''输出字段属性检查'''
        if isinstance(Attribute, str) is False:
            raise InTypeError(Attribute, 'str')
            
    ###### 分块相关检查    
    def FileSize(FileSize):
        '''输出文件大小检查'''
        ValueType(FileSize, 'prnumber')
        
    ###### 分块相关检查
    def BlockSize(BlockSize):
        '''分块设置检查'''
        ValueType(BlockSize, 'pint')
        if BlockSize < 64 or BlockSize > 4096:
            raise InTypeError(BlockSize, 'block')
            
    def Tolerance(Tolerance):
        '''容差检查'''
        ValueType(Tolerance, 'prnumber')        
        

def CheckGEOPAR(**kwargs):
    '''rasp和vesp的参数检查'''

    AllCheckItems = set([Item for Item in dir(Check) if '__' not in Item])
    CheckItems = set(kwargs.keys())

    # 检查输入参数是否对应有检查的方法
    CItems = AllCheckItems & CheckItems

    if len(CItems) != len(CheckItems):
        NotDEF = CheckItems - CItems
        raise TypeError(f"Parameters {', '.join(NotDEF)} Undefined check method!")

    for CheckItem in CItems:
        PAR = kwargs[CheckItem]
        if PAR != None:
            getattr(Check, CheckItem)(PAR)


