# gio 模块审计（对照 `_dev/module-template/README.md`）

审计对象：`gma/gio.py`、`gma/driver.py` 两个公开层，`gma/_algos/geo/` 全部算法层。
审计方式：静态结构扫描（AST）+ 运行时探针 + pyflakes + 格式检查。
代码基线：`site-packages\gma`，3.0.6.2 源码（`gma.__version__` 报 3.0.3，
是安装元数据旧，见 A9）。共 16 个文件、13520 行、41 个类。

结论：**模板对 gio 只有一半适用**——gio 是 IO 与数据结构型包，不是数值算法包。
按模板口径实得 A 档 9 条、B 档 7 条、C 档 10 条。最重的是 A1：默认参数被污染，
会静默给出错维度的几何。

---

## 一、先决判断：模板对 gio 的适配性

模板 §四（构造 → `_calc_` → `calculate`）、§五（缺失值与除零）、§九（薄函数）
假定的是数值算法包。gio 的对外单位是**类**（`Layer`、`Dataset`、`GeoDatabase`
要构造、要反复调方法），算法层全是数据访问，没有 `calculate()` 语义。
这三节不能硬套，建议模板补一节"IO/数据结构型包"，口径如下。

- **§四 模板方法**：等价做法是"构造收全参 → 可选 `_check_()` → 每个方法自带校验"，
  不设 `_calc_`/`calculate`。
- **§九 公开层薄函数**：允许再导出类与工厂函数（`open_file`、`open_vector`），
  口径同 `carto` 的两处例外，但必须走别名导入。
- **§十 数值回归**：改为"读写一致性"回归——`to_file` → 重新 `open` →
  逐值、逐字段比对。
- **§六 常量归属**：几何类型、椭球、行星半径、默认边界偏移这些表进 `static.py`。

这一节先定下来，A/B/C 才有统一判据；否则按数值包口径改 gio 是错的。

---

## 二、A 档：实测缺陷（11 条）

> 状态标记：`已改` 表示源码已改并通过 `_gio_verify_a123.py` 一类的验证脚本；
> 未标记的仍是待办。

### A1 默认参数污染：`tran_opts = {}` 被写入 `dim`

> 已改。五处默认值均改 `None`，进函数即 `dict(tran_opts)`；对外文档
> `Default {}` 改 `Default None`，并补 None 语义。实测连调
> 3DPolygon → Polygon 正确，`__defaults__` 保持 `(None,)`。

位置：`sql.py:178`、`sql.py:265`、`vrt.py:279`、`layer.py:1484`、
`geodatabase.py:629`。

`_init_geom_par_`（`vrt.py:265`）会往传入的 `tran_opts` 写 `dim`，而这些函数的
默认值是**函数对象上共享的同一个 dict**，写入后永久保留：

```python
from gma import gio, sample_data
from gma._algos.geo import sql

ly = gio.open_vector(sample_data.path('counties'))
s1 = sql.SimpleSQL(ly); s1.set_geom_fun('RotateCoords', 90)
print(s1.execute(gtype = '3DPolygon').gtype)   # 3DPolygon
print(sql.SimpleSQL.execute.__defaults__)      # ({'dim': 'XYZ'},) 已污染

s2 = sql.SimpleSQL(ly); s2.set_geom_fun('RotateCoords', 45)
print(s2.execute(gtype = 'Polygon').gtype)     # 3DPolygon ← 期望 Polygon
```

`GeoDatabase.query` 同样被污染（实测默认对象变成 `({'dim': 'XYZ'},)`），
此后所有不显式传 `tran_opts` 的查询都输出 3D 几何，**不报错、不告警**。

改法：默认改 `None`，进函数即拷贝。

```python
def execute(self, tran_opts = None, **kwargs):
    tran_opts = {} if tran_opts is None else dict(tran_opts)
```

### A2 `SQLBase` 构造不完整，`build_sql()` 直接 AttributeError

> 已改。基类补齐 `geom = ''`、`keep_geom = None`、`fields = []`、`layer = ''`，
> `SQLBase().build_sql()` 现在抛 `GeomError: The output result does not contain
> any fields!`，语义正确。

位置：`sql.py:10-17`（`__init__`）、`sql.py:21`（`add_geom_fun`）、`sql.py:64`。

