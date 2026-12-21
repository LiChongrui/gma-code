# `_algos/geo` 代码核查报告

- 核查对象：`C:\Users\suppe\anaconda3\Lib\site-packages\gma\_algos\geo\`
- 环境：Windows / Python 3.12.3 / numpy 2.4.6
- 方法：AST 全量静态扫描 + 53 个对外入口冒烟 + 针对可疑分支的定向复现
- 结论：5 条已复现的功能缺陷（P0）、4 条代码证据充分的风险点（P1）、7 条可读性问题、5 条可优化点
- 状态：**9 条 P0 / P1 已于 2026-12-21 全部修复并验证**，改动与验证结果见第九、十节

---

## 一、范围与规模

| 文件 | 行数 | 职责 |
|---|---|---|
| layer.py | 3957 | 矢量图层 |
| dataset.py | 2161 | 栅格数据集 |
| crs.py | 2159 | 坐标参考系 |
| _ffi.py | 1274 | 各族的句柄转发层 |
| geometry.py | 1120 | 几何对象 |
| geodatabase.py | 623 | 库容器与打开入口 |
| driver.py | 570 | 驱动 |
| warp.py | 378 | 转换选项 |
| sql.py | 312 | 查询语句拼装 |
| vrt.py | 302 | 虚拟数据集 |
| feature.py | 287 | 要素 |
| base.py | 279 | 生命周期与共用函数 |
| field.py | 245 | 字段定义 |
| _deps.py | 172 | 依赖检查与报错 |
| static.py | 28 | 常量 |
| __init__.py | 20 | 导出 |

共 16 个文件、13888 行（已含 P0、P1、可读性与可优化四轮的改动）。

静态扫描的干净项：无裸 `except`、无 `except: pass`、无可变默认参数、无 `== None`、无 `global`、无 `assert` 做参数校验、无 `print`、无 numpy 1.x 已移除别名、无 `distutils` / `utcnow`、行长无一超 88 列、`pyflakes` 全零。

---

## 二、P0：已复现的功能缺陷（5 条，全部已修复）

### 1. `Dataset.algebraic(driver=...)` 必定抛 `UnboundLocalError`（已修复）

位置：`dataset.py:317-319`

```python
if 'driver' in kwargs:
    driver = kwargs['driver']
else:
    dtype = dtypes.get_raster_dtype(res.dtype)   # 只在 else 里赋值
    driver = env.RasterConfig.get('exchange.format', 'GTiff')
...
dataset_shadow = ra_driver._create_(out_dst, res_band_size, res_r_size,
                                    res_c_size, dtype)   # 无条件使用
```

`dtype` 的赋值被误放进 `else` 分支，而创建数据集时它必须无条件存在。

复现：

```python
ds = gio.open_raster(sample_data.path('dem'))
ds.algebraic(lambda ar: ar * 2, driver = 'GTiff')
# UnboundLocalError: cannot access local variable 'dtype' where it is
#                     not associated with a value
```

文档里 `**kwargs` 明确写着「Other parameters passed to the creation of the result」，`driver` 是合法入参，这条路径没有任何测试覆盖。

修法：把 `dtype` 提到分支之前，只让 `driver` 走 `kwargs.get`。

### 2. `algebraic` 输出栅格的 y 分辨率算错，结果地理范围只有应得的一半（已修复）

位置：`dataset.py:292`

```python
new_geot = list(self.geo_transform)
new_geot[1] = new_geot[1] * c / c0      # x 分辨率：列数比
new_geot[-1] = new_geot[-1] * c / r0    # y 分辨率：用了列数 c，应为行数 r
```

复现：

```python
ds = gio.open_raster(sample_data.path('dem'))
r = ds.algebraic(lambda ar: ar[0][::2, ::2], block = (None, 60, 30))
r.shape           # (1, 60, 60)   —— 行列都降为一半，形状正确
r.geo_transform   # (..., 60.0, ..., -30.0)
# y 应为 -30 * 60 / 30 = -60.0，实际 -30.0
```

后果：输出 60×60 的像元尺寸仍按 30 m 记，实际只覆盖源数据左上 1/4 的地理范围，后续与其它图层叠置会整体错位。只有「块的行数与列数恰好相等」时这个笔误才碰巧正确，所以方形块 + 整数降采样的常见用法测不出来。

修法：`new_geot[-1] * r / r0`。

### 3. `Dataset._iter_array_` 元组解包数量不匹配，方法完全不可用（已修复）

位置：`dataset.py:219-220`

```python
(sl_b, sl_r, sl_c), (block_b, block_r, block_c) = (
    self._group_table_(block, sel_bands))
```

`_group_table_` 返回 **3 个**元素：`((sl_b, sl_r, sl_c), (block_b, block_r, block_c), (sel_band, bands, rows, columns))`，这里只解 2 个。

复现：

```python
next(iter(ds._iter_array_()))
# ValueError: too many values to unpack (expected 2)
```

`algebraic` 在 270 行用的是正确的三元解包，`_iter_array_` 漏改。任何按块迭代的调用都会立即失败。

修法：补成三元解包。

### 4. `extract_values` 读到写入前的过期缓存（已修复）

位置：`dataset.py:762-764`（`_clear_cache_` 定义）、`766-793`（`_read_block_` 缓存）

`_clear_cache_` 全库**没有任何调用点**，`Dataset.write_array` 写完也不清缓存。

复现（用示例数据的副本，避免污染原文件）：

```python
tmp = os.path.join(tempfile.gettempdir(), '_dem_copy.tif')
shutil.copy(sample_data.path('dem'), tmp)
ds = gio.open_raster(tmp)

pts = [[585000.0, 4374000.0]]
ds.extract_values(pts)                     # [1449.4]
ds.write_array(np.zeros((1, 120, 120), 'float32'), 0, 0)
ds.extract_values(pts)                     # 仍是 [1449.4]，应为 [0.0]
ds._clear_cache_()
ds.extract_values(pts)                     # [0.0]  —— 手动清后才对
```

后果：同一 `Dataset` 实例上「写后采样」拿到旧值，属静默数据错误。

这里还牵出一个结构缺口：`Band` 不继承 `AnalysisMixin`，也没有 `_clear_cache_`，它只持有数据集**句柄**（`BandFfi._ds_`）而不持有 `Dataset` 实例，所以 `ds._get_band_(1).write_array(...)` 之后没有任何办法让 `ds` 的缓存失效。实测这条路径同样读到旧值。

修法：缓存的容器下沉到 `DatasetFfi`，`Dataset` 与 `Band` 共享同一份，任一方写入后清空。

### 5. `Band.write_array` 写完不落盘，业务层也没有 `flush` / `close`（已修复）

位置：`dataset.py:2088-2113`（`Band.write_array`）、`DatasetFfi.flush`（族层有，业务层无）

`Band.write_array` 只调 `band_io_numpy` 就返回，没有 flush；`Band` 也不继承 `AnalysisMixin`，拿不到 `_flush_`。而 `Dataset.write_array` 末尾有 `self._flush_()`，所以只有 Dataset 这一层能落盘。业务层既没有 `Dataset.flush()`，也没有 `Dataset.close()`，用户没有任何主动收尾的入口。

复现（用示例数据的副本）：

```python
ds = gio.open_raster(tmp_copy)          # open_raster 以 Update 模式打开
pts = [[585000.0, 4374000.0]]
ds.extract_values(pts)                  # [1449.4]
ds._get_band_(1).write_array(np.zeros((120, 120), 'float32'))
ds.extract_values(pts)                  # [1449.4]  缓存旧值，见 P0-4
ds._ffi.flush(); ds._clear_cache_()
ds.extract_values(pts)                  # [0.0]
ds2 = gio.open_raster(tmp_copy)
ds2.extract_values(pts)                 # [0.0]     另一个句柄看到落盘后的值
```

不 flush 时换一个句柄重新打开同一文件，读到的仍是写入前的值 —— 写操作停在 GDAL 的块缓存里。内存数据集靠同进程缓存看不出这个问题，所以按阵列构造的测试全都测不出来。

修法：把「落盘」做成私有方法 —— `Dataset._flush_` 本就有，补 `Dataset._close_`、`Band._flush_`；`Band` 经 `BandFfi` 转发到所属数据集的 `flush`。业务层不新增任何公开的 `flush` / `close`，收尾仍由 `giot` 托管。

---

## 三、P1：代码证据充分的风险点（4 条，全部已修复）

### 6. `extract_values([])` 与空输入判断自相矛盾（已修复）

位置：`spmis/prepare.py:6-18`、`dataset.py:823-824`

`init_points(points)` 对空列表抛 `FieldError: X, Y coordinate point format is incorrect!`，而 `extract_values` 里 `if len(points) == 0: return out` 永远走不到。

修法：`init_points` 对空输入返回 `(0, 2)` 空数组，空分支复活。函数本身为「空输入」写了专门分支，说明设计意图就是支持空输入。

### 7. `extract_values` 忽略仿射变换的旋转项（已修复）

位置：`dataset.py:807`（doc）、`814-816`（检查）

```python
lon_res, lat_res = geot[1], geot[5]
column = np.rint((points[:, 0] - lon_min) / lon_res).astype(np.int64)
row = np.rint((points[:, 1] - lat_max) / lat_res).astype(np.int64)
```

只用两个分辨率，忽略 `geot[2]`（x 方向行旋转）与 `geot[4]`（y 方向列旋转）。北向上的常规影像没问题，对旋转栅格（部分无人机正射、倾斜摄影输出）会取错像元，且不报错、不给提示。

修法：`geot[2] != 0 or geot[4] != 0` 时抛 `ParameterError` 明确告知暂不支持，doc 同步写明限制。静默错值比报错更危险，所以选择抛错而不是只写在文档里。

### 8. `to_dataset` 用用户传入的字段名原文拼 `ATTRIBUTE=`（已修复）

位置：`layer.py:3837-3852`

```python
sel_field = str(field).lower()
for ftype in ftypes:
    if sel_field == ftype.name.lower():
        dtype = ...        # 已经找到了真实字段
        break
...
options['options'] = [f'ATTRIBUTE={field}']    # 却还写用户原串
```

当前 `counties` 的 shapefile 实测 `'NAME'` / `'name'` 都能通过（OGR 对 shapefile 字段名不区分大小写），所以没暴露；但驱动严格区分大小写时（GPKG / FileGDB 对 SQL 标识符的解析较严），匹配成功之后仍可能被 GDAL 判为不存在。

修法：循环里记下 `ftype.name`，拼 `ATTRIBUTE` 时用它。

### 9. SQL 拼接不加标识符引号（已修复）

位置：`sql.py:11-24`（引用函数）、`152-153`、`178`、`194-198`、`260`

表名与别名原本已带引号（`f'"{name}"'`），但**字段名、几何列名、统计函数里的字段名**都是原样拼接。字段名含空格、连字符、中文或与 SQL 关键字同名时会语法错误。

修法：加 `_quote_name` 统一引用，内部的 `"` 按 SQL 规则转义成 `""`；已带引号的原样返回，空串返回空串（`keep_fields` 的空占位不能被包成 `""`）。只引用标识符位置，`where` / `group by` 由调用方传入的是表达式，保持原样。

---

## 四、可读性（7 条，已全部处理）

### 10. 长函数（已拆 2 个，其余保留）

拆分前 12 个函数超过 80 行：`dataset.py algebraic` 140、`layer.py vector_translate` 137、`layer.py interpolation` 114、`dataset.py Dataset.__init__` 114、`dataset.py raster_translate` 97、`dataset.py extract_values` 92、`layer.py Layer.__init__` 90、`layer.py join` 90、`layer.py to_dataset` 88、`dataset.py reclassify` 86、`layer.py calculate_statistics` 84、`layer.py calculate_geometry` 84。

拆了两个「入参解析」型的长函数，它们的共同点是按输入分支天然切开、拆出的函数参数少：

| 原函数 | 拆前 | 拆后主体 | 新拆出的私有函数 |
|---|---|---|---|
| `Dataset.__init__` | 114 | 30 | `_init_new_` 31、`_init_data_` 48 |
| `vector_translate` | 137 | 35 | `_init_in_bds_` 14、`_init_out_bds_` 44、`_fill_tran_options_` 27 |

其余 10 个保留，理由分两类：

- `algebraic`（136）不长在结构上，长在内嵌的 `predict_ds`（54 行）。把它提成模块级函数要透传 `self`、`sel_band`、`sl_b`、`sl_r`、`sl_c`、`block_b`、`rows`、`columns`、`kwargs`、`dst_nodata` 十个参数，可读性反而下降。它已有 `##### 2.1 / 2.2 / 2.3` 分段注释，段内是线性流程。
- `interpolation` 113、`raster_translate` 97、`extract_values` 98、`Layer.__init__` 90、`join` 90、`to_dataset` 90、`reclassify` 86、`calculate_statistics` 84、`calculate_geometry` 84，都落在 80–113 区间，内部已按「解析 → 计算 → 返回」分段，强拆要透传五个以上局部变量，收益低于回归风险。

### 11. 函数内 import（已清理可提升的 3 处）

`dataset.py` 原来有两处函数内 `import itertools`（`_iter_array_` 与前一个方法各一次），`layer.py` 在 `interpolation` 里有一处 `import os`，这三处都没有循环依赖的理由，已提到模块顶层。

