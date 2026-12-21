# gma GDAL 引用分层 设计 v3：一层薄 Ffi

> 前情：v1 用 `HandleMixin._call_` 统一调用点，被判断为"只是把 ggdal 挪了个位置"；
> v2 把 274 个 C 函数各写一个单行转发函数，被判断为"完全不行"——它仍是 274 份
> 机械复制，C 侧改个参数名要同步改两处，转发层本身没有任何判断力。

## 一、要解决什么

不是"把 `C.` 藏起来"，也不是"给每个 C 函数配一个 Python 名字"。
要解决的是：**业务代码调用 C 的方式必须只有一种，而且这一种由一层统一实现。**

那这一层需要具备的能力只有四件：

1. 名字解析——业务写短名，落到真实的 C 函数；
2. 句柄注入——C 函数的第一个参数由层补上，业务不传；
3. 错误检查——`GetLastErrorMsg` 与返回码在层里统一处理；
4. 通道选择——普通调用 / 返码调用 / 无句柄静态调用。

四件事做在一个类里，就够了。不需要 274 个壳。

## 二、形态：挂一个实例，不继承

`Ffi` 是薄层，业务对象在 `__init__` 里挂一个它的实例（组合），**不继承**。
业务类因此不进入任何 MRO，也不多出任何公开属性。

```python
# _ffi.py
class Ffi:
    '''Thin layer over the C bindings: name resolution, handle injection
    and error checking in one place.'''

    __slots__ = ("_h_", "_family_")

    def __init__(self, handle, family):
        self._h_ = handle
        self._family_ = family

    def __getattr__(self, name):
        c_fun = _resolve(self._family_, name)
        return _Call(self._h_, c_fun, _MODE.get(c_fun, "handle"))
```

`__getattr__` 是唯一的入口。业务写 `self._ffi.raster_count`，层里解析成
`C.Dataset_RasterCount_get`，绑上 `self._h_`，调用时查错。整个过程业务不参与。

## 三、名字解析

短名 → C 名的规则，按族前缀加候选后缀试，首次命中后缓存：

| 业务写 | 族 | 试出的 C 名 |
|---|---|---|
| `raster_count` | dataset | `Dataset_RasterCount_get` |
| `area` | geometry | `Geometry_GetArea` |
| `set_point` | geometry | `Geometry_SetPoint` |
| `import_from_epsg` | srs | `SpatialReference_ImportFromEPSG` |
| `new` | srs | `new_SpatialReference` |
| `x` | gcp | `GDAL_GCP_GCPX_get` |

候选顺序四条：`{Family}_Get{Title}`、`{Family}_{Title}_get`、`{Family}_{Title}`、
`new_{Family}`。比较走小写索引，因此 `EPSG` / `Epsg` 这类缩写不影响命中。

不规则的落一张显式表：`wrapper_GDALWarpDestDS`、`DatasetIONumPy`、
`GDAL_GCP_GCPX_get` 一族、`GDALOfs` 系列。显式表只登记规则覆盖不到的，约 20 条。

解析不到就抛 `AttributeError`，消息写明族、短名、试过的候选——拼错立刻能看出来。

## 四、通道（mode）

由 C 函数本身决定，登记在 `_MODE` 里：

| mode | 判定 | 处理 |
|---|---|---|
| `handle` | 第一个参数是句柄 | 注入 `_h_`，调完查 `GetLastErrorMsg`，非空抛对应异常 |
| `ogre` | 返回 OGR 码的函数 | 注入 `_h_`，返回码查两张码表，非 0 抛对应异常 |
| `plain` | 无句柄（`GetDriver`、`SetConfigOption`） | 直调，不查错 |

`ogre` 与 `plain` 是少数，各约 30 / 28 条，其余全部走 `handle`，默认值即 `handle`。

## 五、业务侧前后对比

```python
# v2：转发函数 + 业务调用
def dataset_raster_count(ds): return call_handle(ds, C.Dataset_RasterCount_get)

@property
def raster_count(self):
    return dataset_raster_count(self._h_)

# v3：挂实例 + 业务调用
def __init__(self, dataset, owner=None):
    self._dataset = to_handle(dataset, "Dataset")
    self._ffi = Ffi(self._dataset, "dataset")

@property
def raster_count(self):
    return self._ffi.raster_count
```

业务层表达统一成 `self._ffi.<短名>`，一眼能看出这一行碰了 C。
分析工具也能用一条规则抓全：`grep -rn "self\._ffi\." _algos/geo`。

## 六、收益与代价

**收益**

- `_ffi.py` 从 v2 的约 300 行降到约 90 行；C 侧新增函数零代码接入；
- C 函数改名、加参数、换签名，只动规则表一处，不会漏改业务点；
- 业务层 311 处调用收敛成同一个写法，混淆点消失；
- `HandleMixin`、`_call_`、`_call_code_` 一并下线，业务类不再继承任何东西。

**代价**

- `self._ffi.raster_count` 是动态属性，IDE 补全不生效；
- 每次取属性要过一次缓存查表，微秒级，绘图链路无感；
- 拼错名字的错误来自层，需要自己包装成可读消息——已在上文处理；
- 静态检查工具看不出 `self._ffi.xxx` 的类型，属于可接受损失。

## 七、保留的部分

`call` / `call_handle` / `call_ogre` / `to_handle` / 两张码表 / 三个错误状态函数
全部保留不动，`Ffi` 建在它们上面。本轮只是把"274 个壳"换成"一个类"。

## 八、迁移

1. `_ffi.py` 里加 `Ffi`、`_Call`、`_resolve`、`_MODE`，删掉 5 个 Driver 转发函数；
2. 拿 **Band 族**（17 个函数、17 处引用）做样板，改 `band.py`：挂 `self._ffi`，
   调用改 `self._ffi.<短名>`；
3. 样板跑通后按 ColorTable → FeatureDefn → GCP → VSI → Driver → Dataset →
   Feature → Layer → SRS → Geometry 逐族铺开，每族改完跑一遍回归与出图；
4. 全部落完，删 `HandleMixin` 及其 `_call_` / `_call_code_`。

## 九、验收

```
grep -rn "\bC\." _algos/geo --include=*.py | grep -v "_ffi.py" | grep -v "^\s*#"   → 0
grep -rn "self\._call_\|_call_code_" _algos/geo --include=*.py                    → 0
grep -rn "import _core as C" _algos/geo --include=*.py                            → 1（_ffi.py）
grep -rn "ggdal\|call_gdal_fun\|_dfun_" _algos/geo --include=*.py                 → 0
```

回归 25 项、primem 两幅底图、Driver 专项四项，逐族改完各跑一遍。

## 十、不做的

- 不给 `Ffi` 加 `__call__`、不加公开方法，它只有 `__getattr__`；
- 不让 `Ffi` 承担类型包装（`Band(handle, ds)` 仍是业务层的事）；
- 不为动态属性生成 `.pyi` 存根，除非后续确有补全需求。