基类 `__init__` 只设了 `out_geomfun_res`/`stats_fields`/`where`/`group_by`/`other`，
`geom`、`keep_geom`、`fields`、`layer` 全留给子类。实测
`sql.SQLBase().build_sql()` 抛
`AttributeError: 'SQLBase' object has no attribute 'geom'`。

`_build_select_items_` 里 `getattr(self, 'keep_geom', None)` 的兜底写法，
说明作者知道这个洞。改法：基类把全部属性初始化（`geom = ''`、
`keep_geom = None`、`fields = []`、`layer = ''`），子类只覆盖值。

### A3 `add_stats_fun` 用无参 `raise` + 裸 `except:` + `from None`

> 已改。先做类型校验（`str`/`tuple`/`list`/`dict`），不合法抛
> `ParameterError` 并给出实际取值；内部 `except Exception as E` →
> `raise ParameterError(...) from E`，去掉无参 `raise`、裸 `except` 与
> `from None`。实测 `add_stats_fun(123)` 文案为
> `Statistics setting must be str, tuple, list or dict! Set value: 123`，
> 正常用法不受影响。

位置：`sql.py:172`（`raise`）、`sql.py:175-176`。

```python
except:
    raise ValueError('Invalid Statistics settings detected.') from None
```

实测 `SimpleSQL(ly).add_stats_fun(123)` 抛 `ValueError`，
`__cause__ = None`、`__suppress_context__ = True`，调用方拿不到任何线索。
且 `raise` 在无活动异常时抛 `RuntimeError`，靠裸 `except` 接住才"工作"，
是刻意依赖异常类型的行为。

改法：显式判断类型，抛 `error.ParameterError(errors=..., all_sels=...)`，
保留 `from E`，并把 `ValueError` 换成 gio 自己的异常（见 C8）。

### A4 `set_metadata` 静默失败：调错了低层重载，不是权限问题

> 已改。原判断"只读源才失败"不成立 —— 复测发现可写源、内存新建对象同样
> 写不进去，真正原因是 `MajorObject_SetMetadata` 有 dict 与字符串两个重载，
> 原实现传 `(值, 域)` 两个字符串，被解析成"metadata 串"从而什么都没设。
> 改成先归并成 `{域: {名: 值}}` 再走 dict 重载，并把老值合并保留。改后
> 默认域写后立即能读回，`AREA_OR_POINT` 等原有项不受影响；命名域底层写入
> 成功，但 `metadata` 属性读不出命名域（`get_info` 只报默认域），另记。

位置：`dataset.py:1560`。

```python
ds = gio.open_raster(sample_data.path('dem'))
ds.set_metadata({'GMA_TEST_KEY': 'v1'})   # 无异常、无返回值
'GMA_TEST_KEY' in ds.metadata             # False
```

`set_metadata`、`set_nodata`、`add_field`、`add_feature` 四处源码都**没有**
update 状态检查（已逐个查源码确认）。用户以为写成功，实际什么都没发生。
`driver.updatable` 只说明驱动支持 update，不说明当前数据集以 update 打开。

结论修正：`set_metadata` 的失败与打开模式无关。三处补测结果（实测脚本见
本节末）：`add_field`、`add_feature` 在只读句柄上**会抛**
`TranslateError: CreateField/CreateFeature : unsupported operation on a
read-only datasource.`——不是静默，问题是文案是底层原串，既没说哪个图层，
也没给"该怎么办"；`set_nodata` 在只读打开的 GeoTIFF 上**写成功了**，因为
GDAL 把 nodata 写进 `.aux.xml` 侧车文件，重新以只读打开能读回新值，这是
驱动正常行为，拦下来反而是错的。