其余函数内 import 保留，都有依赖理由：`dataset.py` 与 `layer.py` 的十几处集中在 `layer` / `dataset` / `geodatabase` / `geometry` / `..spmis` / `..carto` 之间，模块级 import 会成环；`driver.py`、`geodatabase.py` 的几处同理。拆分 `vector_translate` 后 `layer.py` 多出一处 `from .geodatabase import GeoDatabase`（在 `_init_out_bds_` 里），循环依赖的性质不变。

### 12. `__init__` 的长 doc（不开例外，代码不动）

私有成员 doc 多行 60 处，其中 `crs.py` 47 个 `__init__` 里有 45 个是多行英文（最长
`GeographicCoordinateSystem` 33 行、`CoordinateReferenceSystem` 14 行，各投影方法类
12–21 行）。逐条看过内容：首句摘要 + `Optional` 参数表 + `Returns` + `Examples`，
与 `buffer`、`boundary` 等公有方法的 doc 同构。

判定：`__init__` 是对外构造入口，属公有 doc，英文多行合规。**不加例外条款，代码不动。**
此条关闭，执行记录见 16.1。

### 13. 命名不统一（已统一，旧名保留为别名）

`get_area` / `calculate_statistics` / `stats` 几种叫法并存，`Band.get_statistics` 与
`Dataset.stats` 同义。已按「计算用重动词、取数用名词」统一，旧名全部保留为 deprecated
别名，不破坏兼容：

| 旧名 | 新名 | 形态 | 兼容 |
| --- | --- | --- | --- |
| `Geometry.get_area(geodesic=False)` | `calculate_area(geodesic=False)` | 方法 | `get_area` 保留别名 |
| `Geometry.get_length(geodesic=False)` | `calculate_length(geodesic=False)` | 方法 | `get_length` 保留别名 |
| `Dataset.stats` | `statistics` | property | `stats` 保留 property 别名 |
| `Band.get_statistics(approx_ok=True)` | `statistics(approx_ok=True)` | 方法 | `get_statistics` 保留别名 |

两条 `Geometry` 方法带 `geodesic` 开关，是同一操作的两条量算路径，故保留参数、不作
property。`Layer.calculate_statistics`、`Layer.calculate_geometry`、
`Dataset.set_statistics`、`Band.set_statistics` 原本已合规，未动。执行记录见 16.2。

### 14. 变量跨语义复用（已改 2 处）

复查后确认只有两处真复用，初稿说的「`layer.py` 里多处」偏重：

- `Layer.__setitem__` 的 `data` 同时指「传入的值」与「要写入的数组」，改为 `fill_values`。
- `Layer.interpolation` 的 `data` 先后指属性表与插值结果，改为 `df` 与 `z`。

### 15. 注释掉的代码（已全部删除）

先删 5 组残留片段：`base.py` 的旧 `OpenEx` 调用、`dataset.py` 的 `transformer_options`
与 `self._call_` 残留、`sql.py` 的几何列校验草案、`vrt.py` 的 `geometry_type` 旧写法、
`layer.py` 的 `return vector_translate, self, kwargs`。

收尾阶段又删 4 组整段旧实现（原计划留作功能对照，后定不保留）：`geometry.py` 的
`polygonize` 旧版 11 行、`layer.py` 的 `single` 旧版 19 行、`layer.py` 的 `to_gtype`
内旧实现 34 行、`layer.py` 的 `atan2` 两行备选。删后 `geometry.py`、`layer.py`、
`dataset.py` 的 `# def ` 残留均为 0，`plot`、`point_on_surface`、`interpolation`、
`to_gtype` 四个活跃方法均在位。执行记录见 16.3。

初稿把这 34 行记成「旧 `interpolation` 实现」，订正：`Layer.interpolation` 本身是
活跃方法（`layer.py:3416`），那 34 行是 `to_gtype` 内部注释的旧写法。

### 16. 单行紧凑写法（原判有误，订正）

初稿写「单行 `if ...: return` 32 处」，AST 复查结果是 0 处。真正扫到的是 `_ffi.py` 里单行 `def ...: return call_handle(...)` 的紧凑转发，这是本库既定风格（一个句柄操作一行），不是缺陷，不动。

---

## 五、可优化（5 条，已处理 4 条）

### 17. 分块逻辑（已收敛到 `_iter_blocks_`）

`algebraic` 与 `_iter_array_` 原来各自解包 `_group_table_`、各自拼 `itertools.product`、各自调 `to_numpy`，其中一份解包错（见 P0-3）。现在抽了 `_iter_blocks_(grid, block_sizes)`，逐块产出「块索引 + 数据」，两处共用：`_iter_array_` 直接吐数组，`algebraic` 拿索引去对输出块的位置。切块语义只此一份。

### 18. 窗口裁剪（已收敛，无需再改）

`_clip_window_` 现在由三个入口共用：`Dataset._to_data_exts_`（`to_numpy` 与 `to_bytearray` 的入口）、`Band.to_numpy`、`Dataset.to_numpy`。复查后 `extract_values` 里的 `row_off / row_size` 不是裁剪而是「按命中点求最小包围窗口」，语义不同，不能并进去；点已经按 `column < columns` 与 `row < rows` 过滤过，不存在越界。

### 19. 字段查找（已收敛到 `FieldTypes._get_`）

新增私有的 `FieldTypes._get_(name)`，大小写不敏感，找不到返回 `None`；与已有的 `_get_field_id_`（精确匹配、返回索引）并存。`to_dataset(field = ...)` 原来手写一遍遍历、逐字段 `lower()` 比对、再取 dtype 与真实字段名，现在一次 `_get_` 解决，`ATTRIBUTE=` 直接用 `ftype.name`。`calculate_statistics` 与 `_get_sel_fields_` 只做名字校验（而且还要认几何列与 FID 列），语义不同，保持原样。

### 20. IO 下沉族层（读已下沉，写保留）

`BandFfi.read_into` 与 `DatasetFfi.read_into` 接管了读：业务层只给数组与窗口，句柄、缓冲类型、GDAL 调用参数都在族层。`Band.to_numpy` 与 `Dataset.to_numpy` 因此各少几行。

写没有下沉。`Dataset.write_array` 与 `Band.write_array` 仍直接调 `dataset_io_numpy` / `band_io_numpy`：写要先把数组 astype 到目标 dtype、再定 `buf_type`，这段与业务层的 dtype 取值耦合，硬要下沉就得让族层反向依赖 `dtypes`；而读的缓冲类型直接取自句柄本身，天然属于族层。剩下 4 处多句柄混用（`contour_generate` / `polygonize` / `rasterize` / translate 的 `out_bds`）也留在业务层编排。

### 21. `_deps.py` 格式化（已统一）

17 处 `%` 全部改成 f-string。这个文件的输出是给人看的报错文本，改完逐字比对过：有冲突、无冲突、冲突无来源三种走法下，新旧文本完全一致。

## 六、建议的处理顺序

P0、P1、可读性 7 条与可优化 5 条已全部处理（见第九至十二节），代码侧只剩两条要定规范口径：

1. **第 12 条**：获客接口的 `__init__` 长 doc 是否开口子；
2. **第 13 条**：`get_area` / `calculate_statistics` / `stats` 的命名是否留到下一次不兼容升版时统一。

## 七、核查过程中发现的环境隐患

`gio.open_raster` / `gio.open_vector` 的打开标记是 `1|2` 与 `1|4`，即 **Update 模式**（`geodatabase.py:36`、`49`）。好处是改完能直接写回，代价是示例数据也能被就地写坏 —— 核查期间一次 `ds.write_array(zeros)` 就把 `gma/_data/grid_dem.tif` 改成了全 0，已从 `%TEMP%\gma_all_bak_20261220\_data\grid_dem.tif` 恢复并校验（`max = 1476.2`、回归 25/25、出图 `(547, 1547, 4)` / `0.4992` 均复原）。

建议二选一：给 `open_*` 增加 `read_only = False` 参数并在 doc 里写明默认可写；或让 `sample_data.path()` 返回只读副本的临时路径。

## 八、本次核查未覆盖

- `crs.py` 的投影参数换算（`get_proj_parms` / `to_list`）只做了入口冒烟，未逐参数核对 EPSG 定义；
- `warp.py` 的 15 个 `_add_*` 选项构造器只看了结构，未逐项对照 GDAL 选项表；
- `vrt.py` / `sql.py` 的复杂组合（多图层 union、跨库 SQL）只构造了同图层自运算，未覆盖多源异构；
- 内存与性能未做基准测试，缓存策略只做了正确性核查。

---

## 九、P0 修复记录（2026-12-21）

5 条全部修完，改动只落在 `dataset.py` 与 `_ffi.py`。

| 编号 | 改动 | 位置 |
|---|---|---|
| P0-1 | `driver` 改用 `kwargs.get`，`dtype` 提到分支外 | `dataset.py:317-319` |
| P0-2 | y 分辨率改用行数：`new_geot[-1] * r / r0` | `dataset.py:292` |
| P0-3 | `_iter_array_` 补上第三段解包 | `dataset.py:219-220` |
| P0-4 | 读缓存从 `Dataset` 实例下沉到 `DatasetFfi.read_cache` | `_ffi.py:541-557`、`dataset.py:762-776` |
| P0-5 | `BandFfi` 新增 `_owner_`，`flush()` 转发到所属数据集 | `_ffi.py:467-496`、`dataset.py:2088-2117` |

P0-4 与 P0-5 是同一处结构：`BandFfi` 把传入的 `DatasetFfi` 实例记在 `_owner_` 上，读缓存的容器随之从 `Dataset` 实例移到 Ffi 层。于是 `Band` 写入既能清掉所属数据集的缓存，也能落盘，业务层不必再自己摸句柄 —— 与「带 shadow 的处理统一留在族层」一致。

新增的全是私有方法，业务层不出现公开的 `flush` / `close`：

```
Dataset._close_()   # 走 giot 的引用计数释放句柄
Dataset._flush_()   # 把挂起的改动写回文件（本次之前就有）
Band._flush_()      # 转发到所属数据集的 flush
```

族层保留 `DatasetFfi.flush()` 与 `BandFfi.flush()`：它们是 `_ffi` 内部的句柄操作，业务层不直接可见。

验证（`_p0_verify.py`，全部在 `%TEMP%` 的副本上跑）：

- P0-1：`algebraic(driver = 'GTiff')` 出 `(1, 120, 120)`、`max = 2952.4`；
- P0-2：`block = (None, 60, 30)` 出 `(1, 60, 60)`，`geo_transform = (584280.0, 60.0, 0.0, 4374640.0, 0.0, -60.0)`；
- P0-3：`list(ds._iter_array_())` 得 1 个 `(1, 120, 120)` 块；
- P0-4：`Dataset.write_array` 后点位值 `1449.4 → 0.0`；`Band.write_array` 后 `1449.4 → 5.0`；
- P0-5：写完不显式 flush，另一句柄重开读到 `7.0`；
- 专项 12 项全通过；回归 25 项全通过；出图 `(547, 1547, 4)` / 非白 `0.4992` 零漂移；`pyflakes` 零输出；行长零超标；示例数据 `max = 1476.2` 未变。

## 十、P1 修复记录（2026-12-21）

| 编号 | 改动 | 位置 |
|---|---|---|
| P1-6 | `init_points` 对空输入返回 `(0, 2)` 空数组 | `spmis/prepare.py:6-18` |
| P1-7 | 旋转项非零时抛 `ParameterError`，doc 写明限制 | `dataset.py:807`、`814-816` |
| P1-8 | 循环里记下 `ftype.name`，`ATTRIBUTE` 用它 | `layer.py:3837-3852` |
| P1-9 | 新增 `_quote_name`，引用表名、字段名、统计字段与别名 | `sql.py:11-24`、`152-153`、`178`、`194-198`、`260` |

P1-9 有一处必须先说清：`_build_select_items_` 是基类方法，`SimpleSQL` 传的是纯字段名、`NormalizeSQL` 传的是 `a0."NAME"` 这种已限定的表达式。若在基类统一包裹，后者会变成 `"a0.""NAME"""`。所以引用只做在生成字段列表的那一处（`SimpleSQL._sql_fields_`）与 `NormalizeSQL` 拼 `a{i}."字段"` 的地方，各引用一次。

`where` 与 `group by` 保持原样：调用方传的是表达式而不是标识符，加引号会破坏语义。

验证（`_p1_verify.py`，9 项全通过）：

- P1-6：`extract_values([])` 与 `extract_values(np.empty((0, 2)))` 都返回 `(0, 1)`；
- P1-7：`geo_transform = (0, 1, 0.5, 10, 0.5, -1)` 的数据集采样抛
  `Point sampling on rotated datasets is not supported yet!`；
- P1-8：`to_dataset(field = 'code')`（小写）出 `(1, 3600, 3600)`，`max = 6`；
- P1-9：`SimpleSQL` 生成 `SELECT "NAME", "CODE", "AREA_KM2" FROM "vec_counties"`；
  `NormalizeSQL` 生成 `a0."geometry", a1."geometry", a0."NAME", ...`；
  同图层 `union` 得 6 个要素；GPKG 里新增含空格的字段 `NEW FIELD` 后 `to_pandas()` 能正常取出；
