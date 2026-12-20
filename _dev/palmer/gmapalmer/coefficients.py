# -*- coding: utf-8 -*-
"""
CAFEC 系数、气候特征量 K 与水分距平 Z。

这些都是标定期逐日历月的统计量：只用标定期拟合一次，再套用到整条序列，这才
使得 1950 年的值与 2020 年的值可比。

有一处与 Palmer 书中的公式不同，是有意为之：潜在径流系数的分母取土壤总含水
量，而非总潜在径流。这是 NCEI 的 pdi.f 血缘定义，所有已发布的 PDSI 序列都建立
在它之上，复现它才是目的。
"""

import numpy as np

from .static import K_SCALE

def cafec_ratio(numerator, denominator, both_zero = 1.0):
    '''两个水量平衡求和项之比，得到一个 CAFEC 系数

    两个和都为零的月份没有贡献，系数退回中性值而不是 0 除 0。中性值分项而异：
    蒸散、补充、径流取 1，损失取 0。
    '''
    denominator_nonzero = denominator != 0

    with np.errstate(divide = "ignore", invalid = "ignore"):
        ratio = numerator / denominator

    return np.where(denominator_nonzero, ratio, np.where(numerator == 0, both_zero, 0.0))

def cafec_coefficients(etsum, petsum, rsum, prsum, rosum, spsum, tlsum, plsum):
    '''四个 CAFEC 系数（alpha, beta, gamma, delta），逐日历月'''
    alpha = cafec_ratio(etsum, petsum)
    beta = cafec_ratio(rsum, prsum)
    gamma = cafec_ratio(rosum, spsum)
    delta = cafec_ratio(tlsum, plsum, both_zero = 0.0)

    return alpha, beta, gamma, delta

def moisture_demand_ratio(petsum, rsum, rosum, psum, tlsum):
    '''平均水分需求与平均水分供给之比 T，逐日历月'''
    return (petsum + rsum + rosum) / (psum + tlsum)

def cafec_precipitation(alpha, beta, gamma, delta, pet, pr, sp, pl):
    '''CAFEC 降水，即维持水分在常年水平所需的降水量（英寸）'''
    return alpha * pet + beta * pr + gamma * sp - delta * pl

def k_factors(dbar, kprime):
    '''归一化后的气候特征量 K，逐日历月

    归一化使 12 个月的权重合计为一个单位的严重程度，Palmer 的固定持续因子才能
    在沙漠与雨林里表达同一件事。
    '''
    return K_SCALE * kprime / np.sum(dbar * kprime, axis = 0)
