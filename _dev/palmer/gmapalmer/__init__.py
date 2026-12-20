# -*- coding: utf-8 -*-
"""
Palmer 干旱指数，为 gma.climet 开发。

这是独立开发副本，尚未并入 gma，也不从中导入任何东西，因此可以自由评审、测试
与修改而不动已安装的包。并入时只需改各模块里 numpy 的导入行。

当前只提供类，暂不提供函数式对外接口。
"""

from .palmer import PalmerBase, PalmersBase, ScpdsiBase

__all__ = ["PalmerBase", "PalmersBase", "ScpdsiBase"]
