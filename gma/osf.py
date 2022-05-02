# -*- coding: utf-8 -*-
"""
系统交互操作。
"""

from datetime import datetime, timedelta
import os
import zipfile
import glob
import tqdm
from functools import partial
from concurrent.futures import ThreadPoolExecutor

def GetPath(Path, EXT = None, Include = None, Exclude = None, Search = 'FILE'):

    '''
    简介
    ----------
    【获取路径】。获取目标路径或路径集合下满足条件的所有文件夹和文件路径。

    参数
    ----------
    Path: str 或 list。路径或路径集合。可以是：

        1.路径（str）。 例：'C:/SP'。

        2.路径集合（list）。 例： ['C:/SD', 'C:/SP']

    **可选参数
    ----------

    EXT = str 或 list。查找文件的扩展名或扩展名列表。只有在 SearchPath = 'FILE' 时, 此参数才生效。默认查找所有文件（None）。

    Include = str 或 list。筛选包含此参数设置值的路径。默认返回全部结果（None）。其他类型的参数设置将会被强制转换为字符串。

    Exclude = str 或 list。排除包含此参数设置值的路径。默认不排除任何字符串（None）。其他类型的参数设置将会被强制转换为字符串。

    提示：

    1. 如果 Include（Exclude）为字符串，则包含设置值的路径才会被保留（排除）。

    2. 如果 Include（Exclude）为列表，则包含列表内任意一个字符串的路径都会被保留（排除）。

    Search = 'FILE'、'DIR' 或 'ALL'。要查找路径的类型，默认为查找文件（'FILE'）。

        其他类型包括'DIR'(文件夹)，'ALL'(文件夹和文件)。如果设置的值不为以上所有类型，则认为是 'FILE' 。

    返回
    ----------
    类型：list。满足条件的所有 【文件夹和文件路径】集合。重复的路径只会保留一个。

    '''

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
    '''
    简介
    ----------
    【压缩】。将目标路径下所有文件压缩为 .zip 文件。

    参数
    ----------
    Path: str。压缩目标路径。

    ZipFilePath: str。压缩结果文件路径。扩展名为'.zip'。

    **可选参数
    ----------
    Mode = 'w' 或 'a' 。压缩文件处理方法。

        'w': 如果目标'.zip'存在，则目标文件将会被替换。

        'a': 如果目标'.zip'存在，则目标文件内容会被更新。

    '''
    items = GetPath(Path, Search = 'ALL')
    new_zip = zipfile.ZipFile(ZipFilePath, Mode, zipfile.ZIP_DEFLATED)

    if os.path.isdir(Path):
        new_zip.write(Path, Path.replace(os.path.dirname(Path), ''))

    for item in items:
        new_zip.write(item, item.replace(os.path.dirname(Path), ''))

def UnZip(ZipFilePath, OutPath):
    '''
    简介
    ----------
    【解压缩】。解压缩 .zip 文件。

    参数
    ----------
    ZipFilePath: str。需要解压缩的'.zip'文件路径。

    OutPath: str。解压后存储文件的路径。

    '''
    zip_fn = zipfile.ZipFile(ZipFilePath, "r")
    namelist = zip_fn.namelist()
    for item in namelist:
        zip_fn.extract(item, OutPath)

def DateSeries(StartDate, EndDate, DateDelta, Format = '%Y%m%d'):
    '''
    简介
    ----------
    【日期序列】。构造一个日期序列列表。

    参数
    ----------
    StartDate: str。初始日期。例如'20200101'。

    EndDate: str。结束日期。例如'20201231'。

    DateDelta: int。间隔日期(天)。

    **可选参数
    ----------
    Format = '%Y%m%d'。日期序列格式。默认为 %Y%m%d'（年月日）。

    '''

    STDate = datetime.strptime(StartDate, Format)
    ENDate = datetime.strptime(EndDate, Format)

    DLTDay = (ENDate - STDate).days
    ResultList = []
    for i in range(0, DLTDay + 1, DateDelta):

        TMPDay = STDate + timedelta(days = i)
        TMPDayStr = TMPDay.strftime(Format)
        ResultList.append(TMPDayStr)

    return ResultList

