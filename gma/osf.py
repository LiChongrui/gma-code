# -*- coding: utf-8 -*-
"""
系统交互操作。
"""

from gma.algorithm import interact as _osf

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

    return _osf.GetPath(Path, EXT = EXT, Include = Include, Exclude = Exclude, Search = Search)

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
    _osf.Zip(Path, ZipFilePath, Mode = Mode)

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
    _osf.UnZip(ZipFilePath, OutPath)

def DateSeries(StartDate, EndDate, DateDelta = 'D', Format = '%Y%m%d'):
    '''
    简介
    ----------
    【日期序列】。构造一个日期序列列表。

    参数
    ----------
    StartDate: str。初始日期。例如 '20200101'。

    EndDate: str。结束日期。例如 '20201231'。

    **可选参数
    ----------
    DateDelta = str。间隔日期，默认为天（'D'）。
    
    Format = '%Y%m%d'。日期序列格式。默认为 '%Y%m%d'。
    
    返回
    ----------
    类型：DatetimeIndex。
    
    *时间间隔*
    ----------
    D	天	
    M	月。默认提取 月 最后一天
    Y	年。默认提取年 最后一个月 最后一天
    A	年。默认提取最后一天，格式 （int）A-月份缩写
    T	分钟	
    S	秒
    W	周。格式 （int）W-星期缩写
    
    *日期序列格式*
    ----------
    %y	两位数的年份表示（00-99）
    %Y	四位数的年份表示（0000-9999）
    %m	月份（01-12）	
    %d	月内中的一天（0-31）
    %H	24小时制小时数（00-23）	
    %I	12小时制小时数（01-12）
    %M	分钟数（00-59）	
    %S	秒（00-59）
    %a	本地英文缩写星期名称	
    %A	本地英文完整星期名称
    %b	本地缩写英文的月份名称	
    %B	本地完整英文的月份名称
    %w	星期（0-6），星期天为星期的开始	
    %W	一年中的星期数（00-53）星期一为星期的开始
    %x	本地相应的日期表示	
    %X	本地相应的时间表示
    %Z	当前时区的名称	
    %U	一年中的星期数（00-53）星期天为星期的开始
    %j	年内的一天（001-366）	
    %c	本地相应的日期表示和时间表示
    '''

    return _osf.DateSeries(StartDate, EndDate, DateDelta = DateDelta, Format = Format)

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

        self._Rename = _osf.Rename(FilePath)

    def Modify(self, NewName):
        '''
        简介
        ----------
        【修改】。将原有文件（夹）名修改为新名。

        参数
        ----------
        NewName: str。新文件或文件夹名。

        '''
        self._Rename.Modify(NewName)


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

        self._Rename.Replace(OldString, NewString)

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
        self._Rename.Intercept(Start, Length)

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

    return _osf.MultiThreading(Function, MTParameters, THNumber = THNumber, Process = Process, *args, **kwargs)