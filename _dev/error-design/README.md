# gma 异常体系设计

> 最终方案：**两层七类**。第一轮落地的三层十三类已整体替换，理由见第二节，
> 旧方案保留在文末附录备查。代码改动在 `_algos/core/error.py` 与 187 处调用点，
> 仍在 site-packages，未提交。
> 配套规范：`_dev/doc-style/README.md`、`_dev/module-template/README.md`。

## 一、结构

```
GMAError                库根，用户 except 的兜底
├── ParameterError      参数、调用方式、配置写错
├── FieldError          数据内容、字段名、类型、单位不对
├── SpatRefError        坐标系、投影、坐标变换
├── GeomError           几何本身非法或拓扑不成立
├── DriverError         文件、驱动、读写、格式打不开
└── LayerError          图层或数据集对象状态不允许该操作
```

七个类，两层。全部叶子直接继承 `GMAError`，不设中间层。

## 二、为什么砍掉中间层

第一轮的设计是 `GMAError → 包基类 → 场景类`，三层十三类。实测主流库后发现
两处偏离：

**层级比主流深一层。** 抽查七个库的异常结构：

| 库 | 异常类 | 统一根类 | 层级 |
|---|---:|---|---|
| numpy | 6（另 4 Warning） | 无 | 1 |
| pandas | 26（另 15 Warning） | 无 | 1 |
| matplotlib | 3（另 1 Warning） | 无 | 1 |
| PIL | 2（另 1 Warning） | 无 | 1 |
| shapely | 7（另 1 Warning） | `ShapelyError` | 2 |
| pyproj | 4 | `ProjError` | 2 |
| rasterio | 约 30 自建 + 16 个错误码映射 | `RasterioError` | 2 |

建统一根类的只有包装外部 C 库的那几个（shapely 包几何引擎、pyproj 包投影库、
rasterio 包栅格库），因为底层错误要统一翻译。纯 Python 库一律不建根类，直接
继承内建异常。gma 属第一类，根类保留；但七个库没有一个铺三层。

**中间层表达的是模块名。** `CoreError`、`GeoError`、`CartoError`、`SpmisError`、
`ClimetError`、`ArrmtError`、`RSVIError` 这七个包基类，作用等于把
`core`/`geo`/`carto`/`spmis`/`climet`/`arrmt`/`rsidx` 这些目录名再写一遍。而
出错位置在 traceback 里本来就有，用类型再编码一次是冗余。用户也不会写
`except GeoError` 去兜栅格、矢量、几何三类：要么兜根，要么兜具体叶。

**叶类原来是四套维度混装。** 旧方案的七个叶子中，`GeomError`、`SpatRefError`
按"错在哪类对象"命，`TranslateError` 按"错在什么操作"命，`DriverError` 按
"错在哪个组件"命，`FieldError`、`MethodError` 按"名字查不到"命。用户没法靠
直觉选。新方案统一成一套维度：**用户接住之后要改什么**。

## 三、类契约

| 类 | 什么时候抛 | 接住后做什么 |
|---|---|---|
| `GMAError` | 不直接抛 | 兜底，打日志、整体失败 |
| `ParameterError` | 取值越界、类型不对、形状不匹配、名字不在候选里 | 改调用参数 |
| `FieldError` | 输入为空、含缺测或非有限值、样本量不足、字段不存在 | 补数据或换字段 |
| `SpatRefError` | 坐标系定义解析失败、对象无坐标系、超出投影范围 | 换坐标系定义 |
| `GeomError` | 几何解析失败、几何为空或损坏、拓扑不成立 | 修几何 |
| `DriverError` | 文件打不开、驱动名不存在、驱动不支持该能力、读写失败 | 查文件与驱动能力表 |
| `LayerError` | 传错对象类型、只读图层写、空图层取范围、对象不是 gma 对象 | 换对象或先建可写副本 |

## 四、判定表

写 `raise` 之前查这张表，按"用户要改什么"倒推，而不是按"错在哪个文件"。

| 失败情形 | 用哪个类 |
|---|---|
| 数值越界、类型不对、枚举名不认识 | `ParameterError` |
| 两个数组 shape 不一致、波段数与协变量数不等 | `ParameterError` |
| 名字查找失败且能列出全部候选 | `ParameterError` |
| 调用了不支持的方法或选项组合 | `ParameterError` |
| 输入数组为空、含 NaN 或 Inf | `FieldError` |
| 样本量或序列长度不足，凑不够算法要求 | `FieldError` |
| 拟合发散、方差退化、算不出有效结果 | `FieldError` |
| 字段名不存在或字段里全是无效值 | `FieldError` |
| 坐标系解析不出来、对象没有坐标系 | `SpatRefError` |
| 几何文本解析不出来、几何为空 | `GeomError` |
| 文件打不开、读写失败、warp 失败 | `DriverError` |
| 驱动名不认识、驱动缺少该能力 | `DriverError` |
| 传进来的不是 gma 对象 | `LayerError` |
| 图层状态不允许（只读、空、已关闭） | `LayerError` |

