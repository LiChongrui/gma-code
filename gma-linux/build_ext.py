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

for sh in glob.glob('**/*.so', recursive=True):
    os.remove(sh)

# 编译其他文件为pyd
model_list = [f for f in glob.glob('*/**/*[!_].py', recursive=True) if 'setup' not in f]
pyd_modules = cythonize(model_list, compiler_directives={'language_level': "3"})
setup(ext_modules=pyd_modules)

# 清理临时文件
if os.path.exists('build'):
    shutil.rmtree('build')

c_files = glob.glob('**/*.c', recursive=True)
for c in c_files:
    os.remove(c)

# 重命名pyd文件，并将pyd文件其移动至 **-pyd 文件夹下对应位置
pyd_model_name = glob.glob('**/*.so', recursive=True)
init_model_name = glob.glob('**/__*__.py', recursive=True)
config_model_name = glob.glob('**/*.luo', recursive=True)

# 剔除前次生成的-sh文件夹下的.py文件
BuildFile = [f for f in pyd_model_name + init_model_name + config_model_name if '-so' not in f]

for pm in BuildFile:

    if '.so' in pm:
        NewName = pm.split('.')[0] + '.so'

        if os.path.exists(NewName):
            os.remove(NewName)
        os.renames(pm, NewName)
    else:
        NewName = pm

    FDir = NewName.split('/')[0]
    pyd_Dir = FDir + '-so/' + FDir

    NewLOC = NewName.replace(FDir, pyd_Dir)

    NewFolder = os.path.dirname(NewLOC)

    if os.path.exists(NewFolder) is False:
        os.makedirs(NewFolder)

    if os.path.exists(NewLOC):
        os.remove(NewLOC)
    if '__init__' in pm or '.luo' in pm:
        if 'extend' not in pm:
            shutil.copy(NewName, NewLOC)
    else:
        shutil.move(NewName, NewLOC)
        
        
## 复制 shp 文件
SourcePath = 'gma/map/data'
TargetPath = 'gma-so/gma/map/data'

shutil.copytree(SourcePath, TargetPath)
