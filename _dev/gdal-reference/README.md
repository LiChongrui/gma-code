# gma 与 GDAL 的引用关系：现状与优化方案

> 只做设计与测绘，不含代码改动。定档后再动 `_algos/geo/`。
> 配套：`_dev/error-design/README.md`（异常归类）、`_dev/module-template/README.md`。
> **第二轮设计见同目录 `design-v2.md`**：在 `_ffi` 内做语义包装，使业务层不再出现 `C.xxx`。

## 一、结论

现在不是"引用错了"，是**同一批 C 函数有四种进入方式，且没有一条被明确规定为唯一通道**：

| 形态 | 处数 | 特征 |
|---|---:|---|
| `self._xfun_(ggdal.F, ...)` | 153 | 句柄前置，内部转 `call_gdal_fun`，查错误 |
| `call_gdal_fun(ggdal.F, handle, ...)` | 16 | 显式，查错误 |
| `ggdal.F(self._h, ...)` | 21 | 带句柄裸调，**不查错误** |
| `ggdal.F(...)` | 48 | 无句柄裸调，多数是全局配置 |

七个类各写了一套包装方法，五种命名，其中 `_ffun_` 在两个文件的不同类里重名。

方案推荐 **B 档：建唯一通道模块，先只统一形态、不改错误判定阈值**，改动 69 处调用点加 7 个包装方法，行为不变。

## 二、现状测绘

### 2.1 唯一入口

`_algos/geo/__init__.py:16`：

```python
try:
    from . import _core as ggdal
except ImportError as _error:
    from ._deps import _explain_dll_error_
    raise _explain_dll_error_(_error) from None
```

`_core` 是随包编译的 C 扩展（2.7 MB，四个 Python 版本各一份），底层是 `gma/_lib/gdal.dll`（25 MB）与 GEOS。它不是 `osgeo`，全库没有任何 `import gdal` / `from osgeo import`，所有 GDAL 能力都经 `_core` 导出的**扁平函数**进来，命名形如 `Dataset_GetRasterBand`、`SpatialReference_ImportFromEPSG`、`Geometry_GetPoints`。

`ggdal` 是 `g + gdal` 的缩写，与真实包名 `gdal` 只差一个字母，读代码时容易误认。

### 2.2 规模

| 文件 | 调用处 | 主要对象 |
|---|---:|---|
| `geo/geometry.py` | 75 | Geometry |
| `geo/base.py` | 41 | 全局配置与错误状态 |
| `geo/crs.py` | 48 | SpatialReference、CoordinateTransformation |
| `geo/dataset.py` | 46 | Dataset、Band |
| `geo/layer.py` | 36 | Layer |
| `geo/field.py` | 28 | FieldDefn、FeatureDefn |
| `geo/warp.py` | 13 | 命令行式工具 |
| `geo/geodatabase.py` | 10 | Dataset（矢量） |
| `geo/feature.py` | 9 | Feature |
| `geo/driver.py` | 7 | Driver |
| **合计** | **328** | **288 个不同函数名** |

### 2.3 包装方法：七套，五种命名

| 类 | 方法 | 位置 |
|---|---|---|
| `Dataset` | `_dfun_` / `_dfun_to_dataset_` / `_dfun_to_band_` | `dataset.py:1120` |
| `CoordinateReferenceSystem` | `_cfun_` / `_cfun_to_crs_` | `crs.py:406` |
| `Geometry` | `_gfun_` / `_gfun_to_geom_` | `geometry.py:282` |
| `Feature` | `_ffun_` / `_ffun_to_feature_` | `feature.py:138` |
| `FieldTypes` | `_ffun_` | `field.py:91` |
| `FieldType` | `_ffun_` | `field.py:205` |
| `Layer` | `_lfun_` / `_lfun_with_error_code_` | `layer.py:3101` |

七个定义体几乎相同，都是 `call_gdal_fun(func, self._xxx, *args, **kwargs)`。`_ffun_` 在两个类里重名，读调用点时无法从名字判断是 Feature 还是 Field。

### 2.4 两套错误码表

| 表 | 位置 | 键 | 用途 |
|---|---|---|---|
| `geom_error_info` | `base.py:195` | 1–9 | OGRErr 返回码 |
| `vector_tranlate_info` | `base.py:206` | 2–4 | 矢量转换结果码 |

