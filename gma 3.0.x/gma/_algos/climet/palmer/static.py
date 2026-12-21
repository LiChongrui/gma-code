# -*- coding: utf-8 -*-
'''Palmer 干旱指数的常数，以英寸水柱为单位。'''

## Palmer（1965）的固定全国持续因子，原文以 p、q 给出，
## 递推斜率 m = (1 - p) / q 与截距 b = p / q 由此得出。
PALMER_P = 0.897
PALMER_Q = 1.0 / 3.0

## 表层恰好持水一英寸，下层持其余的有效持水量；
## 因此总持水量不足一英寸时下层为空，而不是报错。
AWC_SURFACE = 1.0

## 气候特征值 K 的系数。
K_DEMAND = 1.5
K_OFFSET = 2.8
K_SHIFT = 0.5
K_SCALE = 17.67

## 递推的旱涝期判定阈值。强度超过 0.5 才算一期成立；
## 月距平 0.15 是有效湿润阈值，超过它仍算该期在加剧而非消退。
SPELL_THRESHOLD = 0.5
EFFECTIVE_MOISTURE = 0.15

## 自校准法取十个持续时长（月）作样本。
DURATION_WINDOWS = (3, 6, 9, 12, 18, 24, 30, 36, 42, 48)

## 持续因子拟合的湿、干两侧符号，向下传给分位与回归。
WET_SIGN = 1
DRY_SIGN = -1

## 拟合出的持续因子直线锚定在 PDSI = 4，即极端期的惯用界限。
PDSI_ANCHOR = 4.0

## 湿侧滑动和与 98% 分位之比超过该容差时按异常丢弃；干侧不做过滤。
EXTREME_PERCENTILE = 0.98
REASONABLE_TOLERANCE = 1.25

## 持续因子回归从尾部逐点剔除，直到带符号加权相关达到该容差，
## 至少保留四个点。
CORRELATION_TOLERANCE = 0.85
MIN_REGRESSION_POINTS = 4

## scPDSI 固定重标三趟，不迭代到不动点。
RESCALE_PASSES = 3

## 重标所用分位锚点，取自标定期的 PDSI。
RESCALE_DRY = 0.02
RESCALE_WET = 0.98

## 每英寸折合的毫米数，全包唯一允许做单位换算的地方。
MM_PER_INCH = 25.4

## 灌桶每月产出并按日历月累加的九个通量，顺序与主循环里的元组一致。
SUMMED_FLUXES = ("pre", "sp", "pet", "pl", "pr", "r", "tl", "et", "ro")