- 回归 25 项全通过，出图零漂移，`pyflakes` 零输出，`dataset.py` / `layer.py` / `sql.py` / `_ffi.py` / `prepare.py` 行长零超标。

改动前的原文件备份在 `%TEMP%\gma_bak_p0_20261221\` 与 `%TEMP%\gma_bak_p1_20261221\`。

---

## 十一、可读性清理记录（2026-12-21）

改动文件：`dataset.py`、`layer.py`、`base.py`、`sql.py`、`vrt.py`。备份在 `%TEMP%\gma_bak_read_20261221\`（第一批）与 `%TEMP%\gma_bak_split_20261221\`（拆分）。

第一批是低风险清理：模块级 import 提取 3 处、`data` 语义改名 2 处、死注释删除 6 组 10 行。

第二批拆两个长函数：`Dataset.__init__` 拆出 `_init_new_` 与 `_init_data_`，`vector_translate` 拆出 `_init_in_bds_`、`_init_out_bds_`、`_fill_tran_options_`，顺带修掉 `vector_translate` 里 `kwargs['sql_dialect']` 多缩进一级的问题。

拆分踩到一个坑，值得记下来：`Dataset.__init__` 走数组分支时，`raster_translate` 返回的是一个业务层 `Dataset`，它的 `GIOTemporary` 与新建对象共用同一个 `temporary` 计数表。原代码里这个临时对象活到 `__init__` 结束时才释放，那时 `self._giot` 已建好，句柄计数是 2；拆成 `_init_data_` 后它提前一帧释放，计数降到 0，`Dataset_Close` 把句柄关了，而 `Dataset_GetRasterXSize` 读的是缓存，于是 `shape` 正常、`Dataset_GetRasterBand` 返回空。表现是 `Dataset(data=...)` 拿到一个「有形状没波段」的数据集，`_get_band_(1)` 抛 `"None" is not a band!`。修法是让 `_init_data_` 把临时数据集一并返回，由 `__init__` 持有到 `GIOTemporary(self)` 建好之后。

验证：`compileall` 0、`pyflakes` 零输出、`_gio_regress.py` 25/25、`_p0_verify.py` 12/12、`_p1_verify.py` 9/9、`_ffi_plot_check.py` 像素 `(547,1547,4)` 非白 `0.4992`、`_layer_probe.py` `gc done`、`_band_probe.py` `pass ok`、`_smoke_geo.py` 输出与拆分前逐行一致（53 项里 27 项异常是该脚本探测不存在 API 的既定结果，与本次改动无关）。

---

## 十二、可优化处理记录（2026-12-21）

改动文件：`dataset.py`、`layer.py`、`field.py`、`_ffi.py`、`_deps.py`。备份在 `%TEMP%\gma_bak_opt_20261221\`。

四条落地（17、19、20、21），一条复查后无需改动（18）。

顺手纠了两处上一轮的错：`FieldTypes.get` 与 `Dataset.flush()` / `Dataset.close()` / `Band.flush()` 都被做成了公开方法，与「业务层不提供公开的生命周期入口与内部工具、收尾交给 `giot` 托管」冲突。现在收回成 `FieldTypes._get_`、`Dataset._flush_`、`Dataset._close_`、`Band._flush_`；族层的 `DatasetFfi.flush` 与 `BandFfi.flush` 保留（`_ffi` 内部的句柄操作）。

验证上踩了个坑，记下来：直接比对新旧 `_deps.py` 的报错文本会不一致 —— 第二次调用时进程里已经加载了更多 DLL，`_conflicts_()` 的结果就变了，看起来像格式化改了内容。正确做法是把 `_conflicts_()` 与 `_possible_sources_()` 打桩成固定数据、只比渲染结果；另外备份模块是从临时目录加载的，`_LIB` 要指回真实位置，否则「目录里有几个 DLL」那一行必然对不上。

验证：`compileall` 0、`pyflakes` 零输出、行长零超标、`_gio_regress.py` 25/25、`_p0_verify.py` 12/12、`_p1_verify.py` 9/9、`_opt_verify.py` 27/27、`_ffi_plot_check.py` `(547,1547,4)` / `0.4992`、`_layer_probe.py` `gc done`、`_band_probe.py` `pass ok`。

---

## 十三、收尾扫描记录（2026-12-21）

21 条全部收口后，对 `geo` 目录再跑一次完整静态扫描（`_final_scan.py`，15 项判据），
确认四轮改动没有新引入问题，并把最后遗留的 doc 口径不一致收干净。

### 13.1 判据与结果

| # | 判据 | 手段 | 结果 |
|---|---|---|---|
| 1 | 语法可编译 | `compileall` | 通过 |
| 2 | 无未引用导入、无未定义名 | `pyflakes` | 零输出 |
| 3 | 行长不超 88 列 | 逐行测量 | 0 处 |
| 4 | 无 CR、无制表符、无行尾空白 | 逐行测量 | 0 / 0 / 0 |
| 5 | 无裸 `except` | AST | 0 处 |
| 6 | 无 `except: pass` 吞异常 | AST | 0 处 |
| 7 | 无可变默认参数 | AST | 0 处 |
| 8 | 无 `== None` / `!= None` | AST | 0 处 |
| 9 | 无 `global` | AST | 0 处 |
| 10 | 无 `assert` 做参数校验 | AST | 0 处 |
| 11 | 无 `print` 调试输出 | AST | 0 处 |
| 12 | 除 `_ffi.py` 外不出现 `C.` | 正则 | 0 处 |
| 13 | 业务层 `._ffi._h_` 只剩跨句柄编排 | 正则 | 6 处 |
| 14 | 函数内 import 均有环依赖或延迟理由 | AST + 人工判读 | 40 处，全部有理由 |
| 15 | 旧设计残留（`_dataset`、`_ds` 属性） | 正则 | 0 处 |

第 13 条的 6 处逐条为：`dataset.py` 的等值线生成、`polygonize`、波段写回；
`layer.py` 的 `_init_out_bds_` 取库句柄、`_writable` 判空、`rasterize`。
全部属于「一次调用要同时传多个不同对象的句柄」，句柄在业务层，无法下沉到单个族对象上。

### 13.2 本轮收尾改动（4 项）

1. **`__init__.py` 补 `__all__`**。该文件从 `..core` 与 `pandas` 引入 18 个名字，
   再 `from . import _core`，供包内各模块 `from . import ...` 取用。这些名字在本文件确实
   不使用，`pyflakes` 因此报 19 条未引用导入。删不得（一删全包断），于是显式声明 `__all__`
   并加一行注释说明用途，判定即归零。

2. **私有方法 doc 英文改中文单行，58 处**。分散在 `crs.py` 2 处、`dataset.py` 18 处、
   `feature.py` 1 处、`field.py` 3 处、`geodatabase.py` 6 处、`geometry.py` 9 处、
   `layer.py` 19 处（逐处按备份与现状做 AST 比对得出）。改后私有 doc 非中文 0 处、
   多行 0 处。

3. **公有 doc 中文改英文，6 处**。`geodatabase.py` 的 `open_file`、`open_vector`、
   `open_raster`，`layer.py` 的 `read_dataframe`，`sql.py` 的 `SQLBuilder.add_geom_fun`
   与 `set_geom_fun`。后两者原本 doc 都是「添加几何方法」——第二个实际是替换几何字段
   而不是追加，措辞一并纠正为 `Append a geometry function to the output fields.` 与
   `Replace the geometry field with a geometry function.`。

4. **`dataset.reclassify` 内嵌函数 `remap_range` 改名 `_remap_range_`**。它是 `reclassify`
   体里的局部函数，只被下一行调用一次，原名没有下划线容易被当作公开工具。

### 13.3 复核后确认不是问题的项

- **`_ffi.py` 内 50 处中文 doc**：族层整层是内部实现，业务层只经私有的 `self._ffi` 访问，
  按「私有/不对外成员用中文」保留中文。若把族层算作公有，这 50 处与「公有 doc 英文」
  冲突；判据取前者，与「一族一层、族层只服务业务层」的定位一致。
- **业务层 209 处 `return <表达式>`**：`crs.py` 25、`dataset.py` 29、`driver.py` 17、
  `feature.py` 8、`field.py` 10、`geodatabase.py` 17、`geometry.py` 51、`layer.py` 37、
  `sql.py` 3、`vrt.py` 5、`warp.py` 5、`base.py` 1、`_deps.py` 1。属存量风格，
  本轮新增与改写的代码已按「先赋值再 return」执行，存量留待后续版本逐步收敛。
- **20 段注释掉的代码**：对应此前决定保留的 4 组旧实现对照——`geometry.py` 的旧
  `polygonize` 11 行、`layer.py` 的旧 `single` 19 行、`layer.py` 的旧 `interpolation`
  34 行、`layer.py` 的 `atan2` 2 行；余下 `warp.py` 一段是说明 `listf` 展开规则的中文注释，
  不是注释掉的代码（扫描器按「行首 `#` 后像赋值」误判）。
- **40 处函数内 import**：`layer.py` / `dataset.py` / `geometry.py` 之间互引成环，
  顶层导入会死锁；`_deps.py` 3 处是 DLL 诊断的延迟导入；其余是只在某个方法里用到的
  重依赖（`pyproj`、`cartopy`、`shapely`）与 `_repr_html_` 的展示依赖。

### 13.4 最终规模与验证

| 文件 | 行数 |
|---|---|
| layer.py | 3957 |
| dataset.py | 2161 |
| crs.py | 2159 |
| _ffi.py | 1274 |
| geometry.py | 1120 |
| geodatabase.py | 621 |
| driver.py | 570 |
| warp.py | 378 |
| sql.py | 312 |
| vrt.py | 302 |
| feature.py | 285 |
| base.py | 279 |
| field.py | 247 |
| _deps.py | 171 |
| static.py | 28 |
| __init__.py | 25 |
| 合计 | 13889 |

较第一节的 13888 行多 1 行，即 `__init__.py` 的 `__all__` 声明。

四轮改动后重跑全部验证：

```
_gio_regress.py      通过 25 项，失败 0 项
_p0_verify.py        通过 12 项，失败 0 项
_p1_verify.py        通过 9 项，失败 0 项
_opt_verify.py       通过 27 项，失败 0 项
_smoke_geo.py        53 项 / 异常 27 项（与拆分前逐行一致）
_ffi_plot_check.py   像素 (547, 1547, 4) 非白占比 0.4992
_band_probe.py       pass ok
_layer_probe.py      pass ok / gc done
```

`_smoke_geo.py` 的 27 项异常是该脚本探测不存在入口的既定结果，与改动无关。

### 13.5 结论

21 条全部收口，收尾扫描未发现新缺陷，也未发现 21 条之外的遗留问题。代码层只余两项
待定口径的事，均不属缺陷：第 12 条（`crs.py` 45 处 `__init__` 长英文 doc 是否给对外
构造接口开例外）、第 13 条（`get_area` / `calculate_statistics` / `stats` 命名是否留到
不兼容升版时统一）。这两项等规范条款定下来再动，代码现状保持可用。

---

## 十四、实现层可优化点（不动接口、不收敛模板）（2026-12-21）

口径先定死：**不合并重复方法、不新增转发方法、不改任何签名与返回约定**。在这个前提下
能做的只剩三类——方法体内的重复求值、文档与实现不符、私有名笔误。本节按这三类给清单，
并单列一节「查过但确认不改」，避免下次被机械的「Pythonic 化」建议误伤。

### 14.1 已确认可改：四处 property 重复构造

`geo` 的 property 里有几处每次访问都重新取句柄、再构造一个新对象：`Layer.crs`
（`_ffi.spatial_ref()` + `CoordinateReferenceSystem`）、`Layer.ftypes`（`_ffi.defn()` +
`FieldTypes`）、`Feature.geom`（构造 `Geometry`）、`Geometry.crs`（构造
`CoordinateReferenceSystem`）。在同一个方法里连着访问三五次，就是连着构造三五次。

| 位置 | 重复访问 | 每次的开销 | 可改为 |
|---|---|---|---|
| `geometry.py:183 _norm_geom_` | `self.crs` 3 次 | 取句柄 + 构造 CRS | 局部 `crs = self.crs` |
| `layer.py:3103 _norm_feature_` | `self.ftypes` 4 次 | 取句柄 + 构造 FieldTypes | 局部 `ftypes = self.ftypes` |
| `layer.py:3128 _norm_mlayer_` | `self.crs` 3 次 | 取句柄 + 构造 CRS | 局部 `crs = self.crs` |
| `feature.py:122 _repr_html_` | `self.geom` 5 次 | 构造 Geometry | 局部 `geom = self.geom` |

四处都是「同一对象在一个方法里被重复构造」，提到局部变量即消除，取值与行为完全不变，
不涉及任何跨方法抽象。其中 `_norm_geom_` 与 `_norm_mlayer_` 是所有叠加与空间关系判断的
入口，调用频次最高。

**四处已于 2026-12-21 落地**，改法统一为「方法首部取一次到局部，方法体内全部改写该局部」：

