# -*- coding: utf-8 -*-

# SPEI：C0, C1, C2, d1, d2, d3
_SPEIC = 2.515517, 0.802853, 0.010328,1.432788, 0.189269, 0.001308

# Penman-Monteith：AS, BS, C
_ET0PM = 0.25, 0.5, 0.23

# 润平年月日数
class _MonthDays:
    
    Leap = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    Nonleap = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

# 切片计算数量
_Slice = 1000

# pearson3 分布 L矩估计法常量
c1 = 0.2906
c2 = 0.1882
c3 = 0.0442
d1 = 0.36067
d2 = -0.59567
d3 = 0.25361
d4 = -2.78861
d5 = 2.56096
d6 = -0.77045

# 已定义的分布
Distributions = ['Gamma', 'LogLogistic', 'Pearson3']

# Buishand 方法
BuishandM = ['Q', 'Range', 'LL Ration', 'U']