> 已改（`add_field`、`add_feature`）。`Layer` 新增 `writable` 属性
> （`Layer_TestCapability(..., 'RandomWrite')`，实测只读句柄为 `False`、
> 更新句柄与内存新建为 `True`），两个写方法入口先判这个属性，失败时抛
> `GeoError`：
> `Cannot add fields to a read-only layer: "vec_counties" at <路径>. Please
> open the file for update, or copy it to a writable location.`
> 三段式齐全，且带图层名与路径。可写路径与内存新建路径复测不受影响。
>
> `set_nodata` 不拦，理由如上（侧车合法）。它真失败时 `call_gdal_fun` 会把
> `CE_Failure` 转成 `TranslateError`，不会静默。
>
> 遗留：`Dataset` 侧没有可写性入口。`Dataset_TestCapability` 在 `ggdal` 里
> 对栅格恒为 `False`（只读、更新、内存新建都是），`GetAccess` 也未导出，
> 所以要拦 `set_crs`、`set_geo_transform`、`set_value`、`write` 这些栅格
> 写方法，仍得让 `open_ex` 把生效的 flag 带出来并记到 `Dataset` 上，涉及
> `GeoDatabase`/`Dataset` 构造签名，未做。`Layer.writable` 是新增公开属性，
> 站点 `gio.Layer` 页需要补一条，尚未同步。

### A5 `Layer.add_field` 不能指定宽度与精度

> 已改。签名补 `width = None`、`precision = None`。实测发现一处底层限制：
> `Layer_CreateField` 会丢掉 `FieldType` 上已设好的宽精度（`FieldType` 自身
> 设值有效，建字段后读回是 `Width:0, Precision:0`），所以建完字段还要用
> `Layer_AlterFieldDefn` + `ALTER_WIDTH_PRECISION_FLAG` 补一次。改后内存中
> 读回 `Width:12, Precision:3`；形状文件回读 `Width:14, Precision:3`（`Real`
> 的最小宽度由驱动给出），GPKG 回读仍是 0 —— 那是 GPKG 的 `REAL` 没有
> 宽精度概念，不是代码问题。

位置：`layer.py:3289`，签名 `(self, name = None, dtype = 'UNKNOWN')`。

`FieldType` 自己支持 `width`、`precision`、`set_width`、`set_precision`，
`add_field` 却不透传，只能吃默认值。Shapefile 字符串宽度、数值精度因此不可控
（建库时常用 `width = 254`）。

改法：`add_field(self, name = None, dtype = 'UNKNOWN', width = None,
precision = None)`，构造 `FieldType` 后按需 `set_width` / `set_precision`。

### A6 `Layer.bounds` 用 `(0, 0, 1, 1)` 兜底，假边界与真边界无从区分

> 已改。去掉 try/except，异常照原样抛；空图层实测返回 `(0.0, 0.0, 0.0, 0.0)`
> （驱动给的原值），不再是编出来的 `(0, 0, 1, 1)`。文档补了"空图层给全 0"
> 与"边界属于所在数据集的坐标系"。

位置：`layer.py:3317-3322`。

```python
try:
    bou = self._lfun_(ggdal.Layer_GetExtent)
    bou = (bou[0], bou[2], bou[1], bou[3])
except Exception:
    bou = (0, 0, 1, 1)
```

空图层、几何损坏、驱动不支持全部退化成 `(0, 0, 1, 1)`。拿这个值去
`set_spatial_filter` 或算分辨率时没有任何提示。改法：空图层返回 `None`
或 `(nan, nan, nan, nan)`，真异常照原样抛。

### A7 `GeometryShadow._try_build_` 用 `eval` 拼函数名

> 已改。模块级预建 `_CREATE_GEOM_FROM_` 字典（键是 `CreateGeometryFrom` 之后
> 的部分，实测 6 个：`Envelope`/`EsriJson`/`GML`/`Json`/`Wkb`/`Wkt`），
> `_try_build_` 改为查表，表里没有的类型直接跳过。WKT 与坐标两种解析实测正常。

位置：`geometry.py:22`。

```python
geom_shadow = eval(f'ggdal.CreateGeometryFrom{stype}')(item)
```

`Wkb`/`Json`/`EsriJson`/`Gml`/`Wkt` 逐个尝试，每次都重新 `eval` 字符串。
改法：`getattr(ggdal, f'CreateGeometryFrom{stype}')`，模块级预建
`{'Wkb': ggdal.CreateGeometryFromWkb, ...}` 字典更好。

### A8 拼写错误 3 处（其一是公开 API）

- `targe` 系列：`crs.py:99`（`targe_bounds`）、`crs.py:123`
  （`_init_targe_bounds_`）、`crs.py:189`（`_world_in_targe_`）、
  `crs.py:239`（`frame_in_targe`）、`crs.py:244`（`world_in_targe`），
  应为 `target_*`。
- `DriveStatistics`：`driver.py:767`、`gma/driver.py:3`，应为
  `DriverStatistics`。
