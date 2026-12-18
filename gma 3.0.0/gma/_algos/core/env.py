# -*- coding: utf-8 -*-
## 自动生成边框时插入点数据
IntPointNumber = 500

## 工作空间
WorkSpace = '/vsimem/'

## 地理回调函数
GeoCallBack = None

## 使用 GDAL 警告
UseGDALWarnings = False # True

## 处理进度
AlgorithmProgress = lambda *args, **kwargs: None

## Numpy 运算栅格像素位置
PixOffset = 1 # 0：像素左上角，1：像素中心。

## SQL 运算
SQLAllowResultEmpty = True # 是否接受空的 SQL 结果

## error 处理
ErrorDataTypeToDefault = False # 是否将 GMA 错误值设置自动转换为默认值

## 系统资源利用
# MemoryLimit = None ## 最大内存限制
MaxPT = 1e+7 ## 单位执行周期最大数据计算量（个）

## jupyter 预览配置
JupyterShowMaxShape = [15, 13]

## 气候气象指数每次切片大小
ClimetSlice = 1000

RasterConfig = {
                'exchange.format': 'GTiff', ## 栅格数据交换格式
                'creation.options': 
                        {
                            'GTiff': 
                                {
                                    'COMPRESS': 'LZW',
                                    'BIGTIFF': 'YES'
                                    },
                        },
                'process.wrap': {},
                'process.translate': {},
                'process.vrt': {}, 
                'process.dem': {},
                }

VectorConfig = {
                'exchange.format': 'GPKG',  ## 矢量数据交换格式
                'creation.options': 
                        {
                            'ESRI Shapefile': 
                                {
                                    'ENCODING': 'UTF-8'
                                    }
                        },
                'process.translate': {},
                'overlay.options':  ## 叠加分析默认参数配置
                    [# 'SKIP_FAILURES=YES', 
                     # "PROMOTE_TO_MULTI=YES",
                     "USE_PREPARED_GEOMETRIES=NO",
                     "PRETEST_CONTAINMENT=YES",
                    ],
                }

## Carto 制图配置
Carto = {'autoscale': # gma 自动缩放
            {
                'expand': 0.05
                },
        'graticule': # gma 经纬网
            {
                'grid.lat_scale': 1.5, 
                'grid.lat_num_int_points': 500, 
                'grid.lon_scale': 1.5, 
                'grid.lon_num_int_points': 500,
                'grid.zorder': 1001,
                'tick.zorder': 1002,
                'outline.zorder': 1003,
                'lable.zorder': 1005
                },
        'raster': # gma 栅格
            {
                'pixel.zoom_limit': 8000000,  # 强制缩放像素限制
                },
        'label': # mpl 标注
            {
                'textcoords':'offset pixels', 
                'xytext':[(0, 0)], 
                'ha': 'center', 
                'va': 'center', 
                'zorder': 900
                },
        'border': # gma 地图框边框
            {
                'facecolor': 'none', 
                'zorder': 1004
                }, 
        'background': # gma 地图框边框
            {
                'edgecolor': 'none', 
                'zorder': -1000
                }, 
        'image': # mpl 图像
            {
                'interpolation': 'none', 
                'resample': False, 
                'zorder': None
                },
        'legend': # mpl 图例
            {
                'frameon': False
                }, 
        'sub_ax': # mpl 子图
            {
                'bounds': (0, 0, 1, 1), 
                'zorder': 1010
                }, 
         }


