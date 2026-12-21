# -*- coding: utf-8 -*-
from setuptools import setup, find_packages
import os, shutil
import platform
import warnings
warnings.filterwarnings("ignore")

try:
    from setuptools.command.bdist_wheel import bdist_wheel as _bdist_wheel
except ImportError:
    from wheel.bdist_wheel import bdist_wheel as _bdist_wheel


class bdist_wheel(_bdist_wheel):
    '''gma 发布的是 CPython 编译出来的 .pyd，不是纯 Python 包。
    标为非纯包后，轮子文件名与 WHEEL 内的 Tag 都会是 cpXX-cpXX-win_amd64，
    文件按 platlib 打包，不再需要构建后再改文件名。'''
    def finalize_options(self):
        super().finalize_options()
        self.root_is_pure = False
        # 本包没有 ext_modules（.pyd 由 build_ext.py 预先编好），
        # 这里显式声明带扩展模块，安装方案才会走 platlib
        self.distribution.has_ext_modules = lambda: True


name = 'gma'
version = '3.0.6.3a1'

if platform.system() == 'Linux':
    platforms = 'manylinux1_' + platform.machine().lower()
elif platform.system() == 'Windows':
    platforms = 'win_' + platform.machine().lower()
else:
    platforms = 'any'

# platforms = ['win_amd64']
# PEP 639: an SPDX expression instead of the deprecated free text License field
license_expression = 'MIT'
license_files = ('LICENSE',)
author = 'Li Chongrui, Nie Xuemei'
author_email = '858998723@qq.com'
maintainer = 'Li Chongrui'
maintainer_email = '858998723@qq.com'
python_requires = ">=3.12"
install_requires = ["pandas >= 3.0.3", "numpy >= 2.4.1", 
                    "scipy >= 1.17.0", "matplotlib >= 3.10.8"]
description = 'Geographic and Meteorological Analysis.'
keywords = ('GIS, remote sensing, meteorology, geoscience, raster, vector, '
            'GDAL, CRS, cartography, spatial interpolation, climate indices')
classifiers = [
    'Development Status :: 5 - Production/Stable',
    'Intended Audience :: Science/Research',
    'Operating System :: Microsoft :: Windows',
    'Programming Language :: Python :: 3',
    'Programming Language :: Python :: 3.12',
    'Programming Language :: Python :: 3.13',
    'Programming Language :: Python :: 3.14',
    'Programming Language :: Python :: 3.15',
    'Topic :: Scientific/Engineering :: GIS',
    'Topic :: Scientific/Engineering :: Atmospheric Science',
]
project_urls = {
    'Homepage': 'http://gma.luosgeo.com/',
    'Documentation': 'http://gma.luosgeo.com/',
    'Source': 'https://github.com/LiChongrui/gma-code',
    'Changelog': ('https://github.com/LiChongrui/gma-code'
                  '/blob/main/CHANGELOG.md'),
    'Issues': 'https://github.com/LiChongrui/gma-code/issues',
}
with open('README.rst', 'r', encoding = 'utf-8') as long_des:
    long_description = long_des.read()

setup(name = name,
    version = version,
    packages = find_packages(exclude=['*.so']),
    platforms = platforms,
    license_expression = license_expression,
    license_files = license_files,
    author = author,
    author_email = author_email,
    maintainer = maintainer,
    maintainer_email = maintainer_email,
    python_requires = python_requires,
    install_requires = install_requires,
    description = description,
    keywords = keywords,
    classifiers = classifiers,
    project_urls = project_urls,
    long_description = long_description,
    long_description_content_type = 'text/x-rst',
    include_package_data=True,
    cmdclass = {'bdist_wheel': bdist_wheel},
    )

shutil.rmtree('build')
shutil.rmtree('gma.egg-info')

# 轮子文件名已由 bdist_wheel 按当前解释器生成（cpXX-cpXX-win_amd64），
# 打包结束后清掉中间的 gma 目录即可
if os.path.exists(name):
    shutil.rmtree(name)
