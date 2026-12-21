# gma GDAL 引用分层 设计 v5：一族一层（已落地）

> v1 让业务层统一写 `self._call_`，只是换了个位置；
> v2 给 274 个 C 函数各写一个单行转发，是机械复制；
> v3 用一个泛型 `Ffi` 加 `__getattr__` 动态解析，族混在一起；
> v4 按族切开，一族一个薄层类并共同继承 `FfiBase` —— 这一版的思路保留，细节在落地时被改写。
>
> **v5 记录的是 `gma/_algos/geo` 里真实存在的形态，作为唯一口径。**
> `design-v4.md` 只作设计过程留档，其方法清单不再与实际对应。

## 一、总则

1. 一族一个转发层类，类只做三件事：把入参换成该族句柄、在句柄上调用底层函数、把结果原样透出。
2. 业务对象在 `__init__` 里挂一个族层实例 `self._ffi`，不继承、不持有 shadow。
3. 带 shadow 的识别与转换统一由族层处理，业务层不判断类型、不做转换。
4. 除 `_ffi.py` 外，任何文件不出现 `C.`，也不 `import _core as C`。

配套的语言与格式规范：

- 代码标识符、运行时字符串（异常消息、日志、`warnings.warn` 内容）全英文；
- 公有成员（类、模块级函数、无下划线方法）的 doc 用英文，私有成员的 doc 用中文且单行；
- 说明性注释用中文，但注释掉的代码保持原样；
- 行宽上限 88 列；
- `return` 之前先把结果赋给变量，不把表达式或推导式直接塞进 `return`。

## 二、`_ffi.py` 分区

单文件，按下列顺序分段，每段以一行 `####...` 分隔：

| 行号 | 分区 | 内容 |
|---|---|---|
| 8 | 错误状态 | `get_last_error_msg` / `get_last_error_code` / `error_reset` |
| 14 | 码表 | `ogr_error_info`（9 条）、`vector_translate_info`（3 条） |
| 34 | 调用入口 | `call` / `call_handle` / `call_ogr` |
| 84 | 底层函数 | `gdal_fun_decorator` 包装的 7 个数组读写与要素化函数、8 个 warp/translate/vrt/dem 入口、5 个选项构造、2 个目录读取、6 个 VSI 别名，以及 `remove_file` / `get_description` / `open_dataset` / `info_string` / `push_quiet_error_handler` / `set_config_option` / `get_link` / `get_info` 8 个薄封装 |
| 205 | 句柄 | `_HANDLE_KINDS` / `_HANDLE_ERRORS` / `_HANDLE_ERROR_OF` / `_handle_error_` / `to_handle` |
| 275 | 族基类 | `FfiBase` |
| 293 | 族：Driver | `DriverFfi` |
| 322 | 族：ColorTable | `ColorTableFfi` |
| 348 | 族：FeatureDefn | `FeatureDefnFfi` |
| 374 | 族：FieldDefn | `FieldDefnFfi` |
| 415 | 族：Feature | `FeatureFfi` |
| 464 | 族：Band | `BandFfi` |
| 526 | 族：Dataset | `DatasetFfi` |
| 566 | 族：GeoDatabase | `GeoDatabaseFfi` |
| 614 | 族：Layer | `LayerFfi`（含 `_LAYER_OVERLAYS` 码表） |
| 795 | 族：SpatialReference | `SpatialReferenceFfi` |
| 920 | 族：CoordinateTransformation | `CoordinateTransformationFfi` |
| 951 | 族：Geometry | `GeometryFfi`（含 `OVERLAY_TYPES` / `PREDICATE_TYPES`） |
| 1181 | 字段取值 | `get_field_value` 一族 |
| 1206 | 控制点 | `read_gcp` / `new_gcp` |

## 三、调用入口

```python
def call(fun, *args, **kwargs):          # 直接调，调完检查全局错误状态
def call_handle(handle, fun, *args, **kwargs):   # 句柄作首个参数
def call_ogr(handle, fun, *args, **kwargs):      # 再按 OGR 返回码判一次
```

`call` 的错误处理分两路：

- 底层抛出的异常里不含 `in method` 时，原样包成 `DriverError` 并保留异常链（`from e`）；
- 含 `in method` 时，说明是 translate 系列的参数错误，从中截出出错参数名，改写成
  `An error occurred during translating({参数} error)!`，并断开原始链（`from None`），
  以免把 C 层长堆栈抛给用户。

函数正常返回后仍要看全局错误码：`code > 2` 才算真错误并抛 `DriverError`；
`code <= 2` 且 `env.UseGDALWarnings` 为真时只发 `warnings.warn`。

## 四、句柄转换

`_HANDLE_KINDS` 只登记 `种类 -> 底层类型标记` 一项，共 12 条：