另有 GDAL 全局错误状态，由 C 侧导出三个函数 `error_reset`、`get_last_error_msg`、`get_last_error_code`，`call_gdal_fun` 靠它判断 `code in (3, 4)` 抛错。三个表/状态之间没有统一入口。

### 2.5 全局副作用

`base.py:373` 起在 import 时执行：

```python
ggdal.PushErrorHandler('CPLQuietErrorHandler')     # 静默所有 GDAL 报错
ggdal.SetConfigOption('GDAL_CONTINUE_ON_ERROR', 'YES')
...共 13 条 SetConfigOption
```

两条合起来的效果：**GDAL 不打印错误、遇错继续跑**，错误只能靠 Python 侧主动查 last error 才知道。没走包装的 21 处带句柄裸调因此完全静默，失败表现为返回值是 `None`，错误在下游一两层后以 `NoneType` 或空结果的形式出现。

### 2.6 影子对象判定

十个 `_to_*_shadow_` 转换函数（Dataset、Band、Layer、Geometry、Feature、FieldTypes、FieldType、Driver、GeoDatabase、CRS），判定方式靠字符串匹配：

```python
if 'OGRGeometryShadow *' in data.__repr__():
    return data
```

`__repr__()` 每次都要构造字符串，且依赖底层对象的 repr 文案，扩展升级就可能失效。

## 三、七个问题

按影响排序，前三个是结构性的，后四个是可维护性。

**P1 没有唯一通道。** 328 处调用有四条路径（三形态加裸调），新人无法判断该用哪条，评审也无法判断某处漏没漏检查。

**P2 21 处带句柄裸调静默吞错。** 在 `CPLQuietErrorHandler` 与 `GDAL_CONTINUE_ON_ERROR=YES` 下，这类调用失败不报错，只返回 `None`。分布：`geodatabase.py` 9、`dataset.py` 7、`driver.py` 2、`layer.py` 2、`geometry.py` 1。

**P3 包装方法重复七次。** 同构代码 7 份，命名 5 套，`_ffun_` 重名。改一处错误策略要改七处。

**P4 错误判定分散在两套码表加一个全局状态。** 调用点有时查 `geom_error_info`，有时靠 `call_gdal_fun`，有时不查。

**P5 别名不可读。** `ggdal` 与 `gdal` 易混，`_core` 这个名字也看不出是 GDAL 绑定层。

**P6 影子对象判定靠 repr。** 脆弱且每次构造字符串。

**P7 全局状态不可重入。** 错误状态是进程级单例，多线程并发调用会互相覆盖 last error。

## 四、目标结构

```
业务模块（dataset / layer / geometry / crs / field / feature / driver / warp）
        │  只 import 四个函数
        ▼
_algos/geo/_ffi.py          唯一通道
   call()          无句柄调用，查 last error
   call_handle()   带句柄调用，查 last error
   call_ogre()     返回 OGRErr 码的调用，非 0 抛错
   to_handle()     影子对象转换
        │
        ▼
_algos/geo/_core.pyd        私有 GDAL / GEOS 绑定
```

规矩三条：

1. `_core` 只在 `_ffi.py` 里 import 一次，其他文件不得出现 `_core`。
2. 业务模块不得直接写 `ggdal.Xxx(`，只能经 `_ffi` 的四个函数。
3. 错误判定阈值集中在 `_ffi`，调用点不再自行判断返回码。

## 五、三档方案

### A 档：只改名字（零风险，不解决 P1/P2/P3）

1. `from . import _core as ggdal` 改为 `from . import _core as gdal_c`，目前 328 处引用全部改写成 `gdal_c.`。
2. 七个 `_xfun_` 统一改名为 `_call_`，`_ffun_` 的重名靠类区分。

改动 328 处加 7 个定义，纯文本替换。问题只解决 P5，`_ffun_` 重名消失，但四条通道照旧。

### B 档：建唯一通道（推荐）

在 A 档基础上，新增 `_algos/geo/_ffi.py`，把"进 C 层"和"判错误"收进四个函数：

