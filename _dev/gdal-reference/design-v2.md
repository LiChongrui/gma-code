# GDAL 引用分层设计（第二轮）

第一轮把通道收敛进 `_ffi`，但业务层仍在写 `C.Dataset_GetRasterBand`：swig 的函数名从 10 个业务模块里直接可见，共 311 处引用。这一轮把它们全部降为 0——做法是在 `_ffi.py` 里为每个 C 函数加一层转发，业务模块只 import 转发函数。

## 一、判据

全部可用 grep 验：

| 判据 | 目标 |
|---|---|
| 业务模块中出现 `C.` 的次数 | 0 |
| 业务模块中出现 `call_handle` / `call_ogre` / `call(` 的次数 | 0 |
| 业务模块中出现 `self._call_` / `self._call_code_` | 0 |
| `import _core as C` 的位置 | 只有 `_ffi.py` 一处 |
| `_ffi.py` 之外 import 过 `_core` | 0 |

业务层只认识 `geometry_area(self._h_)`、`dataset_raster_count(self._h_)` 这样的名字。

## 二、测绘

311 处引用、274 个不同函数：

| 族 | 函数数 | 引用数 | 承接文件 |
|---|---:|---:|---|
| Geometry | 72 | 73 | geometry.py |
| SpatialReference | 37 | 44 | crs.py |
| Layer | 29 | 32 | layer.py |
| Dataset | 20 | 27 | dataset.py |
| Feature | 18 | 21 | feature.py / layer.py |
| Band | 17 | 17 | dataset.py |
| 构造器 `new_*` | 13 | 13 | 散落 |
| FieldDefn | 9 | 9 | field.py |
| 应用级 wrapper | 8 | 8 | warp.py |
| GCP | 7 | 7 | dataset.py |
| VSI | 6 | 6 | base.py |
| FeatureDefn | 4 | 5 | field.py |
| ColorTable | 4 | 4 | dataset.py |
| Driver | 2 | 3 | driver.py |
| 全局 / 配置 | 28 | 42 | base.py / 各处 |

引用有两种形态：作为函数对象传参（`gdal_fun_decorator(C.Xxx)`、`self._call_(C.Xxx)`）和作为调用（`C.Xxx(...)`、`call_handle(h, C.Xxx, ...)`）。两者都由转发函数吸收。

## 三、三档方案

**A 档｜只转发有句柄的**

240 个带句柄的包一层，49 处无句柄的留原样。判据达不到，留 42 处尾巴。

**B 档｜全部转发，单文件分区（推荐）**

274 个全部包，`_ffi.py` 内部按族分节。判据全部可达到，改动集中在一个文件加 10 个业务文件的 import 头。

**C 档｜按族拆成多个文件**

`_ffi/dataset.py`、`_ffi/geometry.py`…… 判据同样能达到，但 `from ._ffi import X` 的写法要改成 `from ._ffi import geometry`，且业务模块会同时有两个 `_ffi` 名字。本轮不采用。

## 四、结构与转发区

`_ffi.py` 仍是**一个文件**，内部分三段：

```python
# 1. 唯一 import 点 + 通道
from . import _core as C
from ..core import env, error, warnings

geom_error_info = {...}          # 两张码表
vector_tranlate_info = {...}
get_last_error_msg = C.GetLastErrorMsg
get_last_error_code = C.GetLastErrorType
error_reset = C.ErrorReset

def call(fun, *args, **kwargs): ...
def call_handle(handle, fun, *args, **kwargs): ...
def call_ogre(handle, fun, *args, **kwargs): ...

# 2. 句柄转换
_HANDLE_KINDS = {...}
def to_handle(data, kind, exact = False): ...
class HandleMixin: ...

# 3. 转发区：每个 C 函数一个薄函数，按族分节
###############################################################################
# Dataset 族

def dataset_raster_count(ds): ...
def dataset_get_raster_band(ds, index): ...

###############################################################################
# Geometry 族

def geometry_area(geom): ...
```

转发区按第二十节的族顺序排列，节与节之间用注释分隔，每节内按 C 名排序，便于定位。

## 五、转发函数形态

一条规则：**名字去族前缀转 snake_case，句柄作第一个参数；函数体一行，不写 docstring。** 只有参数多到超过行宽才折行。

```python
# 无句柄：一行
def driver_get(name): return C.GetDriver(name)
def driver_count(): return C.GetDriverCount()

# 有句柄：一行，句柄注入交给 call_handle
def driver_short_name(drv): return call_handle(drv, C.Driver_ShortName_get)
def dataset_raster_count(ds): return call_handle(ds, C.Dataset_RasterCount_get)

# 返回 OGR 码：走码表
def geometry_set_point(geom, x, y): return call_ogre(geom, C.Geometry_SetPoint, x, y)

# 导入期配置：直调，不查错
def config_set(key, value): return C.SetConfigOption(key, value)

# 参数多到超行宽才折行
def driver_create(drv, path, xsize, ysize, bands, dtype, options):
    return call_handle(drv, C.Driver_Create, path, xsize, ysize, bands,
                       dtype, options)
```

返回值原样透出，不做类型包装——包成 gma 的业务对象是业务层的事（`Band(handle, ds)`）。

## 六、命名规则