```python
'dataset' / 'geodatabase'  -> 'GDALDatasetShadow *'
'band'                     -> 'GDALRasterBandShadow *'
'crs'                      -> 'OSRSpatialReferenceShadow *'
'tran'                     -> 'OSRCoordinateTransformationShadow *'
'feature'                  -> 'OGRFeatureShadow *'
'ftypes'                   -> 'OGRFeatureDefnShadow *'
'ftype'                    -> 'OGRFieldDefnShadow *'
'geometry'                 -> 'OGRGeometryShadow *'
'layer'                    -> 'OGRLayerShadow *'
'driver'                   -> 'GDALDriverShadow *'
'ct'                       -> 'GDALColorTableShadow *'
```

`to_handle(data, kind, exact = False)` 只留两条取用路径：

1. 句柄来源：`data` 自身就是该族的转发层（`_kind_` 相同），或 `data` 是业务对象
   且其 `_ffi._kind_` 相同 —— 取 `_h_`；
2. 形状识别：`data.__repr__()` 里含该种类登记的底层类型标记。

取不到时，`exact = True` 抛 `_HANDLE_ERRORS` 里该族的异常，`False` 静默给 `None`。
`geodatabase` 与 `dataset` 共用同一句柄与同一条文案，靠 `_HANDLE_ERROR_OF` 借位。

删除的两条旧路径：业务对象自持私有属性（`self._dataset` / `self._driver` 之类）与
`.this` 兜底。实测 `SwigPyObject` 没有 `.this` 属性，那条分支永远走不到。

## 五、`FfiBase`

```python
class FfiBase:
    '''各族转发层的基类。'''

    __slots__ = ('_h_',)
    _kind_ = ''

    def __init__(self, data, exact = False):
        '''把输入转成本族的底层句柄。'''
        self._h_ = to_handle(data, self._kind_, exact)

    def call_(self, fun, *args, **kwargs):
        '''在本族句柄上调用一个底层函数。'''
        return call_handle(self._h_, fun, *args, **kwargs)
```

- 句柄在构造时一次换好，没有空壳实例，也不需要哨兵值；
- `call_` 是逃生口：族层没有为某个 C 函数写具名方法时，业务层可借它直调，
  现状只有 `Dataset.write_array` 一处在用；
- 基类不做资源管理：不实现 `__del__`、不提供 `close`、不做上下文管理器。

## 六、十二族

方法数按实例的公有方法计，不含 `__init__`、不含 `classmethod` 静态入口；
带 `+` 的是只读属性。

| 族类 | kind | 业务对象 | 静态入口 | 方法数 | 特殊处理 |
|---|---|---|---|---|---|
| `DriverFfi` | `driver` | `Driver` | — | 4 | 覆写 `__init__`：序号 / 名称 / 句柄三路解析 |
| `ColorTableFfi` | `ct` | `ColorTable` | — | 4 | 覆写 `__init__`：空输入新建一张色表 |
| `FeatureDefnFfi` | `ftypes` | `FeatureDefn` | `new` | 4 | — |
| `FieldDefnFfi` | `ftype` | `FieldDefn` | `parse` | 9 | 覆写 `__init__`：句柄为空时按名称与类型码新建 |
| `FeatureFfi` | `feature` | `Feature` | `new` / `parse` | 9 | `new(ftypes)` 内部转句柄 |
| `BandFfi` | `band` | `Band` | — | 17 + `ds` | 自持 `_ds_`：所属数据集句柄 |
| `DatasetFfi` | `dataset` | `Dataset` | — | 15 | `path()` / `info()` 在此，供上层复用 |
| `GeoDatabaseFfi` | `geodatabase` | `GeoDatabase` | `parse` | 6 | 继承 `DatasetFfi`，只换 `_kind_` |
| `LayerFfi` | `layer` | `Layer` | `parse` | 25 + `gdb` | 自持 `_gdb_`；七个叠置收成 `overlay(how, ...)` |
| `SpatialReferenceFfi` | `crs` | `SpatialReference` | `build` | 29 | `build` 承接三级 CRS 解析 |
| `CoordinateTransformationFfi` | `tran` | `CoordinateTransformation` | `build` | 1 | `build` 内部走 `SpatialReferenceFfi.build` |
| `GeometryFfi` | `geometry` | `Geometry` | `build` | 53 | `build` + `_wrap_geom_` + 两张运算码表 |

要点：

- **`BandFfi._ds_`**：`Band.__init__` 调 `BandFfi(data, dataset)`；有传入的 dataset 句柄
  就直接用，没有才向 `C.Band_GetDataset` 要。`ds` 属性与 `path()` 由此得出，
  业务层不再持有 `_dataset`。
- **`LayerFfi._gdb_`**：图层所属数据源句柄，`gdb` 属性对外；`Dataset` 析构后仍能取。
- **`GeoDatabaseFfi`** 是唯一继承另一族类的转发层：地理数据库就是一个能建图层的
  数据集，`band` / `crs` / `path` 等全套语义相同，只把 `_kind_` 换成 `geodatabase`。
