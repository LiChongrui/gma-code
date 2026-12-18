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

for tem in glob.glob('gma/**/__pycache__', recursive=True):
    shutil.rmtree(tem) 

if os.path.exists('gma/_algos/geo/extlib'):
    shutil.rmtree('gma/_algos/geo/extlib') 
    
if os.path.exists('gma/_lib'):
    shutil.rmtree('gma/_lib') 
    
for pyd in glob.glob('gma/**/*.pyd', recursive=True):
    os.remove(pyd)

## 编译其他文件为pyd
model_list = [f for f in glob.glob('gma/**/*[!_].py', recursive=True) if 'setup' not in f]
pyd_modules = cythonize(model_list, 
                        compiler_directives = {'language_level': "3",
                                               'binding': True, 
                                               'legacy_implicit_noexcept': True}
                        )
setup(ext_modules=pyd_modules)


# 重命名pyd文件，并将pyd文件其移动至 **-pyd 文件夹下对应位置
pyd_model_name = glob.glob('gma/**/*.pyd', recursive=True)
init_model_name = glob.glob('gma/**/__*__.py', recursive=True)

BuildFile = [f for f in pyd_model_name + init_model_name if '-pyd' not in f]

if os.path.exists('gma-pyd/gma'):
    shutil.rmtree('gma-pyd/gma')
    
for pm in BuildFile:

    new_folder = f'gma-pyd/{os.path.dirname(pm)}'
    if os.path.exists(new_folder) is False:
        os.makedirs(new_folder)  
    if '.pyd' in pm:
        bs, name = os.path.split(pm)
        new_loc = f"gma-pyd/{bs}/{name.split('.')[0] + '.pyd'}"
        if os.path.exists(new_loc):
            os.remove(new_loc)
        shutil.move(pm, new_loc)
    else:
        new_loc = f'gma-pyd/{pm}'
        shutil.copy(pm, new_loc)
        
## 复制资源文件
SourcePath = 'gma/_data'
TargetPath = 'gma-pyd/gma/_data'

shutil.copytree(SourcePath, TargetPath)

## 打包 gdal
import platform, sys

if platform.system() == 'Windows':
    
    target_lib = 'gma-pyd/gma/_lib'
    
    core = 'osgeo/core'
    shutil.copytree(core, target_lib, dirs_exist_ok = True)
    
    target_ext = 'gma-pyd/gma/_algos/geo/extlib'
    ## 打包 gdal 的 python .pyd 文件
    ind = 'py' + ''.join(sys.version.split('.')[:2])
    gdal_pyd = f'osgeo/{ind}'

    shutil.copytree(gdal_pyd, target_ext, dirs_exist_ok = True)
    
    
# 清理临时文件
if os.path.exists('build'):
    shutil.rmtree('build')
    
if os.path.exists('build-pyd'):
    shutil.rmtree('build-pyd')

c_files = glob.glob('gma/**/*.c', recursive=True)
for c in c_files:
    os.remove(c)        
    
    