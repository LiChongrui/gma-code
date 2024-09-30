# -*- coding: utf-8 -*-
### 环境变量

## 工作空间
WorkSpace = '/vsimem/'

## 矢量数据读取方式
VectorReadMode = 0 # 0:直读；1：创建副本读取

## 是否允许中间数据以 VRT 格式保存
VectorAllowVRT = False 

## Numpy 运算栅格像素位置
PixOffset = 1 # 0：像素左上角，1：像素中心。

## 最大内存限制
MemoryLimit = None

## 回调函数
CallBack = None 

## 单位执行周期最大数据计算量（个）
MaxPT = 1e+7

## 地理处理参数配置
Config = {"VeFormat": 'GPKG',  ## 矢量数据交换格式
          "RaFormat": 'GTiff',   ## 栅格数据交换格式
          "VeOpenOpts": ['BULK_LOAD=YES', 'LAZY_LOADING=YES', 
                         'SKIP_FAILURES=YES', 'SPATIAL_INDEX=YES'], ## 矢量打开选项
          "TempFile": None,
          "RaTranOptions": []
          }