| C 名 | 转发名 |
|---|---|
| `Dataset_GetRasterBand` | `dataset_get_raster_band` |
| `Dataset_RasterCount_get` | `dataset_raster_count`（`_get` 后缀去掉） |
| `Band_GetNoDataValue` | `band_nodata_value` |
| `Layer_GetFeature` | `layer_get_feature` |
| `Feature_GetFID` | `feature_fid` |
| `Geometry_GetArea` | `geometry_area`（`Get` + 名词 → 名词） |
| `Geometry_SetPoint` | `geometry_set_point` |
| `SpatialReference_ImportFromEPSG` | `srs_import_from_epsg` |
| `new_SpatialReference` | `srs_new` |
| `new_Geometry` | `geometry_new` |
| `ColorTable_GetCount` | `color_table_count` |
| `FieldDefn_GetName` | `field_defn_name` |
| `FeatureDefn_GetFieldCount` | `feature_defn_field_count` |
| `GDAL_GCP_GCPX_get` | `gcp_x` |
| `wrapper_GDALWarpDestDS` | `app_warp_to_dataset` |
| `DatasetIONumPy` | `app_dataset_io_numpy` |
| `MajorObject_GetMetadataItem` | 按承载对象：`dataset_metadata_item` / `layer_metadata_item` |

族前缀统一用小写族名：`dataset_`、`band_`、`layer_`、`feature_`、`geometry_`、`srs_`、`driver_`、`field_defn_`、`feature_defn_`、`color_table_`、`gcp_`、`config_`、`vsi_`、`app_`。

参数：调用点参数个数确定时显式列名；现有代码传 `*args` 的（如 `ColorTable_GetColorEntry`）保留 `*args`。

## 七、HandleMixin 瘦身

业务层不再需要「通用调用器」：

```python
class HandleMixin:
    _handle_attr = None

    @property
    def _h_(self):
        '''The underlying C handle of this object. -> object'''
        return getattr(self, self._handle_attr)
```

`_call_` / `_call_code_` 在全部族迁完后删除。业务代码对比：

```python
# 现在
@property
def area(self):
    return self._call_(C.Geometry_GetArea)

# 改后
@property
def area(self):
    return geometry_area(self._h_)
```

```python
# 现在
band = self._call_(C.Dataset_GetRasterBand, i + 1)
return Band(band, self._dataset)

# 改后
band = dataset_get_raster_band(self._h_, i + 1)
return Band(band, self._h_)
```

## 八、迁移路径

1. **补转发区**：按族生成 `def <族>_<动作>(handle, *args)` 骨架，输出 274 条清单（族 / C 名 / 转发名 / 引用数）。
2. **核对命名与参数**：人工过清单，处理 `_get` 后缀、`Get` + 名词、参数个数。这一步是唯一需要逐个看的地方，清单本身就是 `_ffi` 的 API 目录。
3. **按族替换调用点**：一次一族，顺序 Driver → ColorTable → FeatureDefn → GCP → VSI → Band → Dataset → Feature → FieldDefn → Layer → SpatialReference → Geometry。
4. **删 `_call_` / `_call_code_`**：业务层不再引用后删除。
5. **清 `base.py`**：`gdal_fun_decorator` 与 24 个模块级别名改为 `_ffi.app_*`。
6. **验收**：第九节四条 grep 全 0。

每族改完即可编译 + 回归 + 出图，可随时停下。

## 九、验收口径

```bash
# 1. 业务层（_ffi.py 之外）不得出现 C.
grep -rn "\bC\." _algos/geo --include=*.py | grep -v "_ffi.py" | grep -v "^\s*#"

# 2. 业务层不得出现通道函数
grep -rn "call_handle\|call_ogre\|self\._call_" _algos/geo --include=*.py | grep -v "_ffi.py"

# 3. C 只 import 一次
grep -rn "import _core as C" _algos/geo --include=*.py

# 4. 旧名清零
grep -rn "ggdal\|call_gdal_fun\|_dfun_\|_gfun_" _algos/geo --include=*.py
```

## 十、不做的事

1. **不给转发函数加业务语义**。`dataset_get_raster_band` 只调一次 C，不缓存、不兜底（None 兜底留在业务层，保持既有行为）。
2. **不改错误策略**。`code in (3, 4)` 阈值、`CPLQuietErrorHandler`、`GDAL_CONTINUE_ON_ERROR` 维持现状。
3. **不把 `_ffi` 拆成包**。单文件，按注释分节。理由：业务模块 `from ._ffi import X` 的写法不变，且不必新增目录层级。
4. **不合并族**。GDALDataset 同时承载栅格和矢量，但族仍按对象分节，`dataset_` 与 `layer_` 不混。

## 十一、工作量

| 项 | 数量 |
|---|---:|
| 新增转发函数 | 274 |
| `_ffi.py` 增加行数（一行一函数） | 约 300 |
| 改动的业务调用点 | 311 |
| 需人工判断的命名 | 274 |
| 每族验证轮次 | 12 |

## 十二、落地进度

### 已完成：Driver 族

`_ffi.py` 单文件已就位（原包结构已撤销），通道、码表、句柄转换、`HandleMixin._h_` 均在。Driver 族转发写在文件末尾：

| C 名 | 转发名 |
|---|---|
| `GetDriver` | `driver_get` |
| `GetDriverByName` | `driver_get_by_name` |
| `GetDriverCount` | `driver_count` |
| `Driver_ShortName_get` | `driver_short_name` |
| `Driver_Create` | `driver_create` |

`driver.py` 已改为 `from ._ffi import driver_*, ...` 直接调用，文件内 `C.Driver_*` / `C.GetDriver*` 残留 0。转发体全部单行，只有 `driver_create` 因参数超 88 列折成两行。

**验证**：全库编译通过；gio 回归 25/25；Driver 专项四项（`RasterDriver('GTiff').name`、`_create_` 建数据集、`DriverStatistics` 遍历 205 个驱动、`VectorDriver('GPKG').name`）全通；primem 两幅世界底图正常（非白 49.9%）。

**下一族**：ColorTable（4 函数 4 引用）或 FeatureDefn（4 函数 5 引用），都只落在一个文件的一个类里。