- `_vecotor_translate_`：`warp.py:316`，应为 `_vector_translate_`。

`DriveStatistics` 与 `targe_bounds` 对外，改名要留过渡别名并在站点同步。

> 已改。`crs.py` 共 45 处：`target_bounds` 15、`_init_target_bounds_` 2、
> `_world_in_target_` 3、`_world_in_target`（缓存）5、`frame_in_target` 4、
> `world_in_target` 14、`wtype = 'target'` 2。三个对外名
> （`targe_bounds`、`frame_in_targe`、`world_in_targe`）在 `MapBoundary` 上
> 留只读 property 别名，内容与正名一致（`bounds` 与几何 `bounds` 逐项比对通过）。
> `driver.py` 类改 `DriverStatistics`，文件末尾留
> `DriveStatistics = DriverStatistics`，`gma/driver.py` 两个名字都导出；
> `warp.py` 的 `_vecotor_translate_` 改 `_vector_translate_`（私有，无别名）。
> 遗留：站点 `crs`/`driver` 页仍是旧名，未同步。

### A9 `gma.__version__` 报 3.0.3，与仓库 3.0.6.2、站点 3.0.6 不一致

`gma/__init__.py` 用 `importlib.metadata.version(__name__)` 取安装元数据，
site-packages 里的 dist-info 还是 3.0.3。不是代码缺陷，但会让"按版本判断
行为"的排查失真，重装或 `pip install -e` 前先对齐。

### A10 四个 `__del__` 未防半初始化，构造失败时再抛一个 AttributeError

> 已改。四处改成 `giot = getattr(self, '_giot', None)` 后判空再关。

位置：`layer.py:2885`、`dataset.py:1042`、`dataset.py:1878`、`geodatabase.py:213`。

```python
def __del__(self):
    self._giot.close_opened()
```

`_giot` 在 `__init__` 末尾才赋值，前面任何一步抛异常，对象析构时就会再抛
`AttributeError: 'Layer' object has no attribute '_giot'`。实测
`gio.Layer('不是几何文本')` 原本会先抛 `GeomError`，解释器后面还会再打一段
异常栈，把真正的错因埋掉。

### A11 `Feature.__init__` 不接收已经构造好的 `Geometry`

> 已改。`Feature.__init__` 遇到 `Geometry` 时直接沿用，类型冲突才报错，
> 坐标系不同时先转换，不再二次构造。

位置：`feature.py:80-82`。

```python
geom = Geometry(geom, gtype, crs)   # geom 本身是 Geometry 时直接报错
```

`_norm_feature_`（`layer.py:3176`）本来就把 `Geometry` 交给
`Feature(feature, ftypes = self.ftypes)`，但 `Feature.__init__` 又把几何传给
`Geometry(data, gtype, crs)`，触发
`ParameterError: Cannot set gtype, since data is a Geometry!`。
实测 `mem.add_feature(gio.Feature(gio.Geometry('POINT (116 40)', crs = 4326),
[12.5], ftypes = mem.ftypes))` 原本必失败，改后可正常入表。

---


## 三、B 档：命名与文档（7 条）

### B1 模块 docstring 缺失

`_algos/geo` 14 个文件里 13 个没有模块说明（只有 `_deps.py` 有），
`gma/driver.py` 也没有。模板 §八要求模块一句话。

> 已改。13 个文件各补一句中文说明，`gma/driver.py` 同步补；顺带把各文件
> 末尾统一成单换行。

### B2 `gio.py` 的表格被压成一行

`gio.py:10-22`：`|Item|Type|Description| |---|---|---|` 与 13 个表格行全挤在
一个段落里，`help(gma.gio)` 输出不可读。改法是恢复成真正的多行表格，
模块 docstring 收缩为一句导语，明细留给站点页。

> 已改。表格整体删除，模块说明收为一句导语加三段 Examples，明细交给站点
> `gio` 页。

### B3 私有属性未私有化 35 处

`sql.py` 占 26（`self.where`、`self.geom`、`self.fields`、`self.layer`、
`self.vrt_ds` 等），其余在 `crs.py` 5 处、`base.py` 2 处、`vrt.py` 2 处。
模板 §三要求属性 `_x`。

