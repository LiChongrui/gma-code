# -*- coding: utf-8 -*-
## 自动生成边框时插入点数据
IntPointNumber = 500

## 工作空间
WorkSpace = '/vsimem'

## 地理回调函数
GeoCallBack = None

## 使用 GDAL 警告
UseGDALWarnings = False # True

## 处理进度
AlgorithmProgress = lambda *args, **kwargs: None

## Numpy 运算栅格像素位置（移除，统一按照像素中心处理）
# PixOffset = 1 # 0：像素左上角，1：像素中心。

## SQL 运算
SQLAllowResultEmpty = True # 是否接受空的 SQL 结果

## error 处理
ErrorDataTypeToDefault = False # 是否将 GMA 错误值设置自动转换为默认值

## 系统资源利用
# MemoryLimit = None ## 最大内存限制
MaxPT = 1e+6 ## 单位执行周期最大数据计算量（个）

## jupyter 预览配置
JupyterShowMaxShape = [15, 13]

## 气候气象指数每次切片大小
ClimetSlice = 1000

## 数组邻域运算配置
Arrmt = {'filter.block_size': 1e8,     # 分块运算单块的最大元素数
         }

Interp = {'res_ratio': 0.1,           # 未给分辨率时取范围短边的比例
          ## 反距离权重
          'idw.zero_distance': 1.0e-7,   # 查询点与站点重合时的替代距离
          ## 自然邻域
          'nn.ring_depth': 4,            # 邻域三角形搜索环数
          'nn.chunk': 10000,             # 单批处理的格点数
          ## ANUSPLIN
          'anusplin.n_knots': 150,       # 薄板样条节点数
          'anusplin.rho0_2d': 1.0,       # 平面 GCV 起点基准
          'anusplin.rho0_3d': 1.0e-3,    # 球面 GCV 起点基准
          'anusplin.lmax': 400,          # 球面核级数截断阶
          ## 克里金
          'krige.eps': 1.0e-10,           # γ 与尺度判零阈值
          'krige.n_lags': 6,              # 实验变差函数分箱数
          'krige.var_weight': False,      # 变差拟合是否加权
          'krige.var_seed': 0,            # 样本抽样随机种子
          'krige.range_upper': 2.0,       # Range 上界相对最远 lag 的倍数
          'krige.gamma_global_n': 2000,   # γ 用全局矩阵的样本数阈值
          'krige.chunk_mb': 16,           # 批量求解单批张量内存上限（MB）
          'krige.bin_chunk': 1 << 20,     # 变差统计分箱单次处理点对数
          'krige.anisotropy_scaling': 1.0,  # 各向异性缩放
          'krige.anisotropy_angle': 0.0,    # 各向异性角
          }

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
        'vector': # gma 矢量
            {
                'default.polygon.facecolors': '#BED2FF', 
                'default.polygon.edgecolors': '#B2B2B2', 
                'default.line.edgecolors': '#5F7FA6', 
                'default.line.facecolors': 'none', 
                'classed.method': 'quantile',  # 分级方法：quantile/equal/jenks/unique
                'classed.k': 5,  # 默认分级数
                'classed.cmap': 'YlOrRd',  # 默认分级色带
                'classed.max_levels': 12,  # 分类字段的类别数上限，超出提示图例过长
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
                'zorder': 900, 
                'avoid.radii': (1.0, 2.0),  # 避让候选半径，单位为字号
                'avoid.padding': 1.0,  # 避让判交叠时包围盒外扩的像素余量
                'avoid.dedupe': 2.0,  # 锚点重合判定的像素格边长，0 表示不去重
                'avoid.cell': 64.0,  # 占位索引的格子边长（像素），只影响速度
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