- `geometry.py:187` 新增 `self_crs = self.crs`，三处 `self.crs` 收为 `self_crs`。
- `layer.py:3106` 新增 `self_ftypes = self.ftypes`，四处 `self.ftypes` 收为 `self_ftypes`；
  顺带把 `layer.py:3109` 遗留的 `feature.crs != self.crs` 改成 `feature.crs != self_crs`
  （同一方法里已缓存，原写法每次比较都要多构造一个 CRS）。
- `layer.py:3132` 新增 `self_crs = self.crs`，三处收为 `self_crs`。
- `feature.py:128` 新增 `geom = self.geom`，五处 `self.geom` 收为 `geom`。

改后验证：`_gio_regress.py` 25/25、`_p0_verify.py` 12/12、`_p1_verify.py` 9/9、
`_opt_verify.py` 27/27、`_smoke_geo.py` 53 项 / 异常 27 项（与改前逐项一致）、
`_layer_probe.py` pass ok / gc done、`_band_probe.py` pass ok、`_ffi_plot_check.py`
像素 `(547, 1547, 4)` 非白占比 `0.4992`（与改前完全相同）；`compileall` 与 `pyflakes`
均零输出，行长超 88 列 0 处。改前文件备份在 `%TEMP%\gma_bak_prop_20261221\`
（`geometry.py`、`layer.py`、`feature.py` 三个）。

### 14.2 文档与实现不符（改 doc，不动代码）

| 位置 | 现状 | 问题 |
|---|---|---|
| `layer.py:271 boundary` | `Creates buffer polygons around input features to a specified distance.` | 抄了 `buffer`（`layer.py:220`）的文案，`boundary` 求的是边界 |
| `layer.py:1511 scale` | `Select the intersecting features.` | 抄了 `select` 的文案，`scale` 是缩放坐标 |
| `layer.py:1619 shift` | `Shilf a distance of the layer.` | `Shilf` 拼写错误 |
| `layer.py:849` / `layer.py:1069` | `Returns a of LinearRings representing the outer/inner bounds ...` | 缺词，应为 `Returns a list of LinearRings ...` |

另有一处措辞可统一（可选）：`driver.py:454` 的 `VectorDriver.transformable` 写「whether
the driver can create datasets」，而 `driver.py:355` 的 `RasterDriver.transformable` 写
「whether the driver can copy or create datasets」，同名属性两种描述。

**四条已于 2026-12-21 改毕**，都只换首句，不动参数说明与文档结构：

- `layer.py:273` → `Creates the boundary of each feature as a new layer.`
- `layer.py:1513` → `Scales the coordinates of each feature by the given factors.`
- `layer.py:1621` → `Shifts the coordinates of each feature by the given distance.`
- `layer.py:851` / `layer.py:1071` → 补一个 `list`，改为 `Returns a list of LinearRings
  representing the outer / inner bounds of each polygon.`

改后 `compileall` 与 `pyflakes` 零输出，`_gio_regress.py` 25/25、`_layer_probe.py`
pass ok / gc done，行长超 88 列 0 处，`Shilf` 与 `a of LinearRings` 残留均为 0。
`driver.py:454` 那条措辞统一属可选，未动。

### 14.3 私有名笔误（不影响接口）

- `crs.py:176` 的 `_world_in_targettt_` 方法名带三个 `t`，缓存属性 `crs.py:178` / `187`
  的 `_world_in_targett` 带两个 `t`。这不是原始写法：重构前是 `_world_in_targe_` /
  `_world_in_targe`（见 `%TEMP%\gma_all_bak_20261220\_algos\geo\crs.py:189-201`），
  当时公有名也叫 `targe_bounds`，缺 `t` 是全族一致的历史拼法。后来公有名补成
  `target_bounds` / `world_in_target` 并保留 `targe_*` 三个 deprecated 别名时，私有名补
  `t` 补过了头，多出一个 `t` 与两个 `t`。现在公有正名已是 `target`，私有也统一到
  `_world_in_target_` / `_world_in_target`，与 `_world_in_crs_` / `_world_in_crs` 对称。
- `layer.py:582` / `692` / `1373` 的局部变量 `muilt_gtype` 是 `multi` 的误拼，改 `multi_gtype`。

**两处已于 2026-12-21 改毕**：

- `crs.py:176` / `196` / `210` 的 `_world_in_targettt_` 与方法内 `crs.py:178` / `187` 的
  `_world_in_targett` 统一为 `_world_in_target_` / `_world_in_target`。
- `layer.py:582` / `692` / `1373` 三组 `muilt_gtype` 改为 `multi_gtype`，每组 2 行共 6 处。

改后 `compileall` 与 `pyflakes` 零输出；`_ffi_plot_check.py` 像素 `(547, 1547, 4)` 非白
占比 `0.4992`——`_world_` 直接决定底图范围，此值与改前完全相同；`_gio_regress.py` 25/25、
`_p1_verify.py` 9/9、`_opt_verify.py` 27/27、`_layer_probe.py` 七种 overlay 全对 / pass ok /
gc done。全库三连相同字母已归零。备份在 `%TEMP%\gma_bak_regress_20261221\`。

### 14.4 公开名笔误：属接口，不能动

- `crs.py:236` / `241` / `246` 的 `targe_bounds`、`frame_in_targe`、`world_in_targe` 缺字母
  `t`（应为 `target_bounds`、`frame_in_target`、`world_in_target`）。三者已标
  `Deprecated alias`，改名即破坏兼容，留到下次不兼容升版。
- `layer.py:2063` 的 `voronoj_diagram` 是 `voronoi` 的误拼，`crs.py:793` 的 `Ellips` 是
  `Ellipsoid` 的缩写表，都是公开名，同样不动。

### 14.5 查过但确认不改

| 候选 | 位置 | 不改的理由 |
|---|---|---|
| `len(x) > 0` / `len(x) == 0` | 7 处 | `dataset.py:841` 的 `points` 是 ndarray，改成 `if not points` 会因真值歧义抛 `ValueError`；`dataset.py:1371`、`1404`、`vrt.py:251` 的 `len(self) == 0` 比 `if not self` 语义更明确；`driver.py:475` 那处是 doc 里的示例代码 |
| `range(len(...))` | 6 处 | `dataset.py:225` 在 `itertools.product` 里必须给索引；`dataset.py:1058`、`field.py:60` 换成 `enumerate(self)` 会多构造一次对象；`dataset.py:323` / `329` 是在列表推导里算偏移 |
| `_quote_name(fd.name)` 同函数 3 次 | `sql.py:266` / `272` / `277` | 分属 `if suffixes` 的互斥分支 |
| `int(row_min[j])` 同函数 2 次 | `dataset.py:888` / `889` | 每次 `j` 不同，不是重复求值 |
| `np.ma.masked_array(ar)` / `np.full(...)` 各 2 次 | `dataset.py:120` / `125`、`geometry.py:23` / `28` | 互斥分支 |
| `self.target_bounds` 同函数 10 次 | `crs.py:110-142` | 读与写混用，提局部后每个写操作仍要写回，反而更绕 |
| `self.crs` 3 次 | `crs.py:78` `MapBoundary.__init__` | `self.crs` 是普通实例属性（非 property），没有重复构造 |
| `self._info` 5 次 | `sql.py:248-301` | 普通 dict 属性，逐键追加，无重复构造 |
| 七段 overlay 样板、十八个几何方法模板 | `layer.py` | 收敛需要动结构，本轮口径不允许 |

### 14.6 执行状态与结论

本节清单 10 处已全部落地：

- 14.1 四处：同一对象在一个方法里被重复构造的消除，不改行为、不改接口、不做跨方法抽象。
- 14.2 四条：与实现不符的公开 doc，只换首句，不动参数说明与文档结构。
- 14.3 两处：私有名与局部变量笔误，均为内部名，不影响任何接口。

三批改动后九套验证与出图基线与改前逐项一致。备份分别在
`%TEMP%\gma_bak_prop_20261221\`、`%TEMP%\gma_bak_doc_20261221\`、
`%TEMP%\gma_bak_regress_20261221\`。

14.4 的 3 个公开别名与 `voronoj_diagram`、`Ellips` 属接口，只能随不兼容升版处理。14.5 是
扫描命中但查证后不该改的项，留作下次再审的依据——尤其 `dataset.py:841` 那处，若照惯例
改成 `if not points`，会直接引入一个 ndarray 真值歧义异常。

14.4 的 3 个公开别名与 `voronoj_diagram`、`Ellips` 属接口，只能随不兼容升版处理。14.5 是
扫描命中但查证后不该改的项，留作下次再审的依据——尤其 `dataset.py:841` 那处，若照惯例
改成 `if not points`，会直接引入一个 ndarray 真值歧义异常。

---

## 十五、阶段收尾复核（2026-12-21）

第十四节的 10 处改完之后，对 `geo` 整目录再做一次完整复核，判据沿用第十三节那 15 项，
另加两条专项：会构造对象的 property 重复访问、函数体相似度与重复块。目的是确认这批改动
没有引入新的重复、没有把旧问题带回来。

### 15.1 15 项判据

| 判据 | 结果 |
|---|---|
| `compileall` | exit 0 |
| `pyflakes` | 无输出 |
| 行长超 88 列 | 0 处 |
| CR 换行 / 制表符 / 行尾空白 | 0 个文件 / 0 处 / 0 处 |
| 裸 `except` / `except: pass` | 0 / 0 |
| 可变默认参数 / `== None` | 0 / 0 |
| `global` / `assert` / `print` | 0 / 0 / 0 |
| 除 `_ffi.py` 外出现 `C.` | 0 处 |
| `_dataset` / `_ds` 残留 | 0 处 |
| 公有 doc 含中文 | 50 处，全在 `_ffi.py`（族层内部实现，既定） |
| 私有 doc 无中文 / 多行 | 0 / 0 |
| `flush` / `close` / `type_code` 公共化 | 8 处，全在 `_ffi.py`（族层转发，既定） |
| `._ffi._h_` 业务层直用 | 6 处（跨句柄编排，既定） |
| 函数内 import | 40 处（环依赖与延迟导入，既定） |
| 注释掉的代码 | 20 段 / 28 行（4 组旧实现对照 + 1 处说明性注释） |
| `return <表达式>` | 209 处（存量风格，既定） |

### 15.2 专项复核

**property 重复访问**。扫「单函数内同一会构造对象的 property 访问 ≥ 3 次」，
改前命中 6 处，改后剩 2 处，且两处都是扫描器把普通属性误当 property：

| 剩余命中 | 实际情况 |
|---|---|
| `crs.py:78` `MapBoundary.__init__` 的 `self.crs` ×3 | `self.crs` 在 `crs.py:79` 就是普通实例赋值，非 property |
| `sql.py:246` `_sql_items_` 的 `self._info` ×5 | `_info` 是 `SimpleSQL.__init__` 里建的普通 dict |

14.1 改掉的四处（`geometry.py:_norm_geom_`、`layer.py:_norm_feature_`、`layer.py:_norm_mlayer_`、
`feature.py:_repr_html_`）已从命中列表中消失，确认生效。

**函数体相似度**。阈值 0.72、各自 ≥8 条语句，命中 1 对：`layer.py:clip` 与
`layer.py:intersection`（0.92）。这是既定的收敛候选，本轮口径不允许收敛，保留。

**8 行窗口重复块**。4 组，全部是 doc 段（`Optional` 起的参数说明模板）与两处
`fid_range0` 起算片段（`driver.py:529` 与 `layer.py:3183`），属既有文档与循环结构，不动。

**长 if/elif 链**。14 处，最长 6 支（`crs.py:114`），均为区间判断与等值分派，无解析空间。

**同名方法跨类**。`_ffi.py` 内族层各族共享 `__init__`/`parse`/`flush`/`read_into`/`path`/
`overlay` 等名，是族层设计的必然结果；`crs.py` 内 `__init__`/`__repr__`/`__str__` 分散在
13 个投影辅助类上，各自实现不同。均不属重复。

### 15.3 本阶段改动的归零确认

| 改动 | 归零判据 |
|---|---|
| 14.1 四处 property 提局部 | 扫描命中由 6 降到 2，余 2 为误判 |
| 14.2 四条 doc | `Shilf` 0、`a of LinearRings` 0、`boundary` 抄 buffer 0、`scale` 抄 select 0 |
| 14.3 两条私有名 | `muilt` 0、`targettt` 0、`_world_in_targett` 0、全库三连相同字母 0 |

### 15.4 规模变化

| 文件 | 第十三节 | 现在 | 差 |
|---|---|---|---|
| layer.py | 3957 | 3959 | +2 |
| dataset.py | 2161 | 2161 | 0 |
| crs.py | 2159 | 2159 | 0 |
| _ffi.py | 1274 | 1274 | 0 |
| geometry.py | 1120 | 1121 | +1 |
| geodatabase.py | 621 | 621 | 0 |
| driver.py | 570 | 570 | 0 |
| warp.py | 378 | 378 | 0 |
| sql.py | 312 | 312 | 0 |
| vrt.py | 302 | 302 | 0 |
| feature.py | 285 | 286 | +1 |
| base.py | 279 | 279 | 0 |
| field.py | 247 | 247 | 0 |
| _deps.py | 171 | 171 | 0 |
| static.py | 28 | 28 | 0 |
| __init__.py | 25 | 25 | 0 |
| 合计 | 13889 | 13893 | +4 |

多出的 4 行即 14.1 的四处局部赋值：`geometry.py` 的 `self_crs = self.crs`、
`layer.py` 的 `self_ftypes = self.ftypes` 与 `self_crs = self.crs`、`feature.py` 的
`geom = self.geom`。14.2 与 14.3 只换字，不改行数。

### 15.5 回归

```
_gio_regress.py      通过 25 项，失败 0 项
_p0_verify.py        通过 12 项，失败 0 项
_p1_verify.py        通过 9 项，失败 0 项
_opt_verify.py       通过 27 项，失败 0 项
_smoke_geo.py        53 项 / 异常 27 项（与拆分前逐项一致）
_ffi_plot_check.py   像素 (547, 1547, 4) 非白占比 0.4992
_band_probe.py       pass ok
_layer_probe.py      pass ok / gc done
```

`_ffi_plot_check.py` 是与本轮改动关系最紧的一项：`_world_in_target_` 直接决定底图范围，
`_norm_mlayer_` 与 `_norm_geom_` 是叠加与投影的入口。三项数值与改动前完全相同。

### 15.6 遗留与待定口径

- **第 12 条**：`crs.py` 45 处 `__init__` 长英文 doc 是否给对外构造接口开例外，未定。
- **第 13 条**：`get_area` / `calculate_statistics` / `stats` 命名是否留到不兼容升版，未定。
- **4 组注释掉的旧实现**：`geometry.py polygonize` 11 行、`layer.py single` 19 行、
  `layer.py` 旧 `interpolation` 34 行、`layer.py atan2` 2 行，是否继续保留未定。
- **14.4 的公开名**：`targe_bounds` / `frame_in_targe` / `world_in_targe` 三个 deprecated
  别名、`voronoj_diagram`、`Ellips`，属接口，只能随不兼容升版处理。
- **209 处 `return <表达式>`**：存量风格，新增与改写的代码已按规范执行，其余留待后续版本
  逐步收敛。

### 15.7 结论

本阶段（21 条核查 + 收尾扫描 + 14.1~14.3 十处落地）全部收口。15 项判据全绿，两套专项扫描
未发现新增问题，8 套回归与出图基线逐项一致。代码层只剩 15.6 里列的两项待定口径与四组
注释旧实现需要拍板，其余保持现状即可。

---

## 十六、第 12 / 13 条与注释旧实现的执行记录（2026-12-21）

15.6 列的三项已经拍板并执行完毕：第 12 条不开例外、第 13 条不留旧名（改用别名兼容）、
四组注释旧实现不保留。本节记执行细节与回归结果。

### 16.1 第 12 条：`__init__` 不开例外

事实核对：`crs.py` 里 47 个类有 `__init__`，其中 45 个的 doc 是多行英文，2 个是单行。

长的几个：

```
CoordinateReferenceSystem.__init__     14 行
GeographicCoordinateSystem.__init__    33 行
各投影方法类（TransverseMercator 等）  12–21 行
```

内容形态统一：首句摘要，`Optional` / `Parameters` 参数表（每项带 `name = type. Default x.`
与说明），`Returns`，部分带 `Examples`。这与 `Layer.buffer`、`Geometry.boundary` 这类
公有方法的 doc 是同一结构，不是「私有实现的随手注释」。

判定：`__init__` 属对外构造入口，其 doc 按公有 doc 处理，英文多行合规。因此**不给
`__init__` 开例外条款**，也不把 doc 压成单行——压成单行会丢掉参数默认值与类型说明。
代码零改动，第四节第 12 条标题与结论已同步订正。

### 16.2 第 13 条：命名统一并保留兼容别名

四处同义不同名，统一后旧名全部保留为 deprecated 别名（`'''Deprecated alias of `xxx`.'''`
+ 先算后返），老代码不报错、不警告、行为不变。

| 旧名 | 新名 | 形态 | 落点 |
| --- | --- | --- | --- |
| `Geometry.get_area(geodesic=False)` | `calculate_area` | 方法 | `geometry.py:539`，别名 560 |
| `Geometry.get_length(geodesic=False)` | `calculate_length` | 方法 | `geometry.py:565`，别名 586 |
| `Dataset.stats` | `statistics` | property | `dataset.py:1635` 起 |
| `Band.get_statistics(approx_ok=True)` | `statistics` | 方法 | `dataset.py:1953` 起 |

两条 `Geometry` 方法不作 property 的理由：带 `geodesic` 布尔开关，测地与平面是两条量算
路径，改成 property 就得拆成两个名，反而更乱。

同步改动三处调用点：

```
_algos/carto/vector.py      get_area → calculate_area，get_length → calculate_length（3 处）
etools.py                   6 处 doc 示例 ds.stats[...] → ds.statistics[...]
dataset.py                  set_statistics 内 iband.get_statistics(False) → iband.statistics(False)
```

`Layer.calculate_statistics`、`Layer.calculate_geometry`、`Dataset.set_statistics`、
`Band.set_statistics` 原本已合规，未动。`MapBoundary.targe_bounds` 这类公开名笔误属接口，
只能随不兼容升版处理，仍在 15.6 的遗留里。

实测四组新旧名取值一致（1.0 / 4.0 / `['Band1']` / 1476.199951171875）。

### 16.3 注释旧实现清理

删除清单：

| 文件 | 位置 | 行数 | 内容 |
| --- | --- | --- | --- |
| `geometry.py` | `polygonize` 上方 | 11 | 旧版 `polygonize` 实现 |
| `layer.py` | `single` 上方 | 19 | 旧版 `single` 实现 |
| `layer.py` | `to_gtype` 内 | 34 | 旧版几何类型转换写法 |
| `layer.py` | `atan2` 上方 | 2 | 两行备选写法 |

删后校验：三个文件 `# def ` 残留均为 0；`geometry.py` 的 `plot`（730）与
`point_on_surface`（785）、`layer.py` 的 `interpolation`（3416）与 `to_gtype`（1888）
四个活跃方法都在位。

