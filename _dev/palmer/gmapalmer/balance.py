# -*- coding: utf-8 -*-
"""
两层桶的水量平衡。

土壤分为容量固定的表层和盛放剩余可利用水量的底层。每月把降水与潜在蒸散灌入
这个桶，输出 Palmer（1965）需要的八个通量。表层在序列起点按田间持水量启动、
底层按其自身容量启动，这个初值会影响最初几年，也是需要预热期的原因。

这里的函数都是无状态的逐元素运算：含水量传入又传出，不在函数内保存。
"""

import numpy as np

from .static import AWC_SURFACE

def bottom_capacity(awc):
    '''底层可利用水量（英寸）

    总容量不足一个表层时，底层为空，而不是报错。
    '''
    return np.maximum(np.asarray(awc, dtype = float) - AWC_SURFACE, 0.0)

def recharge(p, pet, ss, su, awc, bot = None):
    '''把一个月降水与需求灌过桶（英寸）

    返回 (pl, et, tl, r, ro, sss, ssu)，即潜在失水、实际蒸散、总损失、补充、
    径流与月末的表层、底层含水量。两个分支对每个元素都算一遍再用 where 合并，
    使标量站点与空间块走同一条算术。
    '''
    if bot is None:
        bot = bottom_capacity(awc)

    p = np.asarray(p, dtype = float)
    pet = np.asarray(pet, dtype = float)
    ss = np.asarray(ss, dtype = float)
    su = np.asarray(su, dtype = float)

    capacity = bot + AWC_SURFACE
    zeros = np.zeros_like(p)

    ## 潜在失水：表层够就全给，不够按两层容量比例排干
    pl = np.where(ss >= pet, pet, np.minimum(ss + su, ((pet - ss) * su) / capacity + ss))

    ## 降水超过潜在蒸散：先补表层，余水下渗，超出剖面容量的部分产流
    excess = p - pet
    room = AWC_SURFACE - ss
    fits = (excess - room) < (bot - su)
    to_bottom = np.where(fits, excess - room, bot - su)
    runoff = np.where(fits, 0.0, excess - room - to_bottom)

    filled = excess > room
    r_recharge = np.where(filled, room + to_bottom, excess)
    sss_recharge = np.where(filled, AWC_SURFACE, ss + excess)
    ssu_recharge = np.where(filled, su + to_bottom, su)
    ro_recharge = np.where(filled, runoff, 0.0)

    ## 需求超过降水：先排表层，再排底层
    deficit = pet - p
    loss_bottom = np.minimum(su, (deficit - ss) * su / capacity)
    covers = ss >= deficit
    loss_surface = np.where(covers, deficit, ss)
    loss_under = np.where(covers, 0.0, loss_bottom)
    sss_evap = np.where(covers, ss - loss_surface, 0.0)
    ssu_evap = np.where(covers, su, su - loss_under)
    tl_evap = loss_surface + loss_under
    et_evap = p + loss_surface + loss_under

    wet = p >= pet

    return (
        pl,
        np.where(wet, pet, et_evap),
        np.where(wet, zeros, tl_evap),
        np.where(wet, r_recharge, zeros),
        np.where(wet, ro_recharge, zeros),
        np.where(wet, sss_recharge, sss_evap),
        np.where(wet, ssu_recharge, ssu_evap),
    )

def recharge_one(p, pet, ss, su, bot):
    '''单站一个月的水量平衡

    与 recharge 逐条对应；两处改动须同步。单站走标量，是因为逐月的 numpy 调用
    固定开销远大于运算本身。
    '''
    capacity = bot + AWC_SURFACE

    pl = pet if ss >= pet else min(ss + su, ((pet - ss) * su) / capacity + ss)

    ## 降水超过潜在蒸散：先补表层，余水下渗，超出剖面容量的部分产流
    excess = p - pet
    room = AWC_SURFACE - ss
    fits = (excess - room) < (bot - su)
    to_bottom = excess - room if fits else bot - su
    runoff = 0.0 if fits else excess - room - to_bottom

    if excess > room:
        r_value = room + to_bottom
        sss_value = AWC_SURFACE
        ssu_value = su + to_bottom
    else:
        r_value = excess
        sss_value = ss + excess
        ssu_value = su
        runoff = 0.0

    ## 需求超过降水：先排表层，再排底层
    deficit = pet - p
    loss_bottom = min(su, (deficit - ss) * su / capacity)
    covers = ss >= deficit
    loss_surface = deficit if covers else ss
    loss_under = 0.0 if covers else loss_bottom
    sss_evap = ss - loss_surface if covers else 0.0
    ssu_evap = su if covers else su - loss_under
    tl_evap = loss_surface + loss_under

    if p >= pet:
        return pl, pet, 0.0, r_value, runoff, sss_value, ssu_value

    return pl, p + loss_surface + loss_under, tl_evap, 0.0, 0.0, sss_evap, ssu_evap
