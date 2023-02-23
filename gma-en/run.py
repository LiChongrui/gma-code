# -*- coding: utf-8 -*-
"""
为 Python 3.8 ~ 3.11 批量生成对应的 whl。
"""

import os
import subprocess
import glob
import tqdm
import sysconfig

PowerShell = r"%windir%\System32\WindowsPowerShell\v1.0\powershell.exe"

AnacondaPath = sysconfig.get_config_vars('base')[0]
CondaHook = r"%s\shell\condabin\conda-hook.ps1;" % AnacondaPath

APP = [PowerShell, "-ExecutionPolicy", "ByPass", "-NoExit", "-Command", CondaHook]

# 获取所有环境
ENVInfo = subprocess.Popen(APP + [f"conda activate {AnacondaPath};", "conda env list"],
                           shell = True,
                           cwd = os.getcwd(),
                           stdout = subprocess.PIPE,
                           universal_newlines=True).communicate()[0]

ENVs = [env.split()[0] for env in str(ENVInfo).split('\n')[2:-2]]

Tenv = tqdm.tqdm(ENVs)
for env in Tenv:
    Tenv.set_description(f"当前环境 {env}：编译")
    
    # 编译
    BuildPYD = [f"conda activate {env};",
                "python build_ext.py build_ext --inplace"]

    EXT = subprocess.run(APP + BuildPYD,
                          shell = True,
                          cwd = os.getcwd(),
                          stdout = subprocess.DEVNULL #subprocess.PIPE
                          )
    
    Tenv.set_description(f"当前环境 {env}：打包")
    
    # 生成 whl
    WHLSetups = glob.glob('**/setup.py', recursive = True)

    for WHLS in WHLSetups:
        
        BuildWHL = [f"conda activate {env};",
                    "python setup.py bdist_wheel"]

        WHL = subprocess.run(APP + BuildWHL,
                              shell = True,
                              cwd = os.path.dirname(WHLS),
                              stdout = subprocess.DEVNULL)