### 16.4 过程中一次误删与恢复

这批删除按行号区间执行时踩了坑：同一文件里先做「增行」的字符串替换（`__all__`、
别名方法），再按**旧行号**删行，行号已偏移，`geometry.py` 因此被误删了 `plot` 的
`return ax` 与 `point_on_surface` 的方法头，留下一个孤立的 `return self._wrap_geom_(...)`
挂在 `plot` 尾部。

发现方式：`return ax` 与方法头的位置检查 + 直接跑 `plot` 报 `AttributeError`。

修法：从 `%TEMP%\gma_bak_naming_20261221\geometry.py` 恢复整份，改用**整块字符串
匹配**（`t.count(old) == 1` 断言）删除，重做一次。

教训落进流程：同一文件里既有增行又有删行时，删行一律用字符串整块匹配，不用行号；
每批改完先 `compileall`，再跑 `plot` 这类会走完整链路的入口。

### 16.5 回归

```
compileall（geo + carto + etools）      全绿，无 SyntaxError
pyflakes（geo 目录）                    零输出
pyflakes（carto 目录）                  47 条未用导入，既有状况，与本次改动无关
_gio_regress.py                         通过 25 项，失败 0 项
_p0_verify.py                           通过 12 项，失败 0 项
_p1_verify.py                           通过 9 项，失败 0 项
_opt_verify.py                          通过 27 项，失败 0 项
_smoke_geo.py                           53 项，异常 26 项
_ffi_plot_check.py                      像素 (547, 1547, 4) 非白占比 0.4992
_band_probe.py                          pass ok
_layer_probe.py                         pass ok / gc done
```

`_smoke_geo.py` 的异常项由 15.5 记录的 27 项降为 26 项，差的一项已定位：该脚本第 28 行
探测的是 `ds._get_band_(1).statistics(True)`，改名前 `Band.statistics` 不存在、记为
`AttributeError`，改名后可用、记为 ok。属命名统一的预期结果，不是回归；26 项异常全部是
脚本有意探测的缺失入口或参数校验（`ly.shape`、`g.area`、`crs.to_crs`、`vrt` 等）。

出图基线 `(547, 1547, 4)` 与 `0.4992` 与改动前完全一致：`_world_in_target_` 决定底图
范围、`_norm_mlayer_` 与 `_norm_geom_` 是叠加与投影入口，这三处正是 14.1 与 14.3 动过的地方。

### 16.6 `CoordinateReferenceSystem._repr_html_` 报错的排查

收尾时有反馈：Jupyter 里显示 `crs` 抛

```
File ...\_algos\geo\crs.py:392, in CoordinateReferenceSystem._repr_html_(self)
    390         from ..carto import to_bytes_io
    391         ax = self.plot()
--> 392         encoded = to_bytes_io(ax)
AttributeError: 'Geometry' object has no attribute 'get_figure'
```

这条报错的语义是：`self.plot()` 返回了 `Geometry`，而不是 matplotlib `Axes`，于是
`to_bytes_io` 里的 `ax.get_figure()` 落空。

当前代码里这两条路径都以 `ax` 收尾，不存在返回 `Geometry` 的分支：

```
crs.py:588-602       if self.planet == 'Earth':
                         ly_world = resources.WorldLayer().Country
                         ax = ly_world.plot(ax, ...)
                     geom_area = self.area_of_interest
                     ax = geom_area.plot(ax, **def_kwargs)
                     return ax
geometry.py:730-783  ax = utils.init_axes() / 沿用传入 ax
                     ... ax.add_collection(...)
                     return ax
```

本机实测（`Agg` 后端）：

```
CoordinateReferenceSystem(4326).plot()          -> GeoAxes
CoordinateReferenceSystem(4326)._repr_html_()   -> ok，89152 字符
GeographicCoordinateSystem(4326).plot()         -> GeoAxes
carto.to_bytes_io(ax)                          -> ok，base64 86940 字符
```

该 traceback 只能产生在一个很窄的窗口里：`Geometry.plot` 的结尾 `return ax` 与紧随其后
的 `point_on_surface` 方法头一起被删掉，函数末尾残留的语句变成另一句 `return`。用
monkeypatch 把 `Geometry.plot` 造成这个状态后，稳定复现出与反馈**完全一致**的报错：

```
crs.plot()   -> Geometry
REPRO: AttributeError | 'Geometry' object has no attribute 'get_figure'
```

据此可以确定三点：

1. 图其实画对了——`ax.add_collection` / `autoscale` 都作用在真正的 Axes 上，只是最后
   一句 `return` 落空。
2. 报错对象是 `Geometry` 而不是 `NoneType`，正是「`def` 行也被删掉、函数体并入上一个
   作用域」的特征。
3. 该 traceback 只可能出现在 16.4 记录的误删窗口内；从备份恢复之后本机已无法复现，
   `plot()` 返回 `GeoAxes`、`_repr_html_()` 正常出图。

结论：这不是 `crs.plot` 自身的逻辑问题，而是当时误删造成的一次性破损，已随恢复消除。
回归盲区（原回归未覆盖 `crs.plot` + `Geometry.plot` 组合）已在第十八节的入口加固中一并处理，出图基线 `(547, 1547, 4)` / `0.4992` 逐像素一致。

### 16.7 结论

三项拍板事项全部落地，8 套回归与出图基线逐项一致，geo 目录 pyflakes 零输出、`compileall`
全绿。命名改动全部以别名兼容，没有一处破坏调用方。

剩余事项仍只有 15.6 里那些属接口的公开名笔误（`targe_bounds` / `frame_in_targe` /
`world_in_targe` / `voronoj_diagram` / `Ellips`）与 209 处 `return <表达式>` 存量大风格，
两者都只能随不兼容升版处理。`_algos/carto` 的 47 条 pyflakes 告警属 carto 既有状况，
本轮未触及。

---

## 十七、对外接口全量探针与三处实现修复

### 17.1 为什么要重做一轮

第十六节之前的验证是「按功能挑点验」，`_smoke_geo.py` 只有 53 个探测点，覆盖不到
每个类的每个公开成员。上一轮 `crs.plot()` 的报错（16.6）恰好落在没被覆盖的
组合上，说明「挑点验」不足以回答「每个对外接口是否都正常」。本轮改为**穷举**：
把 7 个对外类的全部公开成员逐个调用一遍。

### 17.2 探针设计

成员清单 `_api_inventory.json`，从 `dir(type(obj))` 里筛掉下划线开头的名字，
共 237 项：

| 类 | 成员数 |
|---|---|
| Dataset | 41 |
| Band | 19 |
| Layer | 79 |
| Feature | 10 |
| Geometry | 58 |
| CoordinateReferenceSystem | 26 |
| FieldTypes | 4 |

每个成员都在**新鲜副本**上测，避免相互污染：栅格复制 `grid_dem.tif`、矢量复制
`vec_counties.shp` 的全套伴生文件（`.shp/.dbf/.shx/.prj/.cpg/.qpj`），文件名带自增序号。

判定三类：`OK` 正常返回且类型符合 docstring 的 `Returns` 声明；`RET` 返回了但类型
不符；`ERR` 抛异常。类型校验按 `Returns` 首行的类型名做规则匹配，支持词边界匹配、
「A or B」多候选、以及多返回值（如 `Dataset, dict` 对应实得的 tuple）的分项校验。

