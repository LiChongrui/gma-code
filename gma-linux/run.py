# -*- coding: utf-8 -*-
"""
为 Python 3.8 ~ 3.10 批量生成对应的 whl。
"""


import os
import subprocess
import tqdm
 

Tenv = tqdm.tqdm(total = 2)
# 编译
Tenv.set_description("Step 1：编译")
BuildPYD = ["python build_ext.py build_ext --inplace"]

EXT = subprocess.run(BuildPYD,
                      shell = True,
                      cwd = os.getcwd(),
                      stdout = subprocess.DEVNULL #subprocess.PIPE
                      )

Tenv.update(1)

# 生成 whl
Tenv.set_description("Step 1：打包")
WHLSetups = 'gma-so/setup.py'

BuildWHL = ["python setup.py bdist_wheel"]

WHL = subprocess.run(BuildWHL,
                      shell = True,
                      cwd = os.path.dirname(WHLSetups),
                      stdout = subprocess.DEVNULL)

Tenv.update(1)
Tenv.close()