- **`LayerFfi.overlay`**：`clip` / `erase` / `identity` / `intersection` / `sym_difference` /
  `union` / `update` 七个入口收成一张 `_LAYER_OVERLAYS` 码表，业务层只给 `how`。
- **`GeometryFfi`**：`OVERLAY_TYPES` 与 `PREDICATE_TYPES` 两个常量对外导出；
  原先单独的 `GeometryShadow` 类与 `_to_geometry_shadow_` 已删。

## 七、业务侧挂法

```python
class Driver:

    def __init__(self, name):
        '''
        Create a driver object!

        Parameters
        ----------
        name: int or str or object.
            Index in the driver registry, a driver name, or the C handle.
        '''

        self._ffi = DriverFfi(name)
```

三种入参的歧义判断全部收进 `DriverFfi.__init__`，业务类只写一行。
`Band` / `Layer` / `Dataset` 等同理，各自挂 `BandFfi` / `LayerFfi` / `DatasetFfi`。

业务层允许出现 `self._ffi._h_` 的唯一场合，是把句柄作为实参交给底层包装函数 ——
`polygonize`、`rasterize`、`contour_generate`、`dataset_io_numpy`、`band_io_numpy`、
`dataset_close`、`warp_to_ds`、`translate_internal`、`vector_translate_to_ds`。
这不是 shadow 转换，是句柄透传；再包一层只会把参数搬一遍，不减少耦合。

## 八、生命周期

`FfiBase` 不做资源管理，句柄所有权留在业务对象，那里才有准确语义。

`GIOTemporary` 按族登记句柄，用于析构时判重：

| 族 | 取哪个字段 |
|---|---|
| `dataset` / `geodatabase` | `self._ffi._h_` |
| `layer` | `self._ffi.gdb` |
| `band` | `self._ffi.ds` |

这样两个图层共用同一数据源时，第二个析构不会再因为计数为空而 `KeyError`。

`Driver` 一族只读不释放：`GetDriver` / `GetDriverByName` 拿到的是 `GDALDriverManager`
全局表里的指针，销毁它会破坏整张表；当前绑定也没有给 `Driver` 暴露 destroy 入口。

## 九、这轮顺带修掉的既有缺陷

1. `Band.to_numpy` 只传了 9 个位置参数，缺 `operate_in_buf_type`，读任何波段都
   `TypeError`。`BandRasterIONumPy` 的完整签名是 10 个必需位置参数 + 3 个默认参数。
2. `Band.write_array` 原本无法调用：2D 输入过 `to_band_array` 后被 `ar.shape[1:]`
   解包炸掉，3D 输入又被 `to_band_array` 直接拒绝。改为 3D 取 `ar[0]`、2D 直用。
3. `Dataset.to_numpy` 与 `Band.to_numpy` 各手写一份窗口裁剪。抽成模块级
   `_clip_window_(shape, row_off, column_off, row_size, column_size)`，两处共用。

## 十、验收口径

```
python -m compileall -q <gma 根>                     → exit 0，无输出
python _gio_regress.py                               → 通过 25 项，失败 0 项
python _ffi_plot_check.py                            → 像素 (547, 1547, 4)，非白占比 0.4992
python _layer_probe.py / _band_probe.py              → 全绿
python -m pyflakes <各改动文件>                       → 无输出
grep "\bC\." _algos/geo/*.py 排除 _ffi.py             → 只剩注释里的 "C.W." 之类误匹配
grep "import _core" 全库                              → 2 处：_ffi.py 与 __init__.py
行长 > 88 列                                          → 0
```

出图的非白占比是零漂移判据：它同时覆盖投影、经纬网、色带、指北针、比例尺与标注，
任何一处坐标或样式的意外改动都会让这个比例变化。

## 十一、边界

- 族类不定义 `__getattr__`，不动态生成方法；
- 族类不碰类型包装，返回值原样透出；
- 族之间不互相调用，唯一例外是 `GeoDatabaseFfi` 继承 `DatasetFfi`、`CoordinateTransformationFfi.build`
  内部调 `SpatialReferenceFfi.build`；
- 不为每族建文件，`_ffi.py` 保持单文件；
- 异常消息里不带函数名，报错文案不提 GDAL/OGR 等上游名；
- 不为省行把表达式塞进 `return`。

## 十二、已知未做

- `Driver_Create` 无法让矢量图层级创建选项生效，需要新增 `Driver_CreateDataSource`
  通道，属另一件事；
- `gio` 没有 `Create` 入口，新建矢量库 → 加要素整链无法在探针里实测，只能靠回归覆盖；
- `RasterDriver` 没有 `short_name` 属性，驱动名统一从 `Driver` 取。
