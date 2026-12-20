# -*- coding: utf-8 -*-
"""
scPDSI 的自校准统计。

Wells、Goddard 与 Hayes (2004) 用站点自身拟合的持续因子取代 Palmer 的固定
全国值：对 10 个旱涝持续期分别取最极端的滚动 Z 和，过这 10 个点拟合一条
直线，再按“极端旱涝为 4”归一。

下面三处看着像错，其实不是：分位数取截断序统计而非插值，异常值只筛湿季
一侧，回归截距锚在最极端残差而非样本均值。三处都会改变拟合结果，故都保留。
"""

import math

import numpy as np

from .static import (
    CORRELATION_TOLERANCE,
    DURATION_WINDOWS,
    EXTREME_PERCENTILE,
    MIN_REGRESSION_POINTS,
    PDSI_ANCHOR,
    REASONABLE_TOLERANCE,
)

WET_SIGN = 1
DRY_SIGN = -1

def nan_safe_percentile(values, fraction, axis = None):
    '''自校准用的分位数：截断序统计，取到一个实际观测值

    不做相邻值插值——插值会改变校准所依赖的每一个比值；样本不足该名次时返回缺失。
    axis 给出时按该轴逐列取，站点整块自校准用。
    '''
    if not 0.0 <= fraction <= 1.0:
        raise ValueError("The percentile fraction must lie within [0, 1].")

    present = np.asarray(values, dtype = float)

    if axis is None:
        present = present[~np.isnan(present)]

        k = int(fraction * present.size)

        if k < 1 or k > present.size:
            return float("nan")

        return float(np.partition(present, k - 1)[k - 1])

    ## 缺失排在末尾，名次按有效样本数算
    ordered = np.sort(present, axis = axis)
    counts = np.sum(~np.isnan(present), axis = axis)
    ranks = (fraction * counts).astype(np.int64)

    usable = (ranks >= 1) & (ranks <= counts)
    picked = np.take_along_axis(ordered, np.clip(ranks - 1, 0, None)[np.newaxis, ...], axis = axis)[0]

    return np.where(usable, picked, np.nan)

def _highest_reasonable(sums):
    '''湿季一侧剔除异常后最极端的滚动和'''
    sums = np.asarray(sums, dtype = float)
    threshold = nan_safe_percentile(sums, EXTREME_PERCENTILE)

    positive = sums[sums > 0.0]

    if not positive.size:
        return 0.0

    ## 得分位所需样本不足时，公开实现让所有候选量通过
    if math.isnan(threshold):
        return float(np.max(positive))

    if threshold == 0.0:
        return 0.0

    kept = positive[positive / threshold < REASONABLE_TOLERANCE]

    if not kept.size:
        return 0.0

    return float(np.max(kept))

def _rolling_sums(z_values, window_length):
    '''持续期滚动和，缺测月不占窗口位置'''
    if window_length < 1 or not float(window_length).is_integer():
        raise ValueError("The rolling window length must be a positive integer.")

    series = np.asarray(z_values, dtype = float).reshape(-1)

    ## 缺测月直接抽掉，窗口便始终是连续的
    valid = series[~np.isnan(series)]

    if valid.size < window_length:
        raise ValueError(
            "The calibration period has only %d valid months, fewer than the %d the "
            "longest duration window needs." % (valid.size, window_length)
        )

    if window_length == 1:
        return valid

    return np.convolve(valid, np.ones(int(window_length)), mode = "valid")