```python
# _algos/geo/_ffi.py
'''gma 与私有 GDAL 之间的唯一通道。'''

from . import _core

# 函数命名空间：288 个扁平函数名都挂在这里，业务层经 C 取用
C = _core

def call(fun, *args, **kwargs):
    '''调用无句柄函数，检查 GDAL 全局错误状态。'''

def call_handle(handle, fun, *args, **kwargs):
    '''调用带句柄函数，句柄作为第一个参数。'''

def call_ogre(handle, fun, *args, **kwargs):
    '''调用返回 OGRErr 码的函数，码非 0 时抛错。'''

def to_handle(data, kind, exact = False):
    '''把 gma 对象还原成 C 句柄，kind 取 dataset/band/layer/geometry/...。'''
```

业务模块的 import 从

```python
from . import (error, gdata, tools, ggdal, env)
```

改为

```python
from . import (error, gdata, tools, env)
from ._ffi import C, call, call_handle, call_ogre, to_handle
```

调用从

```python
band = self._dfun_to_band_(ggdal.Dataset_GetRasterBand, bid)
```

改为

```python
band = call_handle(self._dataset, C.Dataset_GetRasterBand, bid)
```

`C` 是 `_core` 命名空间的别名，函数名照旧写，只换前缀。这样业务层不必逐条 re-export
288 个函数，也不用把函数名写成字符串。

**关键约束：B 档只改形态，不改"哪些点检查、哪些不检查"。** 现在走包装的 169 处继续检查，现在裸调的 69 处中：

| 类别 | 处数 | 处理 |
|---|---:|---|
| 全局配置（`SetConfigOption`、`PushErrorHandler`、`Unlink`、`GetDriverByName` 等） | 48 | 保留裸调，但改经 `_ffi.call()` 走同一出口，错误按"非致命只告警"处理 |
| 带句柄裸调 | 21 | 改为 `_ffi.call_handle()`，**错误检查级别与原来一致**（原来不抛的仍不抛，只统一出口） |

第 2 行要特别说明：这些点原来静默，补上检查会让原本能跑过去的路径开始抛错，属于行为变化。所以 B 档拆成两步：

- **B1**：只统一出口，`_ffi.call_handle` 在这些点用"只记录不抛"模式（`strict = False`），行为与现在完全一致。
- **B2**（独立一轮，需单独批准）：把 21 处的 `strict` 逐个评估改为 `True`，跑全量回归看有没有原本静默的失败浮出来。

### C 档：对象层封装（不推荐现在做）

为 Dataset、Band、Layer、Geometry、Feature、CRS 各建一个包装类，业务层完全不写 `_ffi.` 前缀，只调 `ds.get_band(i)`。这套东西实际上已经存在（就是现在的 `Dataset`、`Layer` 等类），再做一层等于把现有类拆成"接口 + 实现"两半，收益抵不上改动量。

## 六、B 档执行顺序

每步做完跑一次 gio 回归（现有 25 项），通过再进下一步。

| 步 | 内容 | 改动量 | 风险 |
|---|---|---:|---|
| 1 | 新建 `_ffi.py`，`_core` 只在此 import，`geo/__init__.py` 暂留 `ggdal` 兼容 | 1 文件新增 | 无 |
| 2 | 七个 `_xfun_` 改为转 `_ffi.call_handle`，名字保留 | 7 处定义 | 无 |
| 3 | 21 处带句柄裸调改 `_ffi.call_handle(strict = False)` | 21 处 | 无（B1） |
| 4 | 48 处无句柄裸调改 `_ffi.call()`，配置类保留直调 | 48 处 | 低 |
| 5 | 十个 `_to_*_shadow_` 转 `_ffi.to_handle`，名字保留为别名 | 10 处定义 | 低 |
| 6 | 业务 import 去掉 `ggdal`，`geo/__init__.py` 删除导出 | 10 文件 | 中 |
| 7 | 全库搜 `ggdal.`，应为 0（`_ffi.py` 内除外） | 验收 | — |

第 6 步是唯一的破坏点：删掉 `ggdal` 导出后，任何还写 `from . import ggdal` 的文件会 import 失败。所以第 6 步前必须先跑第 7 步的静态检查。

## 七、明确不改的东西