两条易混的界线：

- **shape 不一致归 `ParameterError`，数据含 NaN 归 `FieldError`。** 前者改的是
  传参，后者改的是数据。
- **样本量不足归 `FieldError`。** 虽然表现上是"参数给少了"，但要解决得补数据，
  不是换个数字。

## 五、迁移

原七类 184 处按上表重新归类，另有三处非抛出位置跟着改：`core/units.py` 的
`from .error import CoreError`、`rsidx/utils.py` 的 `except ArrmtError`、
`etools.py` 文档示例里的类名。

| 原类 | 处数 | 去向 |
|---|---:|---|
| `ClimetError` | 76 | `ParameterError` 51，`FieldError` 25 |
| `SpmisError` | 37 | `ParameterError` 28，`FieldError` 6，`LayerError` 3 |
| `ArrmtError` | 23 | `ParameterError` 22，`FieldError` 1 |
| `CartoError` | 15 | `ParameterError` 7，`FieldError` 4，`LayerError` 3，`SpatRefError` 1 |
| `TranslateError` | 14 | `ParameterError` 7，`DriverError` 5，`LayerError` 2 |
| `CoreError` | 11 | `ParameterError` 8，`FieldError` 2，`DriverError` 1 |
| `RSVIError` | 5 | `ParameterError` 4，`FieldError` 1 |
| `MethodError` | 3 | `ParameterError` 3 |

迁移后全库 268 处自定义抛出点的分布：

| 类 | 处数 |
|---|---:|
| `ParameterError` | 167 |
| `FieldError` | 50 |
| `GeomError` | 18 |
| `LayerError` | 15 |
| `DriverError` | 11 |
| `SpatRefError` | 7 |

`ParameterError` 占六成，与主流库一致：用法错误本来就是最大的一类。
pandas 的全部异常里 `ValueError` 系也占大头。

## 六、验收

| 项 | 结果 |
|---|---|
| 全库编译 | 通过，无语法错误 |
| 旧类名残留 | 代码 0 处（注释与文档里的 6 处已同步） |
| 层次断言 | 6 个叶子全部直接继承 `GMAError` |
| `error.__all__` | 7 个名字 |
| 公开层 Error 名字 | `gma` / `gio` / `driver` / `crs` 全为 0 |
| 真实触发 | 打不开文件与未知驱动 → `DriverError`；坏几何 → `GeomError`；含缺测 → `FieldError`；起始年类型错 → `ParameterError` |
| gio 回归 | 25 / 25 |

有一处边界：`Dataset.to_crs('非法字符串')` 报的是 `DriverError`（"找不到坐标
操作"），不是 `SpatRefError`。原因是非法定义交给坐标变换时底层才报错，报错
文本无法与"文件问题"区分。这属于既有行为，未改。

## 七、遗留

1. 26 处内建异常未动：`ValueError` 13、`NotImplementedError` 7、
   `RuntimeError` 2、`IndexError` 2、`AttributeError` 1，另 1 处是
   `raise _explain_dll_error_(...)` 的辅助函数。`NotImplementedError` 全是
   抽象方法占位，属正常；`geodatabase.py` 的 `ValueError`/`IndexError` 与
   `core/gdata.py` 的 `AttributeError` 属 Python 容器与属性协议，改了会破坏
   `in`、迭代与 `hasattr`。其余分属 climet、geo、spmis，是"用包级异常还是
   `ParameterError`"的口径问题。
2. 消息文案未统一带对象标识。`Result is empty!` 这类仍缺"实际取值"。
3. 没有 Warning 体系。主流库的 Warning 常占一半数量，gma 现在只有 Error。

## 八、公开出口：不提供

**异常不做公开接口。** 异常类只存在于 `gma._algos.core.error`，`gma`、`gio`、
`driver` 等公开模块里不出现任何 Error 名字，也不新增 `gma.error`。

理由：

1. 异常不是用户主动 import 的东西，是"出事时被接住"的东西。调用方写
   `except Exception` 已经够用。
2. 一旦公开，类名、层次、消息格式都成了 API 承诺，以后合并或增删字段都要走
   废弃流程。
3. 公开面越小越好。每多一个公开名字，站点要写一页、文档要维护、版本要兼容。

这条约束适用于全库：**任何公开模块都不得转出异常类**，包括 `gio`、`driver`、
`crs`、`const`、`etools`、`sample_data` 以及以后新增的模块。

## 附录：第一轮方案（已废弃）

第一轮按"三层封顶"落地过 13 个类加 1 个别名：

```
GMAError
├── CoreError
├── GeoError
│   ├── GeomError / SpatRefError / TranslateError / DriverError
│   ├── FieldError / MethodError / LayerError / ParameterError
├── CartoError（PlotError 别名）
├── SpmisError / ArrmtError / ClimetError / RSVIError
```

废弃原因见第二节：比主流多一层，中间层等于模块名，叶子混了四套维度。
如果将来想看这轮的过程数据（286 处分布、裸 `GeoError` 的 17 处去向），
在 git 历史里查本文旧版本。
