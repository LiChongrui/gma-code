# -*- coding: utf-8 -*-
"""
系统交互操作。
"""
from ..core.iplib import os, glob

def FindPath(Path, EXT = None, Include = None, Exclude = None, Search = 'FILE'):

    '''【查找路径】。获取目标路径或路径集合下满足条件的所有文件夹和文件路径。'''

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
    import zipfile
    import warnings
    warnings.warn('This function will be removed in a future release!', 
                  category = DeprecationWarning, stacklevel=2)
    print(1)
    
    items = FindPath(Path, Search = 'ALL')
    if items == []:
        print('警告：输入路径下不包含任何文件或文件夹！')
    new_zip = zipfile.ZipFile(ZipFilePath, Mode, zipfile.ZIP_DEFLATED)

    if os.path.isdir(Path):
        new_zip.write(Path, Path.replace(os.path.dirname(Path), ''))

    for item in items:
        new_zip.write(item, item.replace(os.path.dirname(Path), ''))

def UnZip(ZipFilePath, OutPath):
    '''【解压缩】。解压缩 .zip 文件。'''
    import zipfile
    import warnings
    warnings.warn('This function will be removed in a future release!', 
                  category = DeprecationWarning)
    
    try:
        zip_fn = zipfile.ZipFile(str(ZipFilePath), "r")
    except:
        raise RuntimeError(f'{ZipFilePath} File exception or file does not exist!') from None
    namelist = zip_fn.namelist()
    for item in namelist:
        zip_fn.extract(item, OutPath)
