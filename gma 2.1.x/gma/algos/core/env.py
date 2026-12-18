# -*- coding: utf-8 -*-
### 环境变量

## 工作空间
WorkSpace = '/vsimem/'

## 回调函数
CallBack = None 

## 矢量数据（已移除）
# VectorReadMode = 0 # 矢量读取方式。0:直读；1：创建副本读取
# VectorAllowVRT = False  ## 是否允许中间数据以 VRT 格式保存

## Numpy 运算栅格像素位置
PixOffset = 1 # 0：像素左上角，1：像素中心。

## SQL 运算
SQLAllowResultEmpty = False # 是否接受空的 SQL 结果

## error 处理
ErrorDataTypeToDefault = False # 是否将 GMA 错误值设置自动转换为默认值

## 系统资源利用
MemoryLimit = None ## 最大内存限制
MaxPT = 1e+7 ## 单位执行周期最大数据计算量（个）

## 地理处理参数配置
GeoConfig = {"VeFormat": 'GPKG',  ## 矢量数据交换格式
             "RaFormat": 'GTiff',   ## 栅格数据交换格式
             "VeOpenOpts": [], ## 矢量打开选项
             "RaTranOptions": [], ## 栅格转换选项
             }

## jupyter 预览配置
JupyterShowMaxShape = [15, 13]

## matplotlib 强制缩放像素限制
PlotRasterForcedZoomLimit = 4000000

############################################## 创建临时数据集
VectorOverlayOptions = ['SKIP_FAILURES=YES', "PRECISION=NO",  # 关闭坐标截断（默认可能截断到小数点后3位）
                        "USE_PREPARED_GEOMETRIES=YES",  # 使用优化算法
                        'OGR_GEOS_ALGORITHM=VALID', # 指定GEOS算法版本
                        'PRETEST_CONTAINMENT=YES', # 预先测试包含关系优化性能
                        "MAKE_VALID=YES",
                        "STREAMABLE=YES",
                        "PRECISION=NO",
                        "COORDINATE_PRECISION=8",]