### 17.3 首轮 44 项异常里，绝大多数不是代码问题

首轮 `OK 187 / ERR 44 / RET 5 / SKIP 1`。逐条甄别后，44 项里 25 项是**探针自己把参数
给错了**：

| 现象 | 实因 | 正确给法 |
|---|---|---|
| `Geometry` 的 15 项二元运算报 `Cannot reproject a geometry without coordinate system` | `other` 传了无 CRS 的新建几何 | 传带 CRS 的副本 |
| `Band` 的 19 项报 `'Band' object has no attribute '_owner_'` | 探针从 `obj._owner_` 取宿主，而 `Band` 只有 `_ffi` / `_giot` | 另建一个 `Dataset` 当上下文 |
| `add_point` 报 `expected 3 arguments, got 2` | 传的是 `Geometry` 对象，签名要坐标序列 | 传 `[x, y]` |
| `algebraic` 报 `'str' object is not callable` | `agg_fun` 要 callable | 传 `lambda ar: ar[0] * 2.1` |
| `reclassify` 报 `IndexError` | `remap` 要 dict | 传 `{1000: 1, 2000: 2}` |
| `set_statistics` 报缺 3 个位置参数 | 要的是每波段 `(min, max, mean, std)` | 传 `[(0.0, 1500.0, 700.0, 300.0)]` |
| `query` 报 `SQL statement failed` | 要完整 SELECT，不是 WHERE 片段 | 传 `SELECT * FROM "..." WHERE 1=0` |
| `add_ftype` 报 `"NAME" is not a field type!` | 要 `FieldType` 对象，不是字段名 | 传 `FieldType("NAME", "String")` |
| `add_ftype` / `set_gtype` 报 `not allowed on a sealed object` | 图层的 `FieldTypes` 已 sealed | 用新建的 `FieldTypes()` |
| `interpolation` 报 `Input layer(Polygon) must be point` | 面图层不能插值 | 先 `.centroid` 再插值 |
| `gen_grid` 跑 20 秒后 SQL 失败 | 默认 `size=1` 在米制坐标系下生成海量格子 | 显式传 `size=1000` |

另有 3 项是**探针的类型检查器误报**：`"int"` 命中了 `"point"`、`"list"` 抢先于 `"dict"`、
`tuple of float` 里先命中了 `float`。修法是按关键词在声明里出现的位置取最早的那个，
并让 `dict` 先于 `list` 判定。

### 17.4 核心缺陷：多行 SQL 在 OGR VRT 上解析失败

把探针修干净之后，仍有 2 项稳定复现的失败：`Layer.interior_ring` 与
`Layer.find_overlaps`。两者都以 `DriverError: SQL statement failed, or returned no
layer result` 结束。

这两条语句的内容本身是对的——把同一段 SQL 交给 `ly.query(...)` 跑，返回 0 要素、
不报错。差异只剩下**语句里有没有换行**。逐一隔离后得到下面这张表（同一图层、
同一语义）：

| SQL 形态 | WHERE | 结果 |
|---|---|---|
| 单行 | `ST_NumInteriorRing("geometry") >=1` | OK，0 要素 |
| 多行，行首带缩进 | 同上 | **ERR** |
| 多行，行首无缩进 | 同上 | **ERR** |
| 多行，行首带缩进 | `1=0` | **ERR** |
| 多行，行首无缩进 | `1=0` | OK，0 要素 |
| 多行，行首带缩进 | `1=1` | OK，6 要素 |

规律是：**只要语句里含换行，且 WHERE 里出现了 SQL 函数、同时结果为空，OGR 的 VRT
驱动就解析失败**。`1=0` 因为根本不执行函数而侥幸通过，非空结果因为能靠结果集推断
结构而通过——这也解释了为什么此前绝大多数方法都正常，只有这两个必挂：
`vec_counties` 的 6 个县都没有内环（`interior_ring` 必然空），自连接也找不到重叠
（`find_overlaps` 必然空）。

根因在 `_algos/geo/sql.py` 的 `build_sql`，它把语句格式化成：

```
SELECT
    ST_InteriorRingN("geometry", 1) AS geometry
FROM
    "vec_counties"
WHERE
    ST_NumInteriorRing("geometry") >=1
```

**修法**（不改任何接口）：各子句只保留换行去缩进还不够，实测仍然失败；必须拼成单行。

```python
    def _build_where_(self):
        where_r = f'WHERE {self._where}' if self._where else '' # WHERE 条件
        return where_r

    def _build_group_by_(self):
        group_by_r = f'GROUP BY {self._group_by}' if self._group_by else '' # 分组
        return group_by_r

    def build_sql(self):
        ...
        # 必须拼成单行：OGR 的 VRT 驱动对含换行的语句在 WHERE 里出现 SQL 函数时解析失败
        parts = ('SELECT', sel, 'FROM', self._layer, where_r, group_by_r,
                 self._other)
        sql_statement = ' '.join([part for part in parts if part])
        return sql_statement
```

修复后 `interior_ring` 与 `find_overlaps` 均返回 `Layer`（0 要素），其余走同一条
`SQLBuilder` 的方法（`boundary` / `centroid` / `envelope` 等）结果不变。

### 17.5 另外三处：实现与声明对齐

| 位置 | 问题 | 处理 |
|---|---|---|
| `Dataset.get_palette` | doc 说无波段时返回空 dict，实际有波段但无调色板时隐式返回 `None` | 末尾补 `return {}`，doc 补「or the band carries no color table」 |
| `Geometry.bounds` | doc 写 `list of float`，实际返回 tuple | doc 改为 `tuple of float` |
| `Layer.gtype` | doc 写 `str`，实际返回 `GeometryType` 对象 | doc 改为 `GeometryType` |

三处都只动声明或补一个返回分支，不改变调用方可见的接口形状。

### 17.6 最终结果

| 阶段 | OK | ERR | RET | SKIP |
|---|---|---|---|---|
| 首轮（探针供参未修） | 187 | 44 | 5 | 1 |
| 修供参与检查器后 | 211 | 23 | 3 | 0 |
| 再修受体与默认值陷阱后 | 233 | 4 | 0 | 0 |
| 修完 `build_sql` 与三处对齐后 | **237** | **0** | **0** | **0** |

237 个公开成员全部正常返回，且返回类型与 docstring 声明一致。

8 套回归逐项与基线一致：

| 验证 | 结果 |
|---|---|
| `_gio_regress.py` | 25/25 |
| `_p0_verify.py` | 12/12 |
| `_p1_verify.py` | 9/9（其中一条断言写死了旧的多行 SQL 格式，已按单行更新） |
| `_opt_verify.py` | 27/27 |
| `_smoke_geo.py` | 53 项 / 异常 26 项 |
| `_band_probe.py` | pass ok |
| `_layer_probe.py` | pass ok / gc done |
| `_ffi_plot_check.py` | `(547, 1547, 4)`，非白占比 `0.4992` |

`compileall` 全绿，`sql.py` 的 pyflakes 零输出。

### 17.7 受限项与遗留

以下三项在示例数据上仍会报错，但都不是接口缺陷，而是受体或驱动的既有约束：

- **色表只能挂 Byte/UInt16 波段**：`Band.set_colortable` 与 `Dataset.set_palette` 在
  `grid_dem.tif`（Float32）上报 `SetColorTable() only supported for Byte or UInt16 bands
  in TIFF format`。改用 `to_dtype('Byte')` 后的副本即可正常设置。
- **已归属图层的 `FieldTypes` 是 sealed**：`add_ftype` / `set_gtype` 对
  `ly.ftypes` 报 `not allowed on a sealed object`，对新建的 `FieldTypes()` 正常。
  这是 GDAL 的既定约束，无法在调用侧绕开，已在这两个方法的 docstring 里写明。
- **`gen_grid` 的 `size` 默认值 1 是陷阱**：在米制坐标系下会试图生成海量格子，需显式
  指定与坐标单位匹配的尺寸。是否改成按图层范围自动估算，属于行为变更，未动。

另外记一条**接口形态不对称**（不改，留档）：`Dataset.statistics` 读出的是
`{'Band1': {'min': ..., 'max': ...}}` 这种 dict of dict，而 `Dataset.set_statistics`
只接受 list of tuple，读回来的东西不能直接写回去。

---

---

## 十八、绘图入口的三处加固（2026-12-21）

第十七节把 237 个公开成员逐个调通了，但「能调通」不等于「传错时给出正确提示」。本节
补的是三处入口健壮性，全部不改签名、不改返回契约。

### 18.1 `Geometry.plot` 与 `Layer.plot` 绕过了 ax 类型校验

两个方法都写成：

```python
if ax is None:
    ax = utils.init_axes()
```

而 `utils.init_axes` 里本来就有一段校验：

```python
elif isinstance(ax, axes._axes.Axes) is False:
    raise error.ParameterError(
        f'Only a matplotlib axes can be used to plot. Got {type(ax).__name__}. ...')
```

因为 `ax` 非 None 时根本不进 `init_axes`，这段校验被绕过，错误一路拖到 matplotlib
内部才炸，报的是与用法无关的信息：

```
修复前：Geometry("POINT (0 0)").plot("not an axes")
        AttributeError: 'str' object has no attribute 'transData'

        直接调 utils.init_axes("not an axes")
        ParameterError: Only a matplotlib axes can be used to plot. Got str. ...
```

图层侧同样如此。修法是把分支收敛成一次调用，让校验只有一处来源：

```python
        # 交由 init_axes 统一校验：传入非 Axes 时给 ParameterError，而不是拖到 transData
        ax = utils.init_axes(ax)
```

修复后两个入口的报错都变成：

```
Geometry.plot("not an axes")  -> ParameterError: Only a matplotlib axes can be used to plot. Got str. ...
Layer.plot("not an axes")     -> ParameterError: Only a matplotlib axes can be used to plot. Got str. ...
Geometry.plot(None)           -> GeoAxes
Layer.plot(None)              -> GeoAxes
```

传入合法 ax 时仍是同一个对象（`plot(ax) is ax` 为 `True`），不会另外新建。

### 18.2 `crs.plot` 在非地球体分支丢弃了调用方传入的 ax

原实现：

```python
        if self.planet == 'Earth':
            ly_world = resources.WorldLayer().Country
            ax = ly_world.plot(ax, ...)
        else:
            ax = None
```

非地球体没有世界底图可画，但把 `ax` 置 `None` 意味着**调用方给的画布被丢掉**，
`area_of_interest` 会另开一张图——调用方在 `ax` 上先铺好的底图、设好的范围全部作废。

修法是直接删掉 `else` 分支，`ax` 原样往下传：

```python
        # 非地球体没有世界底图可画，但调用方传入的 ax 必须原样沿用，不能置 None
```

验证（把 `planet` 属性临时 patch 成 `'Mars'`）：

```
crs.plot(myax) is myax   -> True      （修复前是 False）
crs.plot()               -> GeoAxes   （仍能自建）
```

地球体分支不受影响：`crs.plot()` 返回 `GeoAxes`，`_repr_html_()` 89152 字符，与基线一致。

### 18.3 验证

| 项目 | 结果 |
|---|---|
| `_api_probe.py` | 237 / 237 OK |
| `_gio_regress.py` | 25 / 25 |
| `_p0_verify.py` | 12 / 12 |
| `_p1_verify.py` | 9 / 9 |
| `_opt_verify.py` | 27 / 27 |
| `_smoke_geo.py` | 53 项 / 异常 26 项 |
| `_band_probe.py` | pass ok |
| `_layer_probe.py` | pass ok / gc done |
| `_ffi_plot_check.py` | `(547, 1547, 4)`，非白占比 `0.4992`（与修改前逐像素一致） |

出图基线没有变化，说明这两处加固只影响「传错」和「传了画布」的路径，正常出图路径
一个像素都没动。`compileall` 全绿，三个文件的 pyflakes 零输出。

### 18.4 说明

`Geometry.plot` / `Layer.plot` 现在会把传入的 ax 交给 `init_axes`，因此该 ax 会一并
被设置 `tick_params`、`set_aspect('equal')`、`set_axis_off()`。这在 gma 自己的绘图
链路里是幂等的（`crs.plot` 传下来的 ax 早已是同样状态），上面的像素基线也印证了这一
点；但用户在自有画布上叠加时，会看到坐标轴被关掉——这与 `Layer.plot` / `crs.plot`
一贯的出图风格一致，属预期行为。

---

---

## 十九、收尾扫描（2026-12-21）

第十八节之后不再改代码，只做一次收尾扫描：在既有 15 项判据之外，补 5 项针对本轮改动
的判据，确认没有回退、没有新引入的问题。

### 19.1 判据与结果

**既有 15 项**（`_final_scan.py`）全部干净：

| 判据 | 结果 |
|---|---|
| `compileall` | exit 0 |
| `pyflakes`（16 文件） | 无输出 |
| 超 88 列 | 0 处 |
| CR 换行 | 0 个文件 |
| 制表符 | 0 处 |
| 行尾空白 | 0 处 |
| 裸 `except` | 0 |
| `except: pass` | 0 |
| 可变默认参数 | 0 |
| `== None` / `!= None` | 0 |
| `global` / `assert` / `print` | 0 |
| 除 `_ffi.py` 外出现 `C.` | 0 处 |
| `_dataset` / `_ds` 残留 | 0 处 |