> 已改，实际范围大于预估：`sql.py` 56 处（含常量 `sql_operators` →
> `SQL_OPERATORS`）、`layer.py` 18 处（含 3 处跨文件引用该常量）、`crs.py`
> 12 处、`base.py` 7 处、`vrt.py` 10 处。
> 改名时漏掉 `getattr(self, 'keep_geom')` 这一处字符串引用，该处静默失效，
> 导致几何列被无条件保留，已一并修正。

### B4 私有方法未以 `_x_` 收尾 5 处

`CoordinateReferenceSystem._central_longitude`（`crs.py:383`）、
`Dataset._info`（`dataset.py:1206`）、`Dataset._jupyter_info`
（`dataset.py:1211`）、`Layer._first_fid`（`layer.py:3022`）、
`Layer._jupyter_info`（`layer.py:3135`）。

> 判定为误判，不改。五个目标均带 `@property`，属模板 §三 的私有属性 `_x`
> 口径，现状已合规。AST 全量扫描确认 `_algos/geo` 内"非 property 且未以
> `_` 收尾的私有函数"为 0。

### B5 `Base` 后缀口径不一

`SQLBase` 可实例化（不定义流程、子类只覆盖属性），按 §三 补充第 4 条不该带
`Base`；`DatasetAlgebraic`、`DatasetAnalysis`、`LayerSpatialite` 是 mixin，
模板没定义这类命名。建议模板补一条：mixin 用 `XxxMixin`。

> 已改。`SQLBase` → `SQLBuilder`（3 处），三个 mixin 更名为
> `AlgebraicMixin`、`AnalysisMixin`、`SpatialiteMixin`（各 2 处）并补中文
> 类说明；模板 §三 已补 mixin 命名一条。

### B6 公开层直接导入类名与函数名

`gio.py:38-44`、`driver.py:3` 全是 `from ._algos.geo.x import Y`，
`__module__` 指向 `gma._algos.geo.*`，`help()` 与站点路径跟 `gma.gio.Y`
不一致。模板 §九第 3 条要求别名导入后再赋值。

> 已改。`gio.py` 改为 6 个模块别名导入 + 9 个类赋值 + 4 个薄壳工厂函数，
> `driver.py` 同改；四个工厂函数与类的四段文档写在公开层，算法层只留一行
> 中文。类的 `__module__` 仍指向 `gma._algos.geo.*`，这是别名赋值的固有
> 行为，未强制改写，以免切断 `inspect.getsource` 的源码定位。

### B7 `Returns` 与实现不符

`driver.py:138-141`、`driver.py:557-560` 标 `list`，实际返回 `dict`；
大量内部方法 `Returns` 只写 `The result.`，没有类型信息。

> 已改。38 处 `The result.` 全部换成具体说明，并纠正 6 处类型标注错误：
> `_set_creation_options_info_`、`_set_open_options_info_` 与四个
> `*_options_info` 属性实为 `dict`。另有两处文档首行改为大写开头。

---

## 四、C 档：结构与优化（10 条）

### C1 依赖入口放错位置

`_algos/geo/__init__.py` 只有 3 行空行，真正的入口是 `base.py`：它
`from ..core import ...` 一次转出 9 个名字，pyflakes 在 `base.py` 报 11 条
未使用/重复导入。模板 §二要求入口在 `__init__.py`，`base.py` 只留函数。

> 已改。`geo/__init__.py` 成为依赖入口：`from ..core import (...)` 18 个名字
> （含 `init_data`、`is_iterable`）、`ggdal` 由 try/except 取 `_core`，失败时
> 走 `_deps._explain_dll_error_`。11 个模块头部改为按归属拆两条：依赖名
> `from . import (...)`，base 自有工具 `from .base import (...)`；函数内的延迟
> 导入保留缩进，不再落到模块级。`base.py` 头部收成一条 `from . import (...)`
> 并继续再导出这些名字，旧写法 `from .base import error` 不会断。
> 连带：`core/__init__.py` 末尾补 `from .tools import init_data, is_iterable,
> keep_iterable`，`arrmt/__init__.py` 的 `from ..core.tools import keep_iterable`
> 一并改为从 `..core` 取。

### C2 跨包深导入 11 处

`crs.py:455,662`（`..carto`、`..carto.utils`）、
`dataset.py:851,852,1410,1463`（`..spmis.*`、`..carto`）、
`feature.py:150`、`geometry.py:381,893`、`layer.py:3556,3656`。
应改成经 `..carto` / `..spmis` 的 `__init__.py` 取用。

