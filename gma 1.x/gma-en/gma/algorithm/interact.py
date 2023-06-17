# -*- coding: utf-8 -*-
"""
系统交互操作。
"""
import pandas as pd
import datetime as dt
import os
import zipfile
import glob
import tqdm
from functools import partial
from concurrent.futures import ThreadPoolExecutor

def GetPath(Path, EXT = None, Include = None, Exclude = None, Search = 'FILE'):

    '''【获取路径】。获取目标路径或路径集合下满足条件的所有文件夹和文件路径。'''

    # 格式化输入目录
    if isinstance(Path, str):
        Path = [Path]
    elif isinstance(Path, list) is False:
        return []

    # 格式化通配符
    if Search == 'DIR':
        Wildcard =  '/**/'
    elif Search == 'ALL':
        Wildcard =  '/**/*'
    else:
        if EXT is None:
            Wildcard =  '/**/*.*'
        elif isinstance(EXT, list):
            Wildcard = ['/**/*' + str(E) for E in EXT]
        else:
            Wildcard = '/**/*' + str(EXT)

    # 通配所有路径
    if isinstance(Wildcard, list):
        SPath = sum([glob.glob(P + W, recursive = True) for P in Path for W in Wildcard if os.path.exists(P)], [])
    else:
        SPath = sum([glob.glob(P + Wildcard, recursive = True) for P in Path if os.path.exists(P)], [])

    # 提取和排除 含设定字符串的路径
    if Include is not None:
        if isinstance(Include, list) is False:
            Include = [Include]
        SPath = [P for P in SPath for I in Include if str(I) in os.path.basename(P)]

    if Exclude is not None:
        if isinstance(Exclude, list) is False:
            Exclude = [Exclude]
        SPath = [P for P in SPath if sum([str(E) in os.path.basename(P) for E in Exclude]) == 0]

    return SPath

def Zip(Path, ZipFilePath, Mode = 'w'):
    '''【压缩】。将目标路径下所有文件压缩为 .zip 文件。'''
    items = GetPath(Path, Search = 'ALL')
    if items == []:
        print('警告：输入路径下不包含任何文件或文件夹！')
    new_zip = zipfile.ZipFile(ZipFilePath, Mode, zipfile.ZIP_DEFLATED)

    if os.path.isdir(Path):
        new_zip.write(Path, Path.replace(os.path.dirname(Path), ''))

    for item in items:
        new_zip.write(item, item.replace(os.path.dirname(Path), ''))

def UnZip(ZipFilePath, OutPath):
    '''【解压缩】。解压缩 .zip 文件。'''
    try:
        zip_fn = zipfile.ZipFile(str(ZipFilePath), "r")
    except:
        raise RuntimeError(f'{ZipFilePath} File exception or file does not exist!') from None
    namelist = zip_fn.namelist()
    for item in namelist:
        zip_fn.extract(item, OutPath)

def DateSeries(StartDate, EndDate, DateDelta = 'D', Format = '%Y%m%d'):
    '''【日期序列】。构造一个日期序列列表。'''

    try:
        TS = dt.datetime.strptime(StartDate, Format)
        TE = dt.datetime.strptime(EndDate, Format)
    except:
        raise TypeError(f'Cannot convert {StartDate, EndDate} to a date in the configured format {Format}!') from None
    
    try:
        DTRange = pd.date_range(TS, TE, freq = DateDelta)
    except:
        raise TypeError(f'Cannot generate date sequences at the configured time interval {DateDelta}!') from None
    
    return DTRange

class Rename:
    '''【重命名】文件或文件夹。'''
    def __init__(self, FilePath):

        self.FilePath = str(FilePath)
        if os.path.exists(self.FilePath) is False:
            raise ValueError(f'The file {FilePath} does not exist!')
        self.DIRPath = os.path.dirname(FilePath)
        self.FileName = os.path.basename(FilePath)

    def Modify(self, NewName):
        '''【修改】。将原有文件（夹）名修改为新名。'''

        New = os.path.join(self.DIRPath, str(NewName))
        os.renames(self.FilePath, New)

    def Replace(self, OldString, NewString):
        '''【替换】。替换原文件（夹）名中字符串后作为新文件（夹）名。'''

        New = os.path.join(self.DIRPath, 
                           self.FileName.replace(str(OldString), str(NewString)))
        os.renames(self.FilePath, New)

    def Intercept(self, Start, Length):
        '''【截取】。截取文件（夹）名中的部分字符串作为新文件（夹）名。'''
        if isinstance(Start, int) and isinstance(Length, int):
            pass
        else:
            raise ValueError('Start, Length must all be integers!')
        
        if os.path.isfile(self.FilePath):
            PureName = os.path.splitext(self.FileName)[0]
            EXT = os.path.splitext(self.FileName)[1]
            if EXT == '':
                raise ValueError('The <%s> file name is empty!' % self.FilePath)
        else:
            PureName = self.FileName
            EXT = ''

        New = os.path.join(self.DIRPath, PureName[Start: Start + Length] + EXT)
        os.renames(self.FilePath, New)

def MultiThreading(Function, MTParameters, THNumber = 'ALL_CPUS', Process = True, *args, **kwargs):
    '''【多线程】。创建多个线程，实现同一函数多个参数的同步执行。'''

    # 构造偏函数来固定特定参数
    if args:
        if kwargs:
            DEF = partial(Function, *args, **kwargs)
        else:
            DEF = partial(Function, *args)
    else:
        if kwargs:
            DEF = partial(Function, **kwargs)
        else:
            DEF = partial(Function)

    if isinstance(MTParameters, list) is False:
        raise TypeError('The set of parameters must be a list! Set type: %s' % type(MTParameters))

    # 初始化线程数
    if THNumber == 'ALL_CPUS':
        THN = os.cpu_count()

    elif isinstance(THNumber, int):
        if THNumber > 0:
            THN = THNumber
        else:
            raise ValueError('The number of threads is not set correctly! The number of threads must be greater than 0 or be ALL_CPUS! Configuration value: %s' % THNumber)
    else:
        raise TypeError('The number of threads is not set correctly! The number of threads must be greater than 0 or be ALL_CPUS! Configuration value: %s' % THNumber)

    # 确认参数
    if len(MTParameters) == 0:
        raise ValueError('Multi-threaded parameters cannot be an empty list!')
    elif len(MTParameters) == 1:
        return [DEF(MTParameters[0])]

    # 确认线程数量
    if THN > len(MTParameters):
        THN = len(MTParameters)
      
    OUTs = []

    # 创建线程池
    Pool = ThreadPoolExecutor(max_workers = THN)
    
    if Process == True:
        TR = tqdm.trange(0, len(MTParameters), THN, desc = f'Total: <{len(MTParameters)}> Thread')
    else:
        TR = range(0, len(MTParameters), THN)

    for i in TR:

        MTP = MTParameters[i: i + THN]
        O = Pool.map(DEF, MTP)
        if THN == 1:
            OUTs.append(O)
        else:
            OUTs = OUTs + list(O)

    Pool.shutdown()

    return OUTs