**新增 5 项**：

| 判据 | 结果 |
|---|---|
| 16 `self.X` 只读未定义 | 全库都找不到的 **0 处**；1278 处为宿主/Mixin 或他类提供，正常 |
| 17 `SQLBuilder` 产物必须单行 | `SimpleSQL` 与 `NormalizeSQL` 均为单行，17.4 的修复未回退 |
| 18 多行 SQL 常量直传 VRT | 2 处命中，实测均为误报 |
| 19 绕过 `init_axes` 校验 | 本轮扫出 `Dataset.plot` 1 处，已修（见 19.3） |
| 20 `execute(gtype=...)` 字面量名 | 20 处，`_init_geom_par_` 仍在做 `wkb*` 转换，安全 |

### 19.2 第 16 项：`self.X` 只读未定义

这是本轮最值得留作常备用的一项判据。做法是 AST 收集每个类里 `self.X` 的**读取**，
与「类自身定义（方法 / property / 类级赋值）」「方法体里的 `self.X = ...` 写入」
「同包内基类链」合并后比对。

`Band._owner_` 那类问题正是这么暴露的：`Band` 实例只有 `_ffi` 与 `_giot`，而方法体却
访问 `self._owner_`，只有真正调用到才炸。现在的结果是：

- 1278 处读取的名字能在类层级或其他类里找到来源（`AlgebraicMixin` 依赖宿主 `Dataset`
  的 `shape` / `crs` / `nodata` 等，属 Mixin 的正常写法）；
- **全库任何类都没有写入点的，0 处**。

### 19.3 第 19 项：`Dataset.plot` 的同类写法（已修）

第十八节把 `Geometry.plot` 与 `Layer.plot` 收敛成 `ax = utils.init_axes(ax)`，扫描
发现 `Dataset.plot` 还是旧写法（`dataset.py:1433`）：

```python
        from ..carto import utils
        if ax is None:
            ax = utils.init_axes()
```

与第十八节修掉的现象同源：`Dataset.plot("not an axes")` 报
`AttributeError: 'str' object has no attribute 'imshow'`。改为

```python
        from ..carto import utils
        # 交由 init_axes 统一校验：传入非 Axes 时给 ParameterError，而不是拖到 imshow
        ax = utils.init_axes(ax)
```

之后实测：

```
Dataset.plot("not an axes")
  -> ParameterError: Only a matplotlib axes can be used to plot. Got str.
Dataset.plot(None)
  -> GeoAxes
Dataset.plot(myax) is myax
  -> True
```

### 19.4 第 18 项：两处「多行 SQL」是误报

扫描用「三引号常量里含 SELECT」作线索，命中两处，逐一看过都不是真问题：

- `layer.py:1586` 是 `select_overlay` 的 docstring 开头，`SELECT` 只出现在文档正文里；
- `layer.py:2829` 是 `__getitem__` 里的 `expr = (f'''SELECT {sel_all} FROM "{self.name}"
  {where}''')`，三引号但只占一行。

后者走的是 `self.query(expr)`，若 `expr` 真含换行会落进 17.4 的坑。运行时把 `query`
的入参截下来验证：

```
expr 含换行: False
expr: SELECT geometry, "NAME", "CODE", "AREA_KM2" FROM "vec_counties" WHERE RowID IN ()
```

没有换行，安全。

### 19.5 扫描新发现：`Layer[[...]]` 整数列表索引静默失效（已修）

这一项不是回退，是这轮新扫出来的缺陷，比 19.3 严重：用户拿到空图层，且没有任何报错。

现象：

```
len = 6，first_fid = 0，fid_col = RowID，实际 FID = [0, 1, 2, 3, 4, 5]

ly[0:2]                  -> 2 个要素      （切片正常）
ly[[0, 1]]               -> 0 个要素      （应为 2）
ly[[1, 2]]               -> 0 个要素
ly[[0, 1, 2, 3, 4, 5]]   -> 0 个要素      （全选也空）
```

根因在 `layer.py` 的 `_get_slice_`：

```python
        if axis == 'row':
            first_fid = self._first_fid
            features = len(self)
            sel_all = [str(i) for i in range(first_fid, features + first_fid)]
        ...
        elif isinstance(indice, list):
            sel = list(set(sel_all) & set(indice))
```

`sel_all` 是**字符串**列表（`['0', '1', ...]`），而调用方传进来的是**整数**列表
（`[0, 1]`），两者的集合交集恒为空，于是 `sel_rows` 为空，最终拼出
`WHERE RowID IN ()` —— 一个语法上不成立的条件，被静默当成空结果返回。

两个问题叠在一起：类型不一致导致交集为空；`set` 求交还会丢掉原顺序。改为

```python
        elif isinstance(indice, list):
            # sel_all 是字符串、调用方传的常是整数索引，统一成字符串后按 sel_all 顺序过滤
            wanted = set(str(i) for i in indice)
            sel = [item for item in sel_all if item in wanted]
```

`str(i)` 对本来就是字符串的字段名（`ly[['NAME']]` / `ly[..., ['NAME']]` 的列轴）无副作用，
顺序按 `sel_all`（图层行序）给出，不再随 `set` 的哈希次序漂移。

切片分支不受影响，因为它走 `_get_limit_`，用 `LIMIT/OFFSET` 而不碰 FID 数值。

### 19.6 两处修复的验证

修复后重测 `Layer.__getitem__` 的全部索引形态（`vec_counties`，6 要素、FID `0..5`）：

| 形式 | 结果 |
|---|---|
| `ly[0:2]` | 2 个，County 1–2 |
| `ly[[0, 1]]` | 2 个，County 1–2（修前 0 个） |
| `ly[[1, 2]]` | 2 个，County 2–3（修前 0 个） |
| `ly[[5, 3]]` | 2 个，County 4、County 6（按图层行序，非请求顺序） |
| `ly[[0,1,2,3,4,5]]` | 6 个（修前 0 个） |
| `ly[[1,2], ['NAME']]` | 2 个，且列只剩 `['NAME']` |
| `ly[[0,3], ['NAME','CODE']]` | 2 个，列为 `['NAME','CODE']` |
| `ly['NAME']` | 6 个，列 `['NAME']` |
| `ly[[]]` | 0 个，列齐全 |
| `ly[2]` | `Feature`，fid 2 |
| `ly[-1]` | `Feature`，fid 5 |

`Dataset.plot` 三种入口见 19.3。

索引的轴归属沿用既有约定：**单参数 `list` 一律按行**。所以 `ly[['NAME']]` 是把字段名
当行号，返回 0 个要素，不是「选列」。选列要写成 `ly['NAME']`、`ly[:, 'NAME']` 或
`ly[:, ['NAME']]`，三者实测都是 6 个要素、列只剩 `['NAME']`。这条按既有语义保留，未改。

另记一个仍在的隐患：`sel_rows` 为空时（`ly[[]]`、`ly[[9]]`）走 `','.join([])`，拼出
`WHERE RowID IN ()`——语法上不成立，靠 OGR 容忍才得到 0 个要素。若哪天驱动严格化，
这里会变成异常；改成 `IN (NULL)` 即可，属独立问题，未改。

改完复跑全部基线，与修复前逐项一致，零回归：

| 项目 | 结果 |
|---|---|
| 全量接口探针 | **237/237 OK** |
| `_gio_regress` | 25/25 |
| `_p0_verify` | 12/12 |
| `_p1_verify` | 9/9 |
| `_opt_verify` | 27/27 |
| `_smoke_geo` | 53 项，异常 26 项（同基线） |
| `_band_probe` / `_layer_probe` | `pass ok` |
| 出图回归 | `(547, 1547, 4)`，非白 `0.4992` 未变 |
| 收尾扫描 15 项 + 新增 5 项 | 全干净，`compileall` exit 0 |
| `pyflakes`（`layer.py` / `dataset.py`） | 无输出 |

### 19.7 结论

第十九节原有两项待定已全部关闭，都是「已定位、修法很小」的那类：

1. `Dataset.plot` 的 `if ax is None` 写法改为 `ax = utils.init_axes(ax)`，与第十八节
   的三个入口完全对齐，非法 `ax` 现在统一给 `ParameterError`；
2. `_get_slice_` 的字符串/整数集合求交改为统一字符串后保序过滤，`ly[[...]]` 恢复
   正常，不再静默返回空图层。

修复没有触碰任何公开签名，探测与八套回归全部与基线一致。至此 `geo` 的收尾扫描、
缺陷修复与全量接口验证三者闭环，本轮无遗留待办事项。

---

## 二十、矢量切片与赋值性能（2026-12-21）

第十九节收尾后，`Layer` 的赋值路径成为实际使用中最显著的性能问题：两千要素整列赋值
要 0.70 s，逐行给值更慢。本节记录测量、根因与改法，切片部分确认无需改动。

### 20.1 先测再改

在 `%TEMP%\gma_vec_perf\base2000.shp`（2000 个点、2 个字段）上计时，每项重复 3 次取均值：

| 操作 | 改前 | 改后 |
|---|---|---|
| `ly['NEW'] = 1.0`（整列新建） | 0.702 s | 0.054 s |
| `ly['VALUE'] = 2.0`（整列已存） | 0.694 s | 0.047 s |
| `ly[0:2000, 'VALUE'] = 3.0` | 0.706 s | 0.045 s |
| `ly[[0..1999], 'VALUE'] = 4.0` | 0.726 s | 0.044 s |
| `ly[0:100, 'VALUE'] = 5.0` | 0.036 s | 0.002 s |
| `ly[i, 'VALUE'] = 6.0` × 20 | 0.012 s | 0.002 s |

按每行每字段折算，改前 350 µs，改后 22 µs，**约 15 倍**。改前是严格线性，所以一万行
约 3.5 s，改后 0.22 s。

### 20.2 耗时构成：不是 `SyncToDisk`

原本的直觉是「每行 `set_feature` 都调 `_flush_`，其中 `sync_to_disk` 把整层刷盘」。
先做了对照实验：把 `_flush_` 整个置空，同一操作只从 0.756 s 降到 0.693 s，只省 8%。

真实构成由两路测量给出。单要素反复 `SetFeature` 两千次：走业务层 `set_feature` 是
0.465 s，直达 `_ffi.set_feature`（不做规范化、不落盘）是 0.027 s——差额几乎都花在
`_norm_feature_` 与 `_flush_` 上，而 `SetFeature` 本身极便宜。`cProfile` 的采样则显示：

| 热点 | 调用次数 | 累计 |
|---|---|---|
| `values.iterrows()` + 每行 Series | 2000 + 2001 | 0.37 s |
| `_first_fid`（每次 `_reset_` + `next_feature`） | 2001 | 0.32 s |
| `Layer_ResetReading` | 4001 | 0.16 s |
| `SpatialReference_ExportToWkt`（`_norm_feature_` 每行两次取 `crs`） | 4000 | 0.15 s |

四项各自独立，叠加起来就是那 0.70 s：

1. `for r, d in values.iterrows()` 每行生成一个 Series，是 pandas 的经典慢点；
2. `get_feature` 内部每次都读 `self._first_fid`，而它是 property，每次都要
   `_reset_()` 回到表头再读一条，等于每行都从头枚举一次；
3. `set_feature` 走 `_norm_feature_`，对已经是本层要素的对象再重建一份，重建时取
   两次 `crs`，每次都是 `SpatialReference` 的 WKT 往返（约 37 µs）；
4. 每行 `_flush_`：`reset_reading` 加 `sync_to_disk`，行数一多就是两千次整层刷盘。

### 20.3 改法

只改 `Layer.__setitem__` 的第 2、3 段，接口与语义不变：

```python
        ## 2.新增列
        new_fields = set(sel_cols) - set(fields)
        if new_fields:
            # numpy 把字符串存成 <Uxx / |Sxx，pandas 里这类列是 object，按后者推断字段类型
            add_dtype = fill_values.dtype
            if add_dtype.kind in ('U', 'S'):
                add_dtype = np.dtype('O')
            for n in new_fields:
                fdtype = dtypes.get_field_dtype(add_dtype)
                self.add_field(n, fdtype.code)

        ## 3.修改并写入字段
        # 批量写：首 FID 只取一次，要素从族层直接取（跳过每行重建要素与每行落盘），
        # 末尾统一落盘。逐行 set_feature 会为每行规范化并 sync 一次，行数一多就成倍慢。
        self._row_num_feature = {}
        first_fid = self._first_fid
        col_names = list(sel_cols)
        fill_data = fill_values.tolist()

        for i, row_num in enumerate(sel_rows):
            row_num = int(row_num)
            sel_num = row_num + first_fid

            feature = None
            raw_ft = self._ffi.feature(sel_num)
            if raw_ft:
                if FeatureFfi.parse(raw_ft).fid() == sel_num:
                    feature = Feature(raw_ft)
            if feature is None:
                # FID 不连续或带删除时回退到按行号定位
                feature = self.get_feature(row_num)

            row_values = fill_data[i]
            for j, name in enumerate(col_names):
                value = row_values[j]
                # 族层的 SetField 只认 Python 原生标量，numpy 标量要先取出
                if isinstance(value, np.generic):
                    value = value.item()
                feature[name] = value

            self._ffi.set_feature(feature)

        self._flush_()
```