> 已改。`carto/__init__.py` 末尾补 `from .utils import to_bytes_io`，
> 三处 `from ..carto.utils import to_bytes_io`（`crs`、`feature`、`geometry`）
> 改为 `from ..carto import to_bytes_io`；`dataset.py` 两处
> `from ..spmis.meatran/prepare import ...` 改为 `from ..spmis import
> SpatialMeasure, init_points`。`from ..carto import utils` 四处不动：方法体内
> 还用了 `utils.PolyCollection`、`utils.LineCollection` 等成员，取模块对象本身
> 即符合"经包入口取用"，拆成逐个函数名反而把绘图族拆散。`from ..spmis import
> interp`、`from ..carto import resources` 原本已是入口写法，保留。函数内延迟
> 导入的位置未变，`geo` 与 `carto`、`spmis` 的循环依赖照旧靠调用期解开。

### C3 无 `static.py`，常量散落

`crs.py:6-12`（`UNIT_DEG_X/Y`、`DEFAULT_BOU_*`）、`crs.py:78`
（`PLANETS_RADIUS` 10 项）、`base.py:239`（`CHARACTERS`）。
模板 §六要求进 `static.py`，每节一句注释写用途与出处。

### C4 open 选项用了 creation 选项表

`driver.py:151-158`：`_set_open_options_info_` 取
`env.RasterConfig['creation.options']` 当打开默认值，而 `env` 里没有
`open.options` 键。实测 `RasterDriver('GTiff').open_options_info` 的键是
`NUM_THREADS`、`GEOTIFF_KEYS_FLAVOR`、`GEOREF_SOURCES`、`SPARSE_OK`、
`IGNORE_COG_LAYOUT_BREAK`、`COLOR_TABLE_MULTIPLIER`，不含 `COMPRESS`、
`BIGTIFF`；而代码只在 `k in self._open_opts` 时回填，所以这段目前是空转。
改法：要么新增 `env.*Config['open.options']`，要么删掉这段。

> 已改。`RasterConfig` 与 `VectorConfig` 各新增 `'open.options': {}`，
> `_set_open_options_info_` 三处改取该键。实测把它设为
> `{'GTiff': {'NUM_THREADS': 'ALL_CPUS'}}` 后，
> `open_options_info['NUM_THREADS']['current']` 就是 `ALL_CPUS`，回填机制
> 生效；默认留空，行为与改前一致。

### C5 巨型文件与巨型类

`layer.py` 3989 行 / `Layer` 61 个方法；`dataset.py` 2189 行 / `Dataset`
80 个方法；`crs.py` 2243 行 / `CoordinateReferenceSystem` 33 个方法。
按主题拆文件（字段操作、几何算子、导出各一文件），mixin 独立成模块。

> 不做。按容量拆完 `layer.py` 仍有 1400 行以上，而 `SpatialiteMixin` 的
> 55 个方法是字母序堆放、没有主题边界，按容量拆只是把一个巨型文件摊成几个
> 中文件，改动风险抵不上收益。真要动，得先给这 55 个方法定出主题分组。

### C6 可变默认参数 32 处

`open_file`/`open_vector`/`open_raster` 各 3 个 `[]`，
`create_layer(options={})`、`interpolation(ipt_opts={})`、
`vrt.add_layer(**{})`、`open_ex(...=[])` 等。改 `None` + 函数内建；
A1 是其中已经实测出错的路径。

> 已改。27 处全部改 `None` + 函数首行内建，`_algos/geo` 内已无可变默认值。
> 其中 `raster_translate(optional={})` 是真缺陷：函数内会 `optional.pop()`，
> 连续两次调用互相污染；其余 26 处只读，属风格问题。`set_gcps` 的默认值
> 非空，内建时原样保留。

### C7 吞异常 10 处

`geometry.py:25`（`pass`）、`geodatabase.py:244,502`、
`crs.py:284,303,596`、`layer.py:3320`、`_deps.py:73,84,158`。
保留可解释的兜底，但每条要写清"哪种输入会走到这里"；`_deps.py` 属诊断
工具，可以留。