def least_squares_fit(x, y, sign):
    '''自校准的适应性最小二乘

    从尾部逐点剔除，直到符号加权相关系数达到 0.85、最少保留 4 个点；截距锚在
    保留点中符号加权残差最极端的那一点，而不是样本均值。
    '''
    if sign not in (WET_SIGN, DRY_SIGN):
        raise ValueError("The spell sign must be 1 (wet) or -1 (dry).")

    abscissa = np.asarray(x, dtype = float).reshape(-1)
    ordinate = np.asarray(y, dtype = float).reshape(-1)

    if abscissa.size != ordinate.size:
        raise ValueError("The duration windows and the extreme sums must have the same length.")

    if abscissa.size < MIN_REGRESSION_POINTS:
        raise ValueError("Fitting needs at least %d points." % MIN_REGRESSION_POINTS)

    if not np.all(np.isfinite(abscissa)) or not np.all(np.isfinite(ordinate)):
        raise ValueError("The duration-factor fit received non-finite values.")

    ## 顺序累加，不用 ndarray.sum：numpy 的成对求和会重新结合加法，扰乱低位
    count = abscissa.size
    sum_x = sum_y = sum_x2 = sum_y2 = sum_xy = 0.0

    for index in range(count):
        this_x = float(abscissa[index])
        this_y = float(ordinate[index])

        sum_x += this_x
        sum_y += this_y
        sum_x2 += this_x * this_x
        sum_y2 += this_y * this_y
        sum_xy += this_x * this_y

    def covariance(n):
        ss_x = sum_x2 - (sum_x * sum_x) / n
        ss_y = sum_y2 - (sum_y * sum_y) / n
        ss_xy = sum_xy - (sum_x * sum_y) / n

        if not math.isfinite(ss_x) or not math.isfinite(ss_y) or ss_x <= 0.0 or ss_y <= 0.0:
            raise ValueError("The duration-factor fit has degenerate variance.")

        return ss_x, ss_y, ss_xy

    ss_x, ss_y, ss_xy = covariance(count)
    correlation = ss_xy / (math.sqrt(ss_x) * math.sqrt(ss_y))

    last = count - 1

    while sign * correlation < CORRELATION_TOLERANCE and last > MIN_REGRESSION_POINTS - 1:
        this_x = float(abscissa[last])
        this_y = float(ordinate[last])

        sum_x -= this_x
        sum_y -= this_y
        sum_x2 -= this_x * this_x
        sum_y2 -= this_y * this_y
        sum_xy -= this_x * this_y

        ss_x, ss_y, ss_xy = covariance(last)
        correlation = ss_xy / (math.sqrt(ss_x) * math.sqrt(ss_y))
        last -= 1

    slope = ss_xy / ss_x

    ## 截距锚在符号加权残差最极端的保留点上；没有残差比零更极端时，沿用 (x[0], 0)
    retained = last + 1
    max_residual = 0.0
    anchor_x = float(abscissa[0])
    anchor_y = 0.0

    for index in range(retained):
        residual = float(ordinate[index]) - slope * float(abscissa[index])

        if sign * residual > sign * max_residual:
            max_residual = residual
            anchor_x = float(abscissa[index])
            anchor_y = float(ordinate[index])

    return float(slope), float(anchor_y - slope * anchor_x)

def _extreme_of(sums, sign):
    '''一组滚动和里该符号的极端值

    干季直接取最负的滚动和，不筛；湿季先剔除异常值。这种不对称是公开流程的
    一部分。
    '''
    if sign == DRY_SIGN:
        return float(np.min(sums))

    return _highest_reasonable(sums)

def rolling_sums_by_window(z_values):
    '''十个持续期窗口的滚动和，湿干两侧共用一次'''
    series = np.asarray(z_values, dtype = float).reshape(-1)

    return [_rolling_sums(series, length) for length in DURATION_WINDOWS]

def duration_factors(z_values, sign, sums = None):
    '''一个站点的湿季或干季持续因子

    返回 (m, b)，即递推所消费的斜率与截距。调用方不能假定 m + b 为正：偏向
    反号的标定窗口可以把极值和压到零甚至翻转。
    '''
    if sign not in (WET_SIGN, DRY_SIGN):
        raise ValueError("The spell sign must be 1 (wet) or -1 (dry).")

    if sums is None:
        sums = rolling_sums_by_window(z_values)

    windows = np.array(DURATION_WINDOWS, dtype = float)
    extremes = np.array([_extreme_of(item, sign) for item in sums])

    slope, intercept = least_squares_fit(windows, extremes, sign)
    anchor = sign * PDSI_ANCHOR

    return slope / anchor, intercept / anchor

def rescale(z_values, dry_percentile, wet_percentile):
    '''scPDSI 的一趟归一

    锚点取标定期 PDSI 的低、高分位，各自映射到它所代表的极端值。锚点可以是逐站的
    一列，站点整块自校准用。
    '''
    ## 两个锚点必须落在零的两侧，比值才有限、也才分得开旱与涝
    if not np.all(
        np.isfinite(dry_percentile) & (np.asarray(dry_percentile) < 0.0)
        & np.isfinite(wet_percentile) & (np.asarray(wet_percentile) > 0.0)
    ):
        raise ValueError(
            "The calibration period produced invalid percentile anchors: the dry anchor "
            "must be negative and the wet anchor positive."
        )

    return np.where(
        z_values < 0.0,
        z_values * (-PDSI_ANCHOR / dry_percentile),
        z_values * (PDSI_ANCHOR / wet_percentile),
    )
