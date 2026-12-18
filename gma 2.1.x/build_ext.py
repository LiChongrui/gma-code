# -*- coding: utf-8 -*-
"""
Created on Sat Nov 20 20:58:47 2021

@author: Suppe
"""

from setuptools import setup
from Cython.Build import cythonize
import glob
import os
import shutil

for pyd in glob.glob('gma/**/*.pyd', recursive=True):
    os.remove(pyd)
    
for tem in glob.glob('gma/**/__pycache__', recursive=True):
    shutil.rmtree(tem) 

if os.path.exists('gma/algos/dataio/extlib'):
    shutil.rmtree('gma/algos/dataio/extlib') 
    

# 编译其他文件为pyd
model_list = [f for f in glob.glob('gma/**/*[!_].py', recursive=True) if 'setup' not in f]
pyd_modules = cythonize(model_list, compiler_directives={'language_level': "3"})
setup(ext_modules=pyd_modules)


# 清理临时文件
if os.path.exists('build'):
    shutil.rmtree('build')
    
if os.path.exists('build-pyd'):
    shutil.rmtree('build-pyd')

c_files = glob.glob('gma/**/*.c', recursive=True)
for c in c_files:
    os.remove(c)    

# 重命名pyd文件，并将pyd文件其移动至 **-pyd 文件夹下对应位置
pyd_model_name = glob.glob('gma/**/*.pyd', recursive=True)
init_model_name = glob.glob('gma/**/__*__.py', recursive=True)
config_model_name = glob.glob('gma/**/*.luo', recursive=True)

# 剔除前次生成的-pyd文件夹下的.py文件
BuildFile = [f for f in pyd_model_name + init_model_name + config_model_name if '-pyd' not in f]

for pm in BuildFile:

    if '.pyd' in pm:
        NewName = pm.split('.')[0] + '.pyd'

        if os.path.exists(NewName):
            os.remove(NewName)
        os.renames(pm, NewName)
    else:
        NewName = pm

    FDir = NewName.split('\\')[0]
    pyd_Dir = FDir + '-pyd\\' + FDir

    NewLOC = NewName.replace(FDir, pyd_Dir)

    NewFolder = os.path.dirname(NewLOC)

    if os.path.exists(NewFolder) is False:
        os.makedirs(NewFolder)
        
    ## 移动或复制文件
    if os.path.exists(NewLOC):
        os.remove(NewLOC)
    if '__init__' in pm or '.luo' in pm:
        if 'extend' not in pm:
            shutil.copy(NewName, NewLOC)
    else:
        shutil.move(NewName, NewLOC)
        
## 复制资源文件
SourcePath = 'gma/map/data'
TargetPath = 'gma-pyd/gma/map/data'

shutil.copytree(SourcePath, TargetPath)


## 打包 gdal
import platform, sys

if platform.system() == 'Windows':
    
    TargetOSGEO = 'gma-pyd/gma/algos/dataio/extlib'
    
    Core = 'osgeo/core'
    shutil.copytree(Core, TargetOSGEO, dirs_exist_ok = True)
    
    ## 打包 gdal 的 python .pyd 文件
    Ind = 'py' + ''.join(sys.version.split('.')[:2])
    GDALpyd = f'osgeo/{Ind}'

    shutil.copytree(GDALpyd, TargetOSGEO, dirs_exist_ok = True)
    
## 为 __init__ 生成 pyc 文件
# import compileall

# py__init__s = glob.glob('gma-pyd/**/__init__.py', recursive=True)

# for init in py__init__s:
#     compileall.compile_file(init , legacy = True)
    
#     os.remove(init)
    
    
    
    
    
    