> 已改。geo 内 `except` 分支共 14 个，需要处理的 6 个：
> `geometry._try_build_`（该解析器认不出这种输入，换下一个）、`crs.py` 三处
> （EPSG 编号不是整数 / 本版本没有该格式的导入接口 / 缺 `conversion` 段）、
> `geodatabase.py` 两处（名字属于矢量图层而非栅格数据集 / 该驱动无矢量
> 能力）。前三条同时收窄了异常类型，六处都补了注释说明什么输入会走到这里。
> `_deps.py` 三处属诊断工具，保留。

### C8 无 gio 专属异常基类

现用 7 个散异常：`FormatError`、`GeomError`、`TranslateError`、
`ParameterError`、`LayerError`、`FieldError`、`SpatRefError`，没有共同父类。
建议加 `class GeoError(GMAError)` 并让 7 个继承它，外部只需 `except GeoError`。

> 已改。`core/error.py` 在 `GMAError` 之后新增
> `class GeoError(GMAError)`（一行摘要"空间数据与几何操作的异常基类"），排在
> 各模块错误类之前；8 个细分异常改为继承它：`GeomError`、`TranslateError`、
> `SpatRefError`、`ParameterError`、`FormatError`、`LayerError`、`FieldError`、
> `MethodError`（原报告漏了 `MethodError`，`SpatRefError` 只被 `geo/crs.py`
> 使用，两者都在 geo 语义内）。`PlotError`、`SpmisError`、`ArrmtError`、
> `ClimetError`、`RSVIError`、`ProjError` 仍直接继承 `GMAError`。
> 同时把 geo 包内 15 处裸 `raise error.GMAError(` 收进 `GeoError`：
> `dataset.py` 5、`geodatabase.py` 7、`base.py` 1、`layer.py` 2。消息文本未变，
> 既有 `except GMAError` 与 `except <细分>` 都照旧命中。
> 遗留：`Dataset(Layer)`、`add_feature` 传错字段类型这两条路径，报错来自
> `core/dtypes.py` 的 `get_raster_dtype`、`get_field_dtype`，仍抛裸 `GMAError`。
> core 被 carto、climet 共用，不宜挂 `GeoError`；正解是 geo 入口先做类型校验，
> 归到 A4"入口显式拦截"里做。
> 另：`gio` 目前不导出任何异常类，外部要 `except GeoError` 得走
> `gma._algos.core.error`。是否把 `GeoError` 提到 `gio` 命名空间并同步站点，待
> 定。

### C9 错误文案不合三段式

`driver.py:17` 抛 `Driver(NoSuchDriver) is incorrect!`，缺"可选项"那一段，
实测 `VectorDriver('NoSuchDriver')` 只回这一句。改成
`Undefined driver 'X'. Please select one from ...`，与 `FormatError` 现成格式对齐。

> 已改，文案是
> `Driver(NoSuchDriver) does not exist. Please check the name in
> gma.driver.DriverStatistics.`：哪错了、实际取值、去哪查，三段齐全。

### C10 pandas 未做可选依赖保护

`layer.py:2973,3978` 在函数内 `import pandas`，无 try。缺 pandas 时用户拿到
裸 `ImportError`。改成 `error.LayerError('pandas is required for to_pandas!')`，
或在包入口统一探测。

> 判定为报告误判。`setup.py` 的 `install_requires` 已把 pandas 列为硬依赖
> （`pandas >= 3.0.3`），不存在"装了 gma 却没有 pandas"的合法场景。
> 真正的问题是导入位置不一致：`layer.py` 两处在函数内导入，而 `carto`、
> `arrmt`、`spmis` 都在顶层导入。已把 pandas 收进 `geo/__init__.py` 转出，
> `layer.py` 从 `.` 取 `pd`，顺带把那处 `from io import BytesIO` 改为使用
> 入口已转出的 `io`。

---

## 五、验收清单对照（模板 §十）

> 下表是审计时点的快照，逐条结论以各章节末尾的说明为准。