以下四项属于既有行为，不在本方案内，需要单独决策：

1. **`CPLQuietErrorHandler` 与 `GDAL_CONTINUE_ON_ERROR=YES`。** 这两个决定了"错误静默 + 遇错继续"，是 P2 的根源。改成 `CPLDefaultErrorHandler` 会让 GDAL 开始往 stderr 打印，用户会看到大量底层输出，属产品级决策。
2. **`code in (3, 4)` 的阈值。** 现在是"警告级不抛、失败级抛"。放宽或收紧都会改变用户可见行为。
3. **两套码表合并。** `geom_error_info` 与 `vector_tranlate_info` 的键有交集但含义不同，合并需要先统一语义。
4. **线程安全。** 错误状态是进程级单例，要做线程局部化必须改 C 扩展，超出本轮范围。

## 八、收益估算

| 指标 | 现状 | B 档完成后 |
|---|---:|---:|
| 进 C 层的路径 | 4 条 | 1 条 |
| `_core` / `ggdal` import 点 | 1（`geo/__init__.py`）+ 10 文件引用 | 1 处（`_ffi.py`） |
| 包装方法定义 | 7 份 / 5 种命名 / 1 处重名 | 1 份（`_ffi` 四个函数） |
| 错误判定散点数 | 调用点各自判断 + `call_gdal_fun` | 全部在 `_ffi` |
| 影子对象判定 | 10 份，repr 字符串匹配 | 1 份 |

代码行数不会明显减少，减少的是"同一个动作有多少种写法"。

## 九、统一后的调用形态（2026-12-21 落地）

上一版只把 `ggdal` 搬进 `_ffi` 并改名 `C`，句柄仍由调用点自己拼，所以"同一动作两种写法"没变：`self._dfun_(C.X)` 查错、`C.X(self._dataset)` 不查错，二者混用。这一版改的是形态本身。

**四种写法，互不重叠**

| 场景 | 写法 | 句柄从哪来 | 查错 |
|---|---|---|---|
| 操作自己的句柄 | `self._call_(C.Dataset_GetRasterBand, i)` | `HandleMixin` 按 `_handle_attr` 注入 | 是 |
| 需要检查 OGR 返回码 | `self._call_code_(C.Layer_CreateField, ...)` | 同上 | 是，且查码表 |
| 操作别的对象的句柄 | `call_handle(handle, C.Dataset_GetDriver)` | 调用方传入 | 是 |
| 无句柄的全局函数/构造器 | `call(C.new_SpatialReference)` | 无 | 视情况 |
| 模块级函数包装 | `warp_to_ds(...)`（`gdal_fun_decorator`） | 调用方传参 | 是 |

**关键改动**

1. `_ffi.HandleMixin` 提供 `_call_` / `_call_code_`，句柄由 `_handle_attr` 注入。十二个类各声明一行：`CoordinateReferenceSystem._crs`、`Dataset._dataset`、`Band._band`、`Feature._feature`、`FieldTypes._ftypes`、`FieldType._ftype`、`Geometry._geom`、`Layer._layer`、`GeoDatabase._geodatabase`、`Driver._driver`、`ColorTable._ct`、`CoordinateTransformation._tran`。
2. 七个不同名字的包装方法 `_dfun_` / `_bfun_` / `_cfun_` / `_gfun_` / `_lfun_` / `_ffun_`（两处重名）全部删除，统一为 `_call_`；`_lfun_with_error_code_` 删除，统一为 `_call_code_`。174 处调用点跟着改名。
3. `_dfun_to_dataset_` / `_dfun_to_band_` / `_bfun_to_band_` / `_cfun_to_crs_` / `_ffun_to_feature_` / `_gfun_to_geom_` 是"结果再包装成对象"的便捷方法，语义保留，改名为 `_call_to_dataset_` 等，内部第一句就是 `self._call_`。
4. 20 处 `C.XXX(self._dataset, ...)` 改为 `self._call_(C.XXX, ...)`；1 处跨对象（`Layer` 取父库 driver）改为 `call_handle`。
5. `base.py` 的 `call_gdal_fun` 别名删除，8 个文件从 `base` 转发导入的口子全部关闭，`_ffi` 成为唯一入口。
6. `geo/__init__.py` 的 `from . import _core as ggdal` 去掉别名。

