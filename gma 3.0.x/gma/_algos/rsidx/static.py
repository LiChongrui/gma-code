# -*- coding: utf-8 -*-
"""rsidx 的算法常数：缺测填充值与增强植被指数系数。"""

## 缺测填充值：指数结果中无效位置统一取该值
NODATA = -9999.0

## 增强植被指数系数：增益、红光、蓝光与偏移（Huete et al., 1997）
EVI_GAIN = 2.5
EVI_RED = 6.0
EVI_BLUE = 7.5
EVI_OFFSET = 1.0

## 土壤调整植被指数的默认土壤调节系数（Huete, 1988）
SAVI_L = 0.5

## 两波段增强植被指数系数：增益、红光与偏移（Jiang et al., 2008）
EVI2_GAIN = 2.5
EVI2_RED = 2.4
EVI2_OFFSET = 1.0