- ✓ 行宽 ≤ 88、无行尾空白：16 个文件全 0。
- ✓ `BOM=False`、`CRLF=0`：16 个文件全 0。
- ✓ 不留备份与临时脚本：`_algos/geo` 下只有 14 个 `.py`。
- ✗ 模块说明均为一句话：13/14 缺；`gio.py` 是 6 行导语 + 压坏的表。
- ✗ 算法文件无 `from ..core`：`base.py:3`、`base.py:13`。
- ✗ 私有方法 `_x_`：5 处不带尾下划线。
- ✗ 无常量硬编码：`crs.py` 7 个模块级常量、`base.py` 1 个。
- ✗ 异常类型与文案：无 `GeoError` 基类；`Driver(...) is incorrect!` 缺可选项。
- ✗ 缺陷复测：A1~A8 待修。
- △ 基类带 `Base`、具体类不带：`SQLBase` 可实例化；3 个 mixin 未定义命名。
- △ 公开函数为薄函数、文档四段齐：对外文档齐（120/120 审计通过），
  但公开层是重导出，`__module__` 指向内部。
- △ `py_compile` / `pyflakes`：编译通过；`base.py` 报 11 条
  （`gio.py`/`driver.py` 的重导出告警可忽略）。
- — 模板方法统一：不适用（IO 型包）。
- — 数值回归一致：不适用；建议改为读写一致性回归。

---

## 六、怎么复现

脚本都在 `C:\Users\suppe\Doubao\chats\2026-12-21\`：

- `_gio_scan.py`：导入表、类与方法、命名违规、写法违规、常量、缺 docstring。
- `_gio_probe.py`：驱动签名、open 选项、create 形状、`__module__`、
  模块 docstring。
- `_gio_probe3.py`：`SQLBase` 构造缺陷、`add_stats_fun` 原因链、
  `Layer.rotate` 连调两次。
- `_gio_probe4.py`：A1 的默认参数污染（3DPolygon → Polygon）。
- `_gio_probe5.py`：A4 的只读源写操作静默失败。
- `_gio_probe6.py`：对外方法签名核对、`set_nodata` 落盘。
- `_gio_probe7.py`：吞异常与兜底返回值的全量清单。

复跑（`PYTHONIOENCODING` 必须设，否则中文乱码）：

```powershell
$env:PYTHONIOENCODING = 'utf-8'
& C:\Users\suppe\anaconda3\python.exe `
  C:\Users\suppe\Doubao\chats\2026-12-21\_gio_probe4.py
```

---

## 七、建议改造顺序

1. **先改模板**：补"IO/数据结构型包"一节，写入 `_create_`/`_open_` 模板、
   类再导出、读写一致性回归。没有这一节，后面每条都缺判据。
   ——已完成（模板 §十）。
2. **A1~A3**：默认参数污染、`SQLBase` 构造、`add_stats_fun`。都在
   `sql.py`/`vrt.py`，改动面小，回归特征是"两次调用的几何维度一致"。
   ——已完成。
3. **C1~C3**：依赖入口归位、跨包深导入归口、建 `static.py`。会动所有文件的
   import 头，适合一次做完、一次 `py_compile`。
   ——已完成。`static.py` 收 6 个边界常量 + 行星半径 + 字符集；`geo/__init__.py`
   建为依赖入口，11 个模块头部按"依赖 / base 自有"拆两条；跨包导入改走
   `..carto`、`..spmis` 入口；`core/__init__.py` 补导出三个工具函数。
4. **A4~A7 + C8**：写操作校验、`add_field` 补参、`bounds` 兜底、`eval` 换
   `getattr`、加 `GeoError` 基类。都是"入口显式拦截"，可逐条独立提交。
   ——A4、A5、A6、A7、C8 已完成（A4 只落矢量侧 `add_field`/`add_feature`，
   栅格侧写方法待 `open_ex` 带出 flag）。
5. **B 档收尾**：A8 拼写、B2 表格、B3/B4 私有化、B1 模块一句话。
   ——已完成。A8、B1~B3、B5~B7 已改；B4 复核后判定为误判。
   26 项回归全绿。
6. **C5 拆分文件放最后**：纯结构搬家，回归靠第 1 步定下的读写一致性脚本。
   ——不做。`layer.py` 按容量拆完仍有 1400 行以上，`SpatialiteMixin` 的
   55 个方法现在是字母序堆放、没有主题边界，强行按容量拆只是把一个大文件
   摊成几个中文件，收益抵不上改动风险。
7. **C4、C6、C7、C9、C10**：都是入口小改，逐条独立。
   ——已完成。C10 判定为报告误判（pandas 是硬依赖），改为统一导入位置。
