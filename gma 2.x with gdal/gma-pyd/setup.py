# -*- coding: utf-8 -*-
from setuptools import setup, find_packages
import os, shutil
import platform
import warnings
warnings.filterwarnings("ignore")

name = 'gma'
version = '2.0.13.4'

if platform.system() == 'Linux':
    platforms = 'manylinux1_' + platform.machine().lower()
elif platform.system() == 'Windows':
    platforms = 'win_' + platform.machine().lower()
else:
    platforms = 'any'

# platforms = ['win_amd64']
license = 'MIT'
author = 'Li Chongrui'
author_email = '858998723@qq.com'
python_requires = ">=3.10"
url = 'http://gma.luosgeo.com/'
install_requires = ["pandas >= 2.0.0, <3", "numpy >= 1.24.0, <2", 
                    "scipy >= 1.14.0", "matplotlib >= 3.8.0"]
description = 'Geographic and Meteorological Analysis.'
with open('README.rst', 'r', encoding = 'utf-8') as long_des:
    long_description = long_des.read()

setup(name = name,
    version = version,
    packages = find_packages(exclude=['*.so']),
    platforms = platforms,
    license = license,
    author = author,
    url = url,
    author_email = author_email,
    python_requires = python_requires,
    install_requires = install_requires,
    description = description,
    long_description = long_description,
    include_package_data=True,
    )

shutil.rmtree('build')
shutil.rmtree('gma.egg-info')

Major, Minor = platform.python_version_tuple()[:2]
WHLFile = 'dist/%s-%s-py%s-none-any.whl' % (name, version, Major)

if os.path.exists(WHLFile):
    PythonV  = 'cp' + Major + Minor
    FinalName = WHLFile.replace('py'+ Major, PythonV).replace('none', PythonV).replace('any', platforms)
    if os.path.exists(FinalName):
        os.remove(FinalName)
    os.renames(WHLFile, FinalName)
    if os.path.exists(name):
        shutil.rmtree(name)