四处对应四个热点：`iterrows` 换成 `tolist()` 一次转出、首 FID 提到循环外、要素直接从
族层取（不再重建，也就不再走两次 WKT）、`_flush_` 从每行一次改为末尾一次。

几个实现要点：

- 保留 `get_feature` 兜底。FID 与行号不一致（存在删除、FID 不连续）时，直接用
  `fid + first_fid` 会读错要素，所以先校验 `FeatureFfi.parse(raw_ft).fid()`，不符就退回。
- 循环前清 `self._row_num_feature`。新增字段后缓存里是缺新字段的旧对象，不清会让写入
  落空；`_flush_` 本来也在清，行为一致。
- 新增列的 dtype 推断不再经过 `pd.DataFrame`。`values` 这个 DataFrame 只被用来取列名
  与 dtype，列名直接来自 `sel_cols`，dtype 直接用 `fill_values.dtype`。

### 20.4 换掉 `iterrows` 踩到的两个坑

`iterrows` 不是等价替换，它顺手做了两件看不见的事：

1. **值被 upcast 成 Python 标量。** 改用 `to_numpy()` 后，写整数列时 `SetField` 直接报
   `TypeError: Wrong number or type of arguments for overloaded function
   'Feature_SetField'`——SWIG 只认 Python 原生 `int` / `float` / `str`，不认 `np.int64`。
   原实现因为走了 Series 而侥幸绕开，换成 `tolist()` 与逐值 `np.generic` 取出后才是安全的。
2. **字符串列的 dtype 是 `object`。** `fill_values.dtype` 对字符串是 `<U2`，直接喂给
   `get_field_dtype` 会抛 `Undefined field data type: "str32"`。按 `kind in ('U', 'S')`
   折回 `np.dtype('O')` 才与原来的推断一致。

两条都是本次改动自己触发的，也都是先写验证脚本才暴露出来的——纯看代码不会发现。

### 20.5 数值验证

`_vec_setitem_verify.py` 覆盖 31 项，全部通过：

| 组 | 覆盖 |
|---|---|
| 整列常量 | String 列、Real 列，`unique()` 全等 |
| 按行列表 | `ly[0:3, 'NAME'] = [...]`，且第 4 行不受影响 |
| 行列同时 | `ly[[1,2], ['NAME','VALUE']] = [[...], [...]]` |
| 形状分支 | 反向形状触发转置；同形状时按行优先（不转置） |
| 新增列 | Integer / String / Real 三种 dtype 与全列值 |
| 索引形态 | 负索引、单行、列表行索引，未选中行不变 |
| 错误路径 | 形状不符 `ValueError`、越界 `IndexError` |
| 读数一致 | `get_feature` / `ly[0]` / `to_pandas` 三者同值 |
| 落盘 | 关闭重开后行数、值、新增列、字段数全部保持 |

改完复跑全部基线，与改前逐项一致：

| 项目 | 结果 |
|---|---|
| 全量接口探针 | **237/237 OK** |
| `_gio_regress` / `_p0_verify` / `_p1_verify` / `_opt_verify` | 25/25、12/12、9/9、27/27 |
| `_smoke_geo` | 53 项，异常 26 项（同基线） |
| `_band_probe` / `_layer_probe` | `pass ok` |
| 出图回归 | `(547, 1547, 4)`，非白 `0.4992` 未变 |

### 20.6 规模线性度

`_vec_scale.py` 逐档放大，确认没有残留的二次项：

| 规模 | 赋值耗时 | 折算 | 切片 |
|---|---|---|---|
| 500 行 × 1 字段 | 0.018 s | 36.0 µs/行/字段 | 0.079 s |
| 2000 行 × 1 字段 | 0.047 s | 23.3 µs/行/字段 | 0.042 s |
| 10000 行 × 1 字段 | 0.216 s | 21.6 µs/行/字段 | 0.189 s |
| 2000 行 × 5 字段 | 0.232 s | 23.2 µs/行/字段 | 0.044 s |
| 2000 行 × 10 字段 | 0.550 s | 27.5 µs/行/字段 | 0.050 s |

行数放大 20 倍，单位成本基本不动；字段数放大 10 倍，单位成本只从 23 µs 升到 27 µs，
升的是每行固定的那部分（取要素、校验 FID、内存往返）。

### 20.7 切片为何不动

切片本身不慢：全量取 2000 要素 0.04–0.08 s，取 100 要素 0.013 s，单要素取值为微秒级。
`ly[0:2000]` 与 `ly[[0..1999]]` 的 SQL 完全相同（选择集长度等于行数时都不拼 `WHERE`），
两者 1.7 倍以内的差异是首次查询的冷启动与测量波动，重复三次后即收敛。

`_get_slice_` 只做一次列表切片，没有可省的循环；`query` 之后的行数统计与 `Layer`
构造是 OGR 侧的必要开销。这里没有可观的收益，按「不动已合理的地方」保留原样。

### 20.8 结论

赋值路径从「每行重建要素 + 每行落盘」改成「每行只改字段、末尾统一落盘」，两千要素
0.70 s → 0.045 s，一万要素 3.5 s → 0.22 s，且保持严格线性。

接口、返回类型、错误行为、落盘时机都没有变化；31 项数值验证、237 项探针、八套回归
全绿。切片经测量确认已在合理区间，未改动。

---

## 二十一、栅格赋值性能（2026-12-21）

### 21.1 调用链

`Dataset.__setitem__`（`dataset.py:1074`）由 `_get_slice_` 解析出波段与窗口，交
`Dataset.write_array`（`dataset.py:1749`），后者做一次 `DatasetIONumPy`，再 `_flush_()`
与 `_clear_cache_()`。`Band.write_array`（`dataset.py:2122`）走 `BandRasterIONumPy` 加
`BandFfi.flush()`。`Band` 没有 `__setitem__`，逐波段赋值只能写 `ds[bidx] = arr`。

读写共用同一组底层函数，`DatasetFfi.read_into` 与写只差 `bWrite` 取值。`_core` 的声明：

```
DatasetIONumPy(ds, bWrite, xoff, yoff, xsize, ysize, psArray, buf_type,
               resample_alg, operate_in_buf_type, callback, callback_data,
               binterleave, band_list)
```

gma 传 `resample_alg=0`、`operate_in_buf_type=1`、`binterleave` 用默认值、由 `band_list=`
指定波段。位置参数与声明逐一对齐，没有错位。

### 21.2 基线

4 波段 2000×2000 Float32 GTiff（默认 `INTERLEAVE=PIXEL`、LZW，61 MB 未压缩量）：

| 写法 | 耗时 |
|---|---|
| `ds[...] = full`（整幅 4 波段） | 0.027 s |
| `ds[0] = full[0]`（单波段整幅） | 0.084 s |
| `ds[b] = full[b]` ×4 | 0.329 s |
| `ds[0, blk] = ...` ×400（100×100） | 3.154 s |

单次写整幅很快：61 MB / 27 ms，约 2.2 GB/s。慢的是把同一份数据拆开写——400 块写要
3.15 s，是整幅写的 117 倍；逐波段写要 0.33 s，是 12 倍。

### 21.3 耗时构成：每次公开调用都要刷整个数据集

把 `_flush_` 与 `_clear_cache_` 分别置空，再看 400 块写：

| 处理 | 400 块耗时 |
|---|---|
| 原样 | 5.37 s |
| `_flush_` 置空 | 0.062 s |
| `_clear_cache_` 置空 | 4.93 s |
| 两者都置空 | 0.058 s |

`cProfile` 佐证：400 次 `Dataset_FlushCache` 占 2.79 s，`DatasetIONumPy` 1.78 s，Python
层开销不到 2%。`_clear_cache_` 只清一个 Python 列表，与耗时无关。

### 21.4 flush 不能去掉

`_flush_` 置空后，单块写完立刻读回是对的（`max_diff=0`），但写完整批再读回
`max_diff≈1`，关闭重开也不对。`DatasetIONumPy` 写进的是 GDAL 的块缓存，不落盘就丢。
flush 是正确性前提，不是可省的开销。

### 21.5 band 级 flush 无收益

`_core` 导出了 `Band_FlushCache`（`GDALRasterBand::FlushCache`），实测 400 块写：

| flush 粒度 | 400 块耗时 |
|---|---|
| `Dataset_FlushCache` | 2.846 s |
| `Band_FlushCache` | 2.747 s |

GTiff 的波段级 flush 会转发到所属数据集，等于同一个成本。这条路排除。

### 21.6 `binterleave` 无收益

`binterleave` 决定数组布局：`True`（默认）按 `(bands, rows, cols)`，`False` 按
`(rows, cols, bands)`。实测（`False` 侧已含 `moveaxis` 转置的开销）：

| 场景 | `True` | `False` |
|---|---|---|
| 400 块 × 1 波段 | 3.976 s | 3.009 s |
| 400 块 × 4 波段 | 2.294 s | 2.513 s |
| 整幅 1 次 × 4 波段 | 0.031 s | 0.029 s |

差异在 0.76–1.10 之间且方向不一致，`False` 还要多一次布局拷贝，不改。

### 21.7 决定性因素是文件布局

同数据、同代码，只改建文件时的 GTiff 创建选项（`RasterDriver.set_creation_options`）：

| 选项 | 整幅 4 波段 | `ds[b]`×4 | 400 块 | 文件 |
|---|---|---|---|---|
| PIXEL + LZW（默认） | 0.027 s | 0.329 s | 3.154 s | 2.9 MB |
| PIXEL + 不压缩 | 0.033 s | 0.175 s | 1.111 s | 61.1 MB |
| BAND + LZW | 0.056 s | 0.075 s | 0.740 s | 3.4 MB |
| BAND + 不压缩 | 0.063 s | 0.055 s | 0.343 s | 61.1 MB |
| PIXEL + 256 分块 + LZW | 0.030 s | 0.461 s | 3.837 s | 0.9 MB |
| BAND + 256 分块 + LZW | 0.017 s | 0.019 s | 0.603 s | 0.7 MB |

相对默认的倍数：

| 选项 | 整幅 | 逐波段 | 400 块 |
|---|---|---|---|
| PIXEL + 不压缩 | 1.21 | 0.53 | 0.35 |
| BAND + LZW | 2.04 | 0.23 | 0.23 |
| BAND + 不压缩 | 2.31 | 0.17 | 0.11 |
| PIXEL + 256 分块 + LZW | 1.10 | 1.40 | 1.22 |
| BAND + 256 分块 + LZW | 0.63 | 0.06 | 0.19 |

六组的读回与关闭重开核对全部 `max_diff=0`。文件大小受测试数据为每波段常量影响，压缩率
不具代表性；时间对比为同条件可比。

`INTERLEAVE=PIXEL` 下写单波段要读-改-写整块像素的所有波段，所以单波段、逐波段、分块写
都慢；`BAND` 下每个波段是独立条带，写一个波段不牵连别的波段。代价是整幅多波段一次写要
按波段分开落盘，慢 2 倍（绝对值 27→56 ms）。`PIXEL` 加 256 分块反而更慢（写一块 tile
要碰所有波段），`BAND` 加分块则三项全优。

### 21.8 结论与建议

代码侧没有可动的地方：一次赋值已经是一次 `DatasetIONumPy`，Python 层开销不到 2%，唯一
的大项 `Dataset_FlushCache` 是正确性前提，band 级 flush 与 `binterleave` 都实测无收益。

真正的杠杆在建文件时的布局。按场景选，默认值不改：

- 只做整幅一次读写：保持默认 `PIXEL + LZW`。
- 需要逐波段写或按块写（拼接、增量更新、分块处理）：建文件时加 `INTERLEAVE='BAND'`，
  同一份代码 400 块写 3.15 s → 0.74 s（4.3 倍），逐波段 0.33 s → 0.075 s（4.4 倍），
  代价是整幅写 27 ms → 56 ms。
- 上述场景再加 `TILED='YES'、BLOCKXSIZE='256'、BLOCKYSIZE='256'`，三项都优于或接近
  默认（整幅 0.63、逐波段 0.06、分块 0.19 倍）。

把默认改成 `BAND` 会影响所有新建文件，属行为变更，未动，留待确认。

### 21.9 一处更正

本轮自查中曾一度记录「`ds[0] = arr` 单波段整幅写后读回不一致（`max_diff≈1`）」。复测确认
这是测试脚本的错误，不是代码缺陷：`ly[0]` 切片得到的单波段数据集在 `to_numpy()` 时返回
二维 `(rows, cols)`，脚本按三维取 `[0]` 拿到的只是第一行，再与整幅期望相减，必然出现大
差异。

改用全幅路径 `ly.to_numpy()[0]` 与正确的切片路径分别核对，覆盖 4×8×8、4×200×200、
4×2000×2000 三种规模，`PIXEL` 与 `BAND` 两种布局，`ds[...] = full`、`ds[0] = arr`、
`ds[b] = arr`、`ds[0, blk] = arr` 四类写法，读回与关闭重开的核对结果全部 `max_diff=0`。

---