**账目**

| 项 | 改前 | 改后 |
|---|---:|---:|
| 进 C 层的入口 | 4 条（`_xfun_` / `call_gdal_fun` / 裸调 / decorator） | 1 处 import + 4 种写法 |
| 包装方法名 | 7 个名字、1 处重名 | `_call_` / `_call_code_` 两个 |
| 调用点手写句柄 | 20 | 0 |
| `self._call_` 调用点 | 0 | 174 |
| `self._call_code_` 调用点 | 0 | 7 |
| `_xfun_` 旧名残留 | 32 | 0 |
| `ggdal` 标识符 | 1 个别名 + 314 处前缀 | 0 |
| 无句柄 `C.xxx(...)` 直调 | 49 | 49（见第十节） |

**验收口径（可复跑）**

- `C\.\w+\(\s*self\._(dataset|band|crs|geom|feature|ftypes|ftype|layer|driver|geodatabase|ct|tran)\s*[,)]` 命中 0
- `_(cfun|dfun|bfun|gfun|lfun|ffun)_` 命中 0
- `ggdal` 命中 0
- `call_gdal_fun` 仅 `base.py` 的 decorator 定义处 1 处，调用零

当前全部满足；全库编译通过，gio 回归 25/25，`primem = 112.55` 与 `primem ≈ 0` 两幅世界底图正常（非白像素 49.9%）。

**刻意没动的一类**：49 处无句柄直调，包括 19 处 `SetConfigOption`、构造器 `new_*`、属性读 `*_get`、`Unlink` / `Dataset_Close`。把它们也包成 `call` 要新增三十多个薄函数，等于再造一套写法，收益为负；其失败语义见第十节。

## 十、B2 逐点复核：为什么只补两处

49 处 `C.xxx(` 直调逐行看过，按"失败时会发生什么"分三类。

**已自带兜底（不改）**

- `base.open_ex`：循环尝试 flag，`if bds is not None` 才返回，全失败抛 `DriverError`。
- `GeoDatabase.driver` 与 `Layer.driver`：`if dr:` 兜底。
- `GeoDatabase.get_layer`：`if layer is None: raise RuntimeError`。
- `crs.get_crs_shadow`：EPSG/WKT/Proj4 逐法尝试 + `Info != 0` 判断，最终抛错。
- `driver.py`：`_to_driver_shadow_(C.GetDriver(name), False)` 已用 `allow_error = False` 兜住。

**有意直调（不改，属第七节范围）**

- 19 处 `SetConfigOption` / `PushErrorHandler`：模块导入时执行，套 `call` 会让配置自身失败抛错。
- 构造器 `new_SpatialReference` / `new_Geometry` / `new_Feature` / `new_FeatureDefn` / `new_FieldDefn` / `new_GCP` / `new_ColorTable`：失败即内存耗尽。
- 属性读取 `Dataset_RasterCount_get`、`GDAL_GCP_*_get`、`ColorTable_Get*`、`Driver_ShortName_get`、`OSRAreaOfUse_*_get`、`Feature_GetFID`、`Layer_TestCapability`：纯读，不会失败。
- `C.Unlink`、`Dataset_Close`：清理动作，失败不该中断。
- `SpatialReference_ImportFrom*`：返回值本身即错误码，调用方逐级判断。

**真缺口（已补）**

1. `crs.get_coord_transform` 的 `CreateCoordinateTransformation` 返回 NULL 时原样传回，下游 `TransformPoint` 触发 `TranslateError: Received a NULL pointer`。现改为抛 `SpatRefError`，消息带两个坐标系。这正是最初 primem 那类报错的形态。
2. `GeoDatabase.delete_layer` 的 `Dataset_DeleteLayer` 返回值（CPLErr）原样丢弃，删除失败仍静默返回。现改为非 0 抛 `LayerError`。

**刻意保留的疑点**

`_to_ftypes_shadow_` 原有 `if this: ... elif mark in repr: return data`：当 `_ftypes` 存在时既不返回也不报错，函数返回 None。看起来是笔误（`elif` 应为 `if`），但改动会改变 `FieldTypes` 的既有行为，未擅自修，等裁定。