class Rename:
    '''
    类简介
    ----------
    【重命名】文件或文件夹。

    初始化
    ----------
    FilePath: str。要重命名的文件或文件夹路径。

    '''
    def __init__(self, FilePath):

        self.FilePath = FilePath
        self.DIRPath = os.path.dirname(FilePath)
        self.FileName = os.path.basename(FilePath)

    def Modify(self, NewName):
        '''
        简介
        ----------
        【修改】。将原有文件（夹）名修改为新名。

        参数
        ----------
        NewName: str。新文件或文件夹名。

        '''

        New = os.path.join(self.DIRPath, NewName)
        os.renames(self.FilePath, New)

    def Replace(self, OldString, NewString):
        '''
        简介
        ----------
        【替换】。替换原文件（夹）名中字符串后作为新文件（夹）名。

        参数
        ----------
        OldString: str。需要替换的字符串。

        NewString: str。替换后的新字符串。

        '''

        New = os.path.join(self.DIRPath, self.FileName.replace(OldString, NewString))
        os.renames(self.FilePath, New)

    def Intercept(self, Start, Length):
        '''
        简介
        ----------
        【截取】。截取文件（夹）名中的部分字符串作为新文件（夹）名。

            注：此方法自动忽略扩展名。即：不论 Start, Length设置为多少，扩展名都将被保留。

        参数
        ----------
        Start: int。截取字符串的位置。

        Length: int。截取字符串的长度。

        '''
        if os.path.isfile(self.FilePath):
            PureName = os.path.splitext(self.FileName)[0]
            EXT = os.path.splitext(self.FileName)[1]
            if EXT == '':
                raise ValueError('<%s>文件名为空！' % self.FilePath)
        else:
            PureName = self.FileName
            EXT = ''

        New = os.path.join(self.DIRPath, PureName[Start: Start + Length] + EXT)
        os.renames(self.FilePath, New)

def MultiThreading(Function, MTParameters, THNumber = 'ALL_CPUS', Process = True, *args, **kwargs):
    '''
    简介
    ----------
    【多线程】。创建多个线程，实现同一函数多个参数的同步执行。

    参数
    ----------
    Function: def 或 接受传参的可执行程序（命令）。多线程需要执行的函数。每个参数都会带入此函数，并返回结果（如果有返回值）。

    MTParameters: list。需要分别带入 Function 的参数集合。

    **可选参数
    ----------
    THNumber = int 或 'ALL_CPUS'。线程数，默认是所有 逻辑 CPU 核心数（'ALL_CPUS'）。
    
    Process = bool。是否显示多线程进度条。默认显示（True）。

    *args：Function 的固定参数。传递给 Function 的不变参数。从 Function 的第一个开始固定。

    **kwargs：Function 的可选参数。传递给 Function 的不变可选参数。
    
    返回
    ----------
    类型：list。每个参数带入 Function 执行后的返回值列表。与 MTParameters 的顺序一致。

    '''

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
        raise TypeError('参数集合 必须 为列表！设置类型：%s' % type(MTParameters))

    # 初始化线程数
    if THNumber == 'ALL_CPUS':
        THN = os.cpu_count()

    elif isinstance(THNumber, int):
        if THNumber > 0:
            THN = THNumber
        else:
            raise ValueError('线程数设置不正确！线程数必须大于 0 或为 ALL_CPUS！设置值：%s' % THNumber)
    else:
        raise TypeError('线程数设置不正确！线程数必须大于 0 或为 ALL_CPUS！设置值：%s' % THNumber)

    # 确认参数
    if len(MTParameters) == 0:
        raise ValueError('多线程参数不能为空列表！')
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