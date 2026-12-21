# gma `_algos/geo` 改动归类总览

本文把本阶段对 `gma/_algos/geo` 的全部代码改动（含三处目录外调用点）按性质归类。逐条的
排查过程、证据与验证输出在 `code-review-geo.md`（第一至二十一节），族层重构的设计依据在
`design-v5.md`，本文只做归纳与索引。

## 0. 范围与实测规模

| 项       | 值                                                            |
| --- | --- |
| 改动基线    | `%TEMP%\gma_all_bak_20261220\_algos\geo`（14 个 `.py`，13841 行） |
| 改动现状    | `site-packages\gma\_algos\geo`（16 个 `.py`，13886 行）           |
| 差异块     | 1635 块，新增 4897 行，删除 4850 行                                   |
| 新增文件    | `_ffi.py`（1274 行）、`static.py`（28 行）                          |
| 目录外同步改动 | `_algos/carto/vector.py`、`etools.py`、`spmis/prepare.py`      |

14 个既有文件净减约 1250 行，新增的两个文件承接约 1300 行，总量基本持平 —— 这是一次搬家，
不是一次膨胀。

改动分十类，按影响面从大到小排列。每类的规模都取自基线快照与现状的逐行比对，不是估数；
口径差异（文件行数按行尾计、diff 按块计）会有 1–2 行的出入。

---

## 一、结构性改动：族层（`_ffi`）的建立

本阶段最大的一项。原来每个业务类各自拿底层句柄、各自包错误检查，句柄的生命周期散落在
业务层；现在全部收进 `_ffi.py` 的「一族一层」结构。

| 编号  | 改动                                                                                                                                                             | 落点                     |
| --- | --- | --- |
| 1.1 | 新增 `_ffi.py`：句柄工具（`call` / `call_handle` / `call_ogr` / `gdal_fun_decorator` / `open_dataset` / `get_link` / `get_info` / `to_handle`）、`FfiBase`、12 个族类、3 个读取器 | `_ffi.py` 全文           |
| 1.2 | `base.py` 减重：`gdal_fun_decorator`（32 行）移入族层；`geom_error_info` 改名 `ogr_error_info` 后移入；`open_ex`、`get_sel`、`get_indices`、`get_name` 等模块级函数就地改写                  | `base.py` 395 → 279 行  |
| 1.3 | 新增 `static.py`：边界内缩量、默认世界边界、行星半径、随机名字符集                                                                                                                        | `static.py` 全文         |
| 1.4 | 读缓存与 flush 的归属从 `Dataset` 实例迁到 `DatasetFfi` / `BandFfi`                                                                                                        | `_ffi.py`、`dataset.py` |
| 1.5 | `__init__.py` 补 `__all__` 并注明用途                                                                                                                                | `__init__.py` 3 → 25 行 |

12 个族类：`DriverFfi`、`ColorTableFfi`、`FeatureDefnFfi`、`FieldDefnFfi`、`FeatureFfi`、
`BandFfi`、`DatasetFfi`、`GeoDatabaseFfi`、`LayerFfi`、`SpatialReferenceFfi`、
`CoordinateTransformationFfi`、`GeometryFfi`。

族层是内部实现，业务层只经私有的 `self._ffi` 访问，因此族层 doc 用中文、族层保留
`flush` / `close` / `path` 等不带下划线的转发方法 —— 这两点与业务层的规范相反，是设计使然。

---

## 二、功能缺陷修复（P0，5 条，全部修复）

| 编号   | 缺陷                                                      | 改动                                       |
| --- | --- | --- |
| P0-1 | `Dataset.algebraic(driver=...)` 必定抛 `UnboundLocalError` | `driver` 改用 `kwargs.get`，`dtype` 提到分支外   |
| P0-2 | `algebraic` 输出栅格的 y 分辨率算错，地理范围只剩一半                      | y 分辨率改用行数                                |
| P0-3 | `Dataset._iter_array_` 元组解包数量不匹配，方法完全不可用                | 补上第三段解包                                  |
| P0-4 | `extract_values` 读到写入前的过期缓存                             | 读缓存下沉到 `DatasetFfi.read_cache`           |
| P0-5 | `Band.write_array` 写完不落盘，业务层没有 flush /close             | `BandFfi` 增 `_owner_`，`flush()` 转发到所属数据集 |

P0-4 与 P0-5 是同一处结构：`BandFfi` 把传入的 `DatasetFfi` 记在 `_owner_` 上，读缓存容器
随之从 `Dataset` 实例移到 Ffi 层。于是 `Band` 写入既能清掉所属数据集的缓存，也能落盘，
业务层不必再自己摸句柄。

---

## 三、风险点修复（P1，4 条，全部修复）

| 编号   | 风险                                     | 改动                                |
| --- | --- | --- |
| P1-6 | `extract_values([])` 与空输入判断自相矛盾        | `init_points` 对空输入返回 `(0, 2)` 空数组 |
| P1-7 | `extract_values` 忽略仿射变换的旋转项            | 旋转项非零时抛 `ParameterError`，doc 写明限制 |
| P1-8 | `to_dataset` 用用户传入的字段名原文拼 `ATTRIBUTE=` | 循环里记下 `ftype.name`，`ATTRIBUTE` 用它 |
| P1-9 | SQL 拼接不加标识符引号                          | 新增 `_quote_name`，引用表名、字段名、统计字段与别名 |

P1-9 有边界：`_build_select_items_` 是基类方法，`SimpleSQL` 传纯字段名、`NormalizeSQL` 传
`a0."NAME"` 这种已限定表达式，若在基类统一包裹，后者会变成 `"a0.""NAME"""`。因此引用只做
在生成字段列表的那一处与 `NormalizeSQL` 拼 `a{i}."字段"` 的地方。`where` 与 `group by`
保持原样 —— 调用方传的是表达式而不是标识符，加引号会破坏语义。

---

## 四、对外接口：实现与声明对齐（4 项）

| 编号  | 问题                                                                                         | 处理                     |
| --- | --- | --- |
| 4.1 | 多行 SQL 在 OGR VRT 上解析失败：含换行且 WHERE 里有 SQL 函数、且结果为空时必挂（`interior_ring`、`find_overlaps` 稳定复现） | `build_sql` 拼成单行       |
| 4.2 | `Dataset.get_palette` 有波段但无调色板时隐式返回 `None`                                                 | 末尾补 `return {}`，doc 同步 |
| 4.3 | `Geometry.bounds` 声明 `list of float` 实返 tuple；`Layer.gtype` 声明 `str` 实返 `GeometryType`     | 只改 doc                 |
| 4.4 | 色表仅支持 Byte/UInt16、已归属图层的 `FieldTypes` 是 sealed                                             | 写进 docstring，不改代码      |

4.1 是全阶段唯一一个「调用必然失败」的实现缺陷，根因在 SQL 串的换行，不在语句内容 ——
同一段 SQL 交给 `ly.query(...)` 跑是正常的。

---

## 五、绘图入口加固（2 处）

| 编号  | 问题                                                                               | 改动                               |
| --- | --- | --- |
| 5.1 | `Geometry.plot` / `Layer.plot` 绕过 `init_axes` 的 ax 类型校验，传错时报 `transData` 之类的无关错误 | 分支收敛成 `ax = utils.init_axes(ax)` |
| 5.2 | `crs.plot` 在非地球体分支把调用方传入的 ax 置 `None`，调用方画布作废                                    | 删掉 `else: ax = None`，ax 原样下传     |

出图基线 `(547, 1547, 4)` / 非白 `0.4992` 逐像素未变，说明只影响「传错」和「传了画布」的
路径，正常出图路径一个像素没动。

---

## 六、性能优化

### 6.1 矢量赋值：0.70 s → 0.045 s（约 15 倍）

改法是「每行重建要素 + 每行落盘」换成「每行只改字段、末尾统一落盘」：首 FID 提到循环外、
要素从 `self._ffi.feature(sel_num)` 直取、`iterrows` 换 `fill_values.tolist()`、`_flush_`
改末尾一次。2000 要素 0.702 → 0.047 s，10000 要素 3.5 → 0.22 s，线性度 21.6 µs / 行 / 字段。

换掉 `iterrows` 踩到两个坑，都记在报告 20.4：numpy 标量进 `SetField` 被拒绝（需 `.item()`）、
字符串列 dtype 为 `<U2` 触发未定义类型（归一到 `object`）。

### 6.2 切片：测过，不动

全量取 2000 要素 0.04–0.08 s，单要素微秒级，`_get_slice_` 只有一次列表切片，没有可省的
循环。按「不动已合理的地方」保留原样。

### 6.3 栅格：三条优化路径实测否掉

| 方向              | 实测                                          | 结论                 |
| --- | --- | --- |
| 去掉 `_flush_`    | 400 块 5.37 → 0.06 s，但数据真的丢（重开 `max_diff≈1`） | flush 是正确性前提       |
| 改 band 级 flush  | 2.846 vs 2.747 s                            | GDAL 内部转发到 dataset |
| 改 `binterleave` | 0.76–1.10 倍且方向不一致                           | 不采用                |

一次赋值已是一次 `DatasetIONumPy`，Python 层开销不到 2%。杠杆在建文件时的布局：默认
`INTERLEAVE=PIXEL` 下写单波段要读 - 改 - 写整块像素的所有波段，换 `BAND` 后分块写快 4.3 倍、
逐波段快 4.4 倍，代价是整幅一次写 27 → 56 ms。**默认值未改动**，只作为建议记录。

---

## 七、命名统一与私有化

### 7.1 公开方法改名，旧名保留为 deprecated 别名

| 旧名                    | 新名                 | 落点            |
| --- | --- | --- |
| `Geometry.get_area`   | `calculate_area`   | `geometry.py` |
| `Geometry.get_length` | `calculate_length` | `geometry.py` |
| `Dataset.stats`       | `statistics`       | `dataset.py`  |
| `Band.get_statistics` | `statistics`       | `dataset.py`  |

别名形态统一为 `'''Deprecated alias of x.'''` + 先算后返，老代码不报错、不警告、行为不变。

两条 `Geometry` 方法保持方法形态而不改 property：带 `geodesic` 开关，改成 property 就得拆成
两个名。

### 7.2 属性私有化

`crs_bounds` → `_crs_bounds`；业务层的 `flush` / `close` / `get` 类内部工具一律收成
`_flush_` / `_close_` / `_get_`，生命周期入口对外不再公开，收尾交给 `giot` 托管。

### 7.3 `LayerSpatialite` → `SpatialiteMixin`

原来 `class Layer(LayerSpatialite)`（第 3054 行），现在 `class SpatialiteMixin`（第 217 行）+
`class Layer(SpatialiteMixin)`（第 2684 行）。类名与顺序变了，类体 55 个方法逐个落在差异清单
里，属改名而非重写。

### 7.4 私有名与局部变量笔误

| 位置             | 原                                           | 改                                        |
| --- | --- | --- |
| `crs.py`       | `_world_in_targettt_` / `_world_in_targett` | `_world_in_target_` / `_world_in_target` |
| `layer.py` 3 组 | `muilt_gtype`                               | `multi_gtype`                            |

### 7.5 公开名笔误：不动

`targe_bounds` / `frame_in_targe` / `world_in_targe`（已标 deprecated 别名）、
`voronoj_diagram`、`Ellips` 属公开接口，改名即破坏兼容，留到不兼容升版。

---

## 八、文档

| 编号  | 改动                           | 规模         |
| --- | --- | --- |
| 8.1 | 公有 doc 中文改英文                 | 6 处        |
| 8.2 | 私有 doc 英文改中文单行               | 58 处       |
| 8.3 | 与实现不符的公有 doc 订正              | 4 条        |
| 8.4 | `__init__` 的 doc 不开例外，保持英文多行 | 45 处，代码零改动 |

8.3 的四条：`boundary` 抄了 `buffer` 的文案、`scale` 抄了 `select` 的文案、`shift` 的
`Shilf` 拼写、两处 `Returns a of LinearRings` 缺词。

8.4 的判定依据：`__init__` 是对外构造入口，其 doc 有首句摘要 + 参数表 + `Returns`，与
`Layer.buffer` 这类公有方法同构，不是私有实现的随手注释。压成单行会丢掉参数默认值与类型。

---

## 九、代码风格与可读性

| 编号  | 改动                                                                                                                                        | 规模                   |
| --- | --- | --- |
| 9.1 | 长函数拆分：`Dataset.__init__` 拆出 `_init_new_` / `_init_data_`；`vector_translate` 拆出 `_init_in_bds_` / `_init_out_bds_` / `_fill_tran_options_` | 2 个函数                |
| 9.2 | 可提升的函数内 import 提取到模块级                                                                                                                     | 3 处（余 40 处有环依赖或延迟理由） |
| 9.3 | 变量跨语义复用改名                                                                                                                                 | 2 处                  |
| 9.4 | 死注释删除                                                                                                                                     | 6 组 10 行             |
| 9.5 | 注释掉的旧实现删除                                                                                                                                 | 4 组 66 行             |
| 9.6 | property 重复构造消除（提到局部变量）                                                                                                                   | 4 处                  |

9.1 踩到一个坑：`Dataset.__init__` 走数组分支时，`raster_translate` 返回的临时数据集与新建
对象共用 `temporary` 计数表，拆开后临时对象提前一帧释放，`Dataset_Close` 把句柄关了，
表现是「有形状没波段」。修法是让 `_init_data_` 把临时数据集一并返回，由 `__init__` 持有到
`GIOTemporary(self)` 建好之后。

9.5 删除过程中出过一次误删：先做增行替换、再按旧行号删行，行号已偏移，把 `geometry.py` 的
`plot` 尾 `return ax` 与 `point_on_surface` 方法头一起删掉，导致 `crs._repr_html_` 报
`'Geometry' object has no attribute 'get_figure'`。从备份恢复后改用整块字符串匹配重做。

流程教训：同文件里既有增行又有删行时，删行一律用字符串匹配，不用行号。

9.6 的四处：`geometry.py:_norm_geom_`、`layer.py:_norm_feature_`、`layer.py:_norm_mlayer_`、
`feature.py:_repr_html_`。前三处是所有叠加与投影的入口，调用频次最高。

---

## 十、明确不改的（口径留档）

| 项                                                                     | 结论                                               |
| --- | --- |
| 第十四节的收敛方案（提取公共方法消除重复、模板化 overlay 与几何方法）                               | 已明确拒绝，不改接口、不收敛                                   |
| 209 处 `return <表达式>`                                                  | 存量风格，新增与改写的代码已按规范执行                              |
| 40 处函数内 import                                                        | 环依赖（`layer` / `dataset` / `geometry` 互引）与延迟导入，保留 |
| `if not points` 类「Pythonic 化」7 处                                      | `dataset.points` 是 ndarray，改成真值判断会抛歧义异常          |
| `voronoj_diagram` / `Ellips` / 三个 `targe_*` 别名                        | 公开接口，随不兼容升版处理                                    |
| `Dataset.statistics` 读 dict of dict、`set_statistics` 只收 list of tuple | 形态不对称，留档不改                                       |
| `gen_grid` 默认 `size=1`                                                | 是否按图层范围自动估算属行为变更，未动                              |
| 栅格 GTiff 默认 `INTERLEAVE`                                              | 改动会影响所有新建文件，未动                                   |

---

## 十一、文件级改动总表

| 文件               | 原行   | 现行   | 差异块 | 新增行  | 删除行  | 主要改动类别                    |
| --- | --- | --- | --- | --- | --- | --- |
| `layer.py`       | 4310 | 3928 | 544 | 1478 | 1860 | 族层下沉、Mixin 改名、赋值优化、doc、拆分 |
| `_ffi.py`        | —    | 1274 | 新增  | 1274 | —    | 族层新建                      |
| `dataset.py`     | 2286 | 2176 | 249 | 604  | 714  | 族层下沉、P0、doc、赋值、栅格         |
| `crs.py`         | 2281 | 2158 | 193 | 249  | 372  | 私有化、命名、常量迁出、plot 加固       |
| `geometry.py`    | 1447 | 1123 | 179 | 350  | 674  | 族层下沉、旧实现删除、改名             |
| `sql.py`         | 282  | 314  | 63  | 143  | 111  | 标识符引号、单行 SQL、doc          |
| `geodatabase.py` | 722  | 621  | 68  | 133  | 234  | 族层下沉、doc                  |
| `driver.py`      | 654  | 570  | 107 | 186  | 270  | 族层下沉、精简                   |
| `field.py`       | 309  | 253  | 49  | 101  | 157  | 族层下沉、`_get_` 私有化          |
| `feature.py`     | 321  | 286  | 39  | 66   | 101  | 族层下沉、property 提局部         |
| `base.py`        | 395  | 279  | 31  | 71   | 187  | 函数迁往 `_ffi`、就地改写          |
| `warp.py`        | 375  | 378  | 41  | 71   | 68   | 格式与 doc                   |
| `vrt.py`         | 293  | 302  | 50  | 83   | 74   | 格式与 doc                   |
| `_deps.py`       | 163  | 171  | 20  | 36   | 28   | doc 中文单行、格式               |
| `static.py`      | —    | 28   | 新增  | 28   | —    | 常量抽出                      |
| `__init__.py`    | 3    | 25   | 2   | 22   | 0    | `__all__`                 |

目录外同步 3 处：`_algos/carto/vector.py`（`get_area` / `get_length` 调用点 3 处）、
`etools.py`（6 处 doc 示例 `ds.stats` → `ds.statistics`）、`spmis/prepare.py`（P1-6）。

---

## 十二、改动最集中的方法（供复查定位）

差异行数最多的 15 个方法。位置表只说明「改动集中在哪里」，不表示每个方法都被重写，实际分三类：

| 文件           | 方法                                     | 差异块 | 新增 | 删除  |
| --- | --- | --- | --- | --- |
| `dataset.py` | `Dataset.__init__`                     | 13  | 88 | 67  |
| `layer.py`   | `SpatialiteMixin.calculate_statistics` | 23  | 44 | 96  |
| `layer.py`   | `read_dataframe`                       | 4   | 5  | 106 |
| `layer.py`   | `Layer.interpolation`                  | 9   | 46 | 53  |
| `layer.py`   | `SpatialiteMixin.calculate_geometry`   | 16  | 41 | 51  |
| `layer.py`   | `SpatialiteMixin.join`                 | 15  | 39 | 50  |
| `layer.py`   | `Layer.to_dataset`                     | 12  | 31 | 42  |
| `layer.py`   | `Layer.__init__`                       | 8   | 26 | 42  |
| `layer.py`   | `Layer.__setitem__`                    | 8   | 42 | 18  |
| `layer.py`   | `_fill_tran_options_`                  | 2   | 52 | 2   |
| `driver.py`  | `RasterDriver.create`                  | 8   | 26 | 31  |
| `base.py`    | `open_ex`                              | 5   | 6  | 49  |
| `sql.py`     | `NormalizeSQL._sql_items_`             | 14  | 27 | 22  |
| `dataset.py` | `raster_translate`                     | 9   | 22 | 23  |
| `dataset.py` | `AnalysisMixin.extract_values`         | 9   | 22 | 21  |

这张表只说明「改动集中在哪里」，不表示每个方法都被重写。实际分三类：

* 族层下沉：`SpatialiteMixin.*`、`Dataset.__init__`、`raster_translate` 这类，是把「自己取句柄」

  改成「走 `self._ffi`」，逻辑不变。

* doc 压缩：`read_dataframe` 的 106 行几乎全在 doc 上 ——70 行英文参数表压成一行，实现只是逐句紧凑化。

* 拆分成新函数：`_fill_tran_options_` 是 `vector_translate` 拆出来的，所以只有新增没有删除。

另有一处读 diff 时的陷阱：`base.open_ex` 标着删 49 行，其实里面混进了紧邻它的两个模块级函数
（`geom_error_info` 移走、`get_indices` 改写），方法本身没有删这么多。

---

## 十三、验证与基线

| 验证                                   | 结果                                 |
| --- | --- |
| 对外接口全量探针 `_api_probe.py`             | **237 / 237 OK**（7 个公开类、全部公开成员）    |
| `_gio_regress.py`                    | 25 / 25                            |
| `_p0_verify.py`                      | 12 / 12                            |
| `_p1_verify.py`                      | 9 / 9                              |
| `_opt_verify.py`                     | 27 / 27                            |
| `_smoke_geo.py`                      | 53 项，其中 26 项异常均为脚本有意探测的缺失入口        |
| `_band_probe.py` / `_layer_probe.py` | `pass ok`                          |
| `_vec_setitem_verify.py`             | 31 / 31                            |
| 出图基线 `_ffi_plot_check.py`            | `(547, 1547, 4)`，非白 `0.4992`，逐像素未变 |
| `compileall` / `pyflakes` / 行长 88 列  | 全绿 / 零输出 / 0 处                     |

237 项探针是按 `dir(type(obj))` 穷举公开成员逐个调用，不是挑点验 —— 上一轮 `crs.plot`
的报错恰好落在挑点验没覆盖的组合上，才改成穷举。

---

## 十四、备份与回滚

改动分批进行，每批改动前的原文件留在 `%TEMP%`，共 36 个备份目录（1 份完整快照 + 35 个
分批）。按用途索引最常用的几个：

| 目录                                                 | 内容                                    |
| --- | --- |
| `gma_all_bak_20261220`                             | **本阶段改动前的完整快照**（14 个 `.py`），整体回滚用这个   |
| `gma_bak_p0_20261221` / `gma_bak_p1_20261221`      | P0 / P1 修复前                           |
| `gma_bak_read_20261221` / `gma_bak_split_20261221` | 可读性清理、长函数拆分前                          |
| `gma_bak_opt_20261221`                             | 可优化四条落地前                              |
| `gma_bak_naming_20261221`                          | 命名统一与旧实现删除前                           |
| `gma_bak_plot_20261221`                            | 绘图三处加固前（`geometry` / `layer` / `crs`） |
| `gma_bak_close2_20261221`                          | `Dataset.plot` 与 `_get_slice_` 修复前    |
| `gma_bak_setperf_20261221`                         | 矢量赋值优化前（`layer.py`）                   |
| `gma_bak_sqlfmt_20261221`                          | `build_sql` 单行化前（`sql.py`）            |

整体回退：把 `gma_all_bak_20261220\_algos\geo` 下的 14 个文件覆盖回去，并删掉
`_ffi.py`、`static.py`。

---

## 十五、落盘到代码仓库

改动已同步进 `D:\github\gma-code\gma 3.0.x\gma`，工作区改动未提交。

| 范围 | 文件数 | 说明 |
| --- | --- | --- |
| `_algos/geo/` | 16 | 全量替换，含新增 `_ffi.py`、`static.py` |
| `_algos/core/` | 7 | `__init__` / `dtypes` / `env` / `error` / `gdata` / `tools` / `units`，新版 geo 的导入与错误类依赖 |
| `_algos/carto/` | 2 | `__init__.py` 导出 `to_bytes_io`；`utils.py` 锁定 `fig = ax.get_figure()` |
| `driver.py`（顶层） | 1 | `DriveStatistics` → `DriverStatistics` |

合计 24 个文件修改、2 个文件新增，`6152 insertions(+) / 5797 deletions(-)`。

落盘范围不是按目录拍的，是在临时装配包上试出来的依赖闭包：只补 `core` 与 `carto`
两处之后，仓库原有子包在新版 geo 下仍可导入，`carto` / `climet` / `etools` / `math` /
`rsvi` / `smc` / `sensors` 等 15 个入口全部通过。落盘后在仓库包本身上跑 34 项功能
测试全部通过，含 `crs._repr_html_()`（91043 字符、内嵌图正常）、矢量读写回读、
栅格读取与出图。

`_algos/core/sdata.py` 只存在于本地安装版且没有任何模块引用它，没有放进仓库。

geo 之外仍有 70 个文件与本地安装版不同（`gio.py` 12 vs 242 行、`climet/index.py`
803 vs 1595 行等），属仓库原有落后，不是本次改动产生，未动。

验证时临时用过 `_core.pyd` 与指向本地安装版的 `_lib` 目录联接，测完已清理。

备份：`%TEMP%\gma_repo_bak_20261221`（25 个文件，落盘前原样）。回滚把这 25 个文件
覆盖回原位、删掉 `_ffi.py` 与 `static.py` 即可。

## 十六、文档站同步与三处缺陷修复

站点 `D:\github\gma` 是 VuePress 工程，页面在 `docs/UserGuide/`，正文由 docstring、
手工示例与公式混合而成，全量重生成会丢掉手工内容，因此按签名比对做精准修补。

| 项目 | 内容 |
| --- | --- |
| 改动页面 | 19 个 md 修改、1 个改名、1 个新增 |
| 签名对齐 | 8 处，含可变默认值改 `None` 后页面未跟、`add_field` 补 `width` 与 `precision` |
| 旧名替换 | `get_area`→`calculate_area` 6 处、`get_length`→`calculate_length` 3 处、`ds.stats`→`ds.statistics` 9 处 |
| 类名改名 | `DriveStatistics` → `DriverStatistics`，页面 7 处、README 4 处、`sidebar.js` 1 处 |
| 示例输出校正 | 5 处按当前样例数据重算 |
| 验证 | 全站 248 个示例块全部通过，签名差异 0 |

三处缺陷是站点示例跑出来的，属重构漏项，已在安装版与仓库两处同步修复：

| 缺陷 | 表现 | 原因 | 修法 |
| --- | --- | --- | --- |
| `Dataset.set_crs` 静默失效 | `set_crs('WGS84')`、`set_crs(4326)` 之后 `ds.crs` 仍是空 | 业务层没有把 `str` / `int` 归一成 `CoordinateReferenceSystem`，转发层 `to_handle(..., 'crs', True)` 取不到句柄返回 `None`，`Dataset_SetSpatialRef(ds, NULL)` 直接把坐标系清空；`_HANDLE_ERRORS` 又没有 `crs` 条目，`exact=True` 也不报错 | `set_crs` 先 `CoordinateReferenceSystem(crs)` 归一，`None` 直通 |
| `ProjMethodUtil.pars` 丢失 | 站点 35 个投影方法示例全部 `AttributeError: no attribute 'pars'` | 重建时参数容器改名为 `_pars`，没有留公共只读入口 | 补 `@property pars` 返回 `_pars` |
| `base.xet` 缺失 | `etools.pansharpen` 报 `module 'gma._algos.geo.base' has no attribute 'xet'` | `geo/__init__.py` 已导出 `xet`，`base.py` 的汇总导入行漏写该名字，而 `etools.py` 用 `_bs.xet` 建 VRT 节点 | `base.py` 导入行补 `xet` |

按当前样例数据校正的示例输出：`etools.read` 的字节数 22104→45192（`grid_dem.tif` 实际
45192 字节）、`etools.pansharpen` 的 `(3, 120, 120)`→`(3, 123, 123)`（随多光谱影像尺寸）、
`smc.extraction.extract_values` 的三个采样值、`driver.VectorDriver` 的 `open_options`
默认值 `{'ENCODING': 'UTF-8'}`→`{}`、`driver.RasterDriver` 的拒绝异常 `FormatError`→
`DriverError`（`FormatError` 已随错误类重构移除）。

回归：`_api_probe.py` 237/237、`_p0_verify.py` 12/12、`_p1_verify.py` 9/9、
`_opt_verify.py` 27/27，站点示例 248/248、签名差异 0。`_smoke_geo.py` 的 53 项里有
26 项异常，是脚本有意探测的缺失入口与参数校验（`ly.shape`、`g.area`、`crs.to_crs` 等
3.0.x 已改名或未实现的旧名，其中 `transform_points` 在 3.0.0 里也挂在
`CoordinateTransformation` 上），不是库回归。

备份：`%TEMP%\gma_site_bak_20261221`（151 个文件）。回滚把它覆盖回 `docs/`、
`.vuepress/config/` 与 `code/*.py` 即可。

## 十七、xarray 双向桥

对比评估把「不返回 xarray」列为结构性缺口：dask、zarr、hvplot 这一层进不来的根因，
不是缺功能，而是数据模型不同。这一节只做桥，不动数据模型——`Dataset` 仍是唯一载体，
xarray 只在进出时出现。

xarray 不列入必需依赖：`import gma` 之后 `sys.modules` 里没有 `xarray`，两个入口都在
函数体内惰性导入，缺失时抛 `GMAError` 并提示 `pip install xarray`。

入口命名跟库的动词分工走：输入侧只有 `open_*`（文件）与 `read_*`（内存对象）两类，
`read_dataframe` 是同构先例，因此取 `read_xarray`；全库 83 个 `open_`/`read_`/`to_`
前缀入口中没有 `from_` 先例，最初的 `from_xarray` 已改名。

| 项目 | 内容 |
| --- | --- |
| 新增模块 | `_algos/geo/xrio.py`（330 行），导出与导入的全部逻辑都在这里 |
| 新入口 | `Dataset.to_xarray(bands, mask, band_dim, y_dim, x_dim)`、`gio.read_xarray(obj, variable, crs, geo_transform, nodata, x_dim, y_dim)` |
| 转发层 | 两个入口都只做参数转交，不复制逻辑；`gio.py` 新增 `from ._algos.geo import xrio as _xr` |
| 站点 | 新增 `gio/read_xarray.md`，`gio/Dataset.md` 增 `to_xarray`（插在 `to_file` 与 `write_array` 之间），`sidebar.js` 加 1 行 |

导出的形状与坐标：

| 项 | 规则 |
| --- | --- |
| 变量 | 固定一个，名 `data` |
| 维度 | 单波段 `(y, x)`；多波段 `(band, y, x)`，波段坐标为 1..n |
| 坐标 | 像元中心，由 `geo_transform` 推：`x = xmin + (i + 0.5) * xres`、`y = ymax + (j + 0.5) * yres` |
| 属性 | `nodata`、`transform`（6 元组）、`crs_wkt`、`driver` |
| `mask` | 打开后按 `nodata` 置 `NaN` 并升到 `float64`，默认关，值原样输出 |

导入的推断顺序：

| 项 | 规则 |
| --- | --- |
| 变量 | `DataArray` 直用；`Dataset` 须唯一数据变量（跳过 `spatial_ref`），否则要求 `variable` |
| 维度 | `x` 依次试 `x`/`lon`/`longitude`/`long`，退到最后维；`y` 试 `y`/`lat`/`latitude`，退到 `x` 前一维；剩下那维即波段维 |
| 变换 | 由坐标差推 `(x0 - xres/2, xres, 0, y0 - yres/2, 0, yres)`，要求等间距、x 递增、y 递减 |
| 坐标系 | 依次取 `crs_wkt`、`spatial_ref`、`crs`、`wkt`、`epsg` |
| nodata | 依次取 `nodata`、`_FillValue`、`missing_value`；都没有而值里有 `NaN` 则用 `NaN` |
| 类型 | 布尔转 `Byte`，其余按数组类型交 `Dataset` 归一 |

几处明确的取舍：

- 旋转仿射（`xrot` / `yrot` 非零）无法由一维坐标表示，导出只把 6 个系数留在 `transform`
  属性里，坐标按对角项算；导入不接受旋转。
- 不创建 `spatial_ref` 变量。它会让 `read_xarray` 面对两个变量，收益只是一个与
  rioxarray 同名的坐标；WKT 放属性已够 `rio.write_crs(ds.attrs['crs_wkt'])` 使用。
- 不带 `encoding`、不惰性、不分块。全量读进内存，大栅格按窗口自己切。
- 除上表四项，其余属性不带走，避免把绘图参数写成地理元数据。

验证：

| 项目 | 结果 |
| --- | --- |
| `_xrio_check.py` | 49 项全过，含单/多波段往返、维度推断、`lat`/`lon`、`variable` 选择、属性推断、4 维/非等间距/y 递增/非 xarray 四类错误路径、布尔与整型、无变换数据集 |
| `_xrio_optional.py` | `import gma` 后 `xarray` 不在 `sys.modules`；屏蔽 `xarray` 导入后调用得到 `GMAError` 与安装提示 |
| 回归 | `_api_probe.py` 237/237、`_p0_verify.py` 12/12、`_p1_verify.py` 9/9、`_opt_verify.py` 27/27 |
| 站点 | `gio/*.md` 129 块全过，其中新增 3 块 |

---

## 十八、分块迭代器的私有化收口

`_iter_array_` 原先是半成品：默认块 `(None, 256, 256)` 与 `algebraic` 的 2048 不一致、
`for _, ar in` 把块索引丢掉、全库无调用点。这轮把它收成「能直接用」的私有设施，
不新增对外 API——私有能被调用就够了，不加对外面。

### 18.1 改动

| 位置 | 改动 |
| --- | --- |
| `_group_table_` | 默认块 `(None, 256, 256)` → `(None, 2048, 2048)`，与 `algebraic` 对齐；拆掉写死 `(0, 0, 0)` 的 overlap 残骸与注释掉的两行，`get_group` 随之少一个形参 |
| `_iter_blocks_` | 新增 `mask_nodata = False`，透传给 `to_numpy`，掩膜在 GDAL 读时一次完成，不再额外复制 |
| `_iter_array_` | 新增 `mask_nodata = False`、`with_window = False`；`with_window` 为真时产出 `(window, ar)` |

### 18.2 契约

```python
# 只要数组（默认，与旧契约一致）
for ar in ds._iter_array_(block = (None, 2048, 2048), sel_bands = None):
    ...

# 要窗口：对齐另一个同网格数据源、或按窗口写回
for (row_off, column_off, rows, columns), ar in ds._iter_array_(
        (None, 2048, 2048), None, True, True):
    other = ds2.to_numpy(row_off, column_off, rows, columns)
```

- `ar` 恒为 3 维 `(bands, rows, columns)`；单波段也是 3 维。
- `window` 里是**实际**行列数，末块在边界处会小于请求尺寸（`to_numpy` 自裁）。
- 块之间不重叠，窗口序为 band → row → column 的行优先。

### 18.3 明确不做

- **不公开**。不加 `iter_blocks` 之类的对外入口，站点的公开文档里也不提 `_iter_array_`。
- **不做 overlap**。真要 halo 就得引入补边与裁边两套语义，且对 `algebraic`（映射型）是错的——
  相邻块会重复写同一区域。卷积类算子当前用整块 + `scipy.ndimage` 即可。
- **不加 `reduce` / `histogram` 入口**。归约一行 `for ar in ...: total += np.nansum(ar)` 就够，
  做成 API 等于每加一个指标都要动库。
- **不给 `algebraic` 加 `others` 多源参数**。双源运算靠 `with_window` 取窗口后自己读第二个源，
  不为它扩对外签名。

### 18.4 验证

| 项目 | 结果 |
| --- | --- |
| `_block_iter_check.py` | 33 项全过：`dem` 4×3 块拼回与 `to_numpy` 全等、末块 21×26、窗口互不重叠、`to_numpy(*window)` 与块逐值相等、`block=None`/超尺寸/1×1（14400 块）三类边界、`ms` 8 波段 band 维分块与 `sel_bands=[1,3,5]` 末块退化为 1 波段、`-9999` 掩膜位置与 `to_numpy(mask_nodata=True)` 一致、默认产出仍是 `ndarray`（旧契约未破）、`algebraic` 与整读算子逐值相等且掩膜写回不污染 |
| 回归 | `_api_probe.py` 237/237、`_p0_verify.py` 12/12、`_p1_verify.py` 9/9、`_opt_verify.py` 27/27、`_xrio_check.py` 49/49 |
| 站点 | `gio/*.md` 129 块全过（未改站点） |
| 风格 | 新增段无超 88 列，私有 doc 中文单行 |

---

## 十九、气象热力学诊断量（thermo）

> 本节所述能力已于第二十三节撤下公开接口，gma.climet.thermo 不再存在。

对比评估里 P2 的第一项是「补 5–8 个高频气象诊断量」，点名位温、露点、湿球温度、LCL、
CAPE/CIN，口径是「只覆盖做干旱与地表通量时常被顺手调用的那几个」。这轮落了 7 个，
新增子模块 `gma.climet.thermo`。

### 19.1 落地清单

| 函数 | 公式 | 来源 | 输入 | 输出 |
| --- | --- | --- | --- | --- |
| `SaturationVaporPressure` | $e^{\circ}=0.6108\exp\!\big(\tfrac{17.27T}{T+237.3}\big)$ | FAO-56 Eq.11 | `tem` ℃ | kPa |
| `VaporPressure` | $e_a=\tfrac{RH}{100}e^{\circ}(T)$ | FAO-56 Eq.17 | `tem`, `rhu` | kPa |
| `DewPoint` | $T_d=\tfrac{237.3\ln(e_a/0.6108)}{17.27-\ln(e_a/0.6108)}$ | Tetens 反解 | `tem`, `rhu` | ℃ |
| `RelativeHumidity` | $RH=100\tfrac{e^{\circ}(T_d)}{e^{\circ}(T)}$ | Tetens | `tem`, `dpt` | % |
| `WetBulbTemperature` | $e^{\circ}(T_w)-e_a=\gamma(T-T_w)$ | Stull 2011 初值 + 牛顿 | `tem`, `rhu`, `prs` | ℃ |
| `PotentialTemperature` | $\theta=(T+273.15)(1000/P)^{0.2854}$ | Poisson | `tem`, `prs` | K |
| `LCL` | Bolton 1980 两式 | Bolton 1980 | `tem`, `dpt`, `prs` | (℃, hPa) |

补饱和与实际水汽压、相对湿度这三个，是因为露点离不开水汽压，而 `RelativeHumidity` 与
`DewPoint` 在同一式上互逆，三者一起才闭环。**CAPE/CIN 不做**：它要一条温度露点随高度的廓线，
与库的「栅格 / 等间隔时间序列」数据模型不同构；且它服务于深对流诊断，不属于 P2 自己划定的
干旱与地表通量场景。宁可少两个，也不塞一个用不上的入口。

### 19.2 与 ET0 的关系

`_algos/climet/et0.py` 里已有私有的 `_saturation_vapor_pressure_`（0.6108 的 Tetens 式、
kPa），`thermo` 用同式同单位，**不引入第二套水汽压口径**。两处实现各自独立，没有互相 import，
因为作者口径是不为消重去动既有结构（见第十四节）；数值一致性由验收用例保证。

### 19.3 契约

- **广播**：多要素输入用 `np.broadcast_arrays`，标量对数组、同形数组都成立，形状不兼容交给
  numpy 报错。没有沿用 `to_num_arrays_with_same_shape`，因为诊断量的本质是逐点标量函数，
  严格同形会挡住 `DewPoint(tem_array, 50)` 这种最常见写法。
- **标量进标量出**：全部输入为标量时返回 Python `float`，否则返回 `ndarray`。
  修这条是因为 `_saturation_vapor_pressure_` 单输入返回 0 维数组、双输入返回 `(1,)` 数组，
  同一模块里两种行为不能共存。
- **气压默认**：`prs=None` 取 1013.25 hPa；标量气压按温湿的形状广播，站点气压与温度序列
  长度不同也能直接算。
- **`LCL` 返回元组**：温度（℃）与气压（hPa）。高度不返回——Bolton 给的是温压，高度得再积分，
  避免用 $125(T-T_d)$ 的经验式冒充严格解。

### 19.4 湿球温度为何不是纯 Stull

第一版直接返回 Stull 2011 的拟合式。交叉验证发现：20℃/50% 时拟合值 13.699℃、精确解
13.873℃，差 0.18℃；−15℃/30% 端点差到 1.10℃。拟合式本身在低温低湿端失准，而这正是
干旱区夜间常见工况，1℃ 的湿球误差会传进湿度相关量。

改为 **Stull 作初值 + 6 步牛顿迭代**求解 $e^{\circ}(T_w)-e_a=\gamma(T-T_w)$，得到的是
精确解而不是拟合值：与自建的牛顿基准解偏差 0.00e+00，与 MetPy 的迭代解差 0.375℃（来自
es 公式不同）。代价是每块多做 6 次 `exp`，对栅格是毫秒级。

### 19.5 验证

| 项目 | 结果 |
| --- | --- |
| 解析基准 | 9 项，偏差 1e-5~1e-3 量级：es(20℃)=2.3383 kPa、ea(20/50)=1.1691、Td=9.2696℃、Tw=13.8726℃、θ=292.0508 K、LCL=(6.9049℃, 863.33 hPa) |
| 互逆与物理约束 | 6 项：`RelativeHumidity(tem, DewPoint(tem, rhu))` 还原偏差 4.3e-14 %、rhu=100 时 Td=T、Tw≤T、Tw≥Td、Tw 与 Td 对 rhu 单调、rhu=0 给 nan |
| 形状与标量契约 | 7 项：标量入 `float`、`LCL` 标量返回 float 对、数组入 ndarray、气压广播、数组气压、LCL 默认气压、形状冲突报错 |
| 多维输入 | 2 项：3 维保形、3 维气压广播 |
| MetPy 交叉 | 8 项：es 相对偏差 0.42%（Tetens vs Bolton）、Td 0.123℃、RH 0.298%、Tw 0.375℃、θ 5.1e-3 K、LCL 气压 0.11%、LCL 温度 0.018℃ |
| 回归 | `_api_probe.py` 237、`_p0_verify.py` 12、`_p1_verify.py` 9、`_opt_verify.py` 27、`_xrio_check.py` 49、`_block_iter_check.py` 33 |
| 站点 | 新增 7 页示例全过，`climet/README.md` 表格与示例同步 |

**跨公式残差不是实现错误**：MetPy 的 `saturation_vapor_pressure` 用 Bolton 1980 式，本库用
FAO-56 的 Tetens 式，两者系统差 0.42%，沿链放大到露点 0.12℃、湿球 0.375℃、LCL 气压 0.11%。
验收里因此对 MetPy 用相对或放宽的绝对判据，而对解析基准用严格判据。

踩坑一条记在案：写验收脚本时，先拿 `VaporPressure` 与 MetPy 的 `es(Td)` 对照，得到 1.40%
的相对偏差，看似有问题；实际是 Td 由本库 Tetens 反解后再代回 Bolton，二次引入公式差，
该口径本身不干净，已从用例中移除。另有一条：自建的湿球牛顿基准最初把 es（kPa）与
γ（hPa/℃）直接作差，算出 6.22℃ 的假偏差，统一到 hPa 后归零——**是测试脚本的错，不是库的错**。

---

## 二十、文档示例纳入 pytest

对比评估 P1 的第二条是「把 248 段示例变成回归测试」。原先只有一份跑在会话目录里的脚本
`_site_run_examples.py`，靠环境变量点页、手工看输出，既不在仓库里也不在 CI 里。这轮把它
重写成 `tests/test_docs_examples.py`。

### 20.1 做法

- 每个 `python` 块参数化为一个测试，`id` 形如 `climet/thermo/LCL.md#1`，失败即定位到页与块，
  `-k LCL` 可单跑一页。
- 块后紧跟的 `text` 块作为期望值；没有 `text` 块则只要求不抛异常。
- 每块在独立命名空间执行，`__name__` 为 `__main__`，`stdout` 重定向后比对。
- `import gma` 放在文件最前，早于 `matplotlib.use('Agg')`，与库的导入次序约束一致。
- 每块结束调 `pyplot.close('all')`（仅当 pyplot 已被示例导入），避免 300 多块累积 figure。
- 文档根由 `GMA_DOCS` 指定，默认取同级 checkout 的 `../gma/docs/UserGuide`；两者都不存在时
  整个模块 skip 而不是 fail——站点是独立仓库，只 checkout 代码库时不该红。

### 20.2 顺带发现：此前的「全站通过」是漏测

首次跑出 **329** 块，而旧脚本报的是 251 块。原因是旧脚本用
`glob.glob(DOCS/**/*.md)` 却**没开 `recursive=True`**，`**` 退化为「任意一级目录」，
只覆盖了 `docs/UserGuide/<dir>/*.md`：

| 覆盖率 | 块数 | 漏掉的目录 |
| --- | --- | --- |
| 旧脚本 `**/*.md` | 251 | 所有两层目录 |
| 新测试 `os.walk` | 329 | 无 |

78 块的缺口分布在 `climet/{astronomy,diagnosis,et0,index,thermo}`、`math/{correction,evaluation,kernel,prepro,smooth,stretch}`、`smc/{extraction,interp,query}`、`carto/inres`。这些块的输出与代码是一致的（补齐后一次全过），所以没有潜伏缺陷，但「251/251」这个数字此前不足以支撑「全站示例都跑过」的结论。

### 20.3 顺带修：一个一直红着的 smoke 用例

`tests/test_smoke.py::test_dataset_roundtrip` 用的是 `carto.Dataset`，而 3.0.x 把 `Dataset`
放在 `gma.gio` 下，`gma.carto` 只剩下 `inres` 与 `plot` 两个成员。用例因此报
`AttributeError: module 'gma.carto' has no attribute 'Dataset'`。改为 `gio.Dataset` 后通过，
顶部的 `carto` 导入一并去掉。

### 20.4 环境噪音与归属

跑测试时会打印一段 `Windows fatal exception: code 0xc0000139`，栈顶在
`pandas/compat/pyarrow.py`。排查结论：**本机 anaconda 的 `pyarrow` 自身损坏**，与 gma 无关。

- 干净进程 `import pyarrow` 即失败（`DLL load failed ... 找不到指定的模块`），不需要先 import gma；
- `gma/_lib` 的 53 个 DLL 与 `pyarrow` 的 10 个同名交集为空，不存在抢库；
- `import gma; import pandas` 正常，pandas 捕获 `ImportError` 后降级，`Layer.to_pandas` 照常返回
  DataFrame（实测 6 行）。

所以只在 `CONTRIBUTING.md` 里记一笔，并在需要干净输出时用 `-p no:faulthandler`，不去改库。

### 20.5 验证

| 项目 | 结果 |
| --- | --- |
| `pytest tests -q` | 336 passed（329 示例 + 7 smoke） |
| 耗时 | 10.6 s |
| 既有回归 | `_api_probe` 237、`_p0_verify` 12、`_p1_verify` 9、`_opt_verify` 27、`_xrio_check` 49、`_block_iter_check` 33、`_thermo_check` 33 |

### 20.6 顺带核实：P1 的另一条其实已经具备

对比评估 P1 的第二条是「样式层与绘制层解耦，让内置样式成为可替换的默认值而不是唯一路径」。
核实 3.0.x 的实际接口后，这一条**不需要再做**：

| 入口 | 签名 | 外部 ax |
| --- | --- | --- |
| `Dataset.plot` | `(ax=None, bands=None, **kwargs)` | 是 |
| `Layer.plot` | `(ax=None, style=None, **kwargs)` | 是 |
| `Geometry.plot` / `Feature.plot` | `(ax=None, **kwargs)` | 是 |
| `CRS.plot` | `(ax=None, **kwargs)` | 是 |
| `MapFrame` | `(ax=None, crs='WGS84', bounds=None, **kwargs)` | 是 |

- 传入的 `ax` 由 `carto.utils.init_axes` 统一校验，非 `Axes` 给 `ParameterError`，不会拖到 `imshow`
  才报错；返回的也是同一个 `ax`，不新建 figure。
- 色表优先取数据自带的 palette，随后 `base_pars.update(kwargs)`，所以 `cmap` / `vmin` / `vmax`
  都能在调用处覆盖。
- `inres.Composs` 与 `ScaleBar` 是类表，`MapFrame.add_appearance` 按名引用，新增一种外观只要加类，
  不改绘制代码。

实测（40×50 单波段、`cmap='viridis'`）：`out is ax` 为 True，figure 数 1→1，`ax.images[0]` 是
`AxesImage`。所以「内置样式」在 3.0.x 里是默认路径而非唯一路径，对比文档那条表述偏保守，
按原样重构只会重复已有能力。真要补，只剩把「自带 ax 复用」写成站点一页示例。

---

## 二十一、接口卫生盘点（P3）

P3 的原话是「一次性清理接口卫生：双名并存、命名笔误、模块位置迁移，集中到一个不兼容升版里
处理，并给出迁移脚本」。这轮只做盘点，不动代码——P3 的前提就是「集中到一个升版」，提前
改反而把成本摊到每次小版本。盘点结果写成 `api-hygiene.md`，配 `api_hygiene.py` 可复跑。

### 21.1 扫描口径

两条独立的线，互补：

- **运行时**：遍历 `gma.*` 的公开模块（最多三层，跳过 `_algos`/`_lib`/`_ffi`），把每个模块的
  公开类与函数按 `id()` 分组，组内多于一个名字即为「双名并存」。
- **静态**：AST 扫源码的模块级 `A = B` 赋值（区分「转发 `X = _mod.X`」与「换名」），再按整词
  匹配找笔误名，避免 `Ellipsis` 误报成 `Ellips`。

### 21.2 五类结果

| 类 | 项数 | 对外 | 能否兼容期内处理 |
| --- | --- | --- | --- |
| A 公开名拼写错误 | 2 | 是 | 否，只能进不兼容升版 |
| B 公开双名，旧名不提示 | 4 | 是 | 是，补 `DeprecationWarning` |
| C 参数级过渡，已合规 | 1 | 是 | 无需动作 |
| D 内部死别名 | 3 | 否 | 是，可直接删 |
| E 常量双名 | 124 | 是 | 否，属兼容层，保留 |

**运行时双名组为 0**。gma 没有 Cartopy 那种 `ax.coastlines` / `ax.add_feature` 的平行入口，
双名只出现在个别成员上，规模比预估小得多。

### 21.3 核心发现：`Deprecated` 只写在 docstring 里

B 类四项（`Dataset.stats`、`Band.get_statistics`、`Geometry.get_area`、`Geometry.get_length`）
的 docstring 都写着 `Deprecated alias of X.`，但实测**零运行时提示**：

```python
with warnings.catch_warnings(record = True) as caught:
    warnings.simplefilter('always')
    ds.stats          # caught 为空
```

「Deprecated」只对读源码的人可见。这比名字拼错更值得修：没有迁移信号，旧名会一直有人用，
删除时照样是破坏性变更，等于把成本推到最后。

反例是全库唯一合规的一处：`smc.interp.idw(..., search_radius=6)` 发
`DeprecationWarning`，`stacklevel = 4`。看起来偏大，实测却**正确穿过三层内部调用落回用户行**
（`_hygiene_probe.py` 第 17 行的调用处）。B 类照这个模板写即可。

### 21.4 死别名

`MapBoundary`（`_algos/geo/crs.py:76`）未对外导出，`gma.crs` 的公开名里没有它。它上面三个旧名：

| 旧名 | 声称的新名 | 新名是否存在 |
| --- | --- | --- |
| `targe_bounds` | `target_bounds` | **不存在** |
| `frame_in_targe` | `frame_in_target` | 存在 |
| `world_in_targe` | `world_in_target` | 存在 |

`targe_bounds` 的 docstring 说它是 `target_bounds` 的别名，而该类实际成员只有 `frame`、
`frame_in_crs`、`frame_in_target`、`world`、`world_in_crs`、`world_in_target`——抄的时候把
新名也一起写错了一位。因为类不对外，三个旧名可以直接删，不需要过渡期。

### 21.5 E 类不动的理由

`gma/const.py` 的 124 个别名（`FiDT_*` 约 54、`GeDT_*` 70）指向短名（`const.LINE`、
`const.FLOAT16`），是给 GDAL 常量加类型前缀时的兼容层，不是笔误。删掉只会打断所有写短名的
旧代码，收益仅是 `dir()` 短一点。处理方式是保留，在模块 doc 里注明短名是旧名。

### 21.6 交付与待定

`api-hygiene.md` 含五类的逐项清单、迁移脚本设计（`tokenize` 改写 + dry-run + 只在属性位置
替换 `get_area` 这类常见词）与三条待定口径；`api_hygiene.py` 可随时复跑，基线为：运行时别名
0、源码别名 124、deprecation 行 9、笔误 6 处文件命中。

---

## 二十二、接口卫生执行

第二十一节的盘点按确认口径落地。四条决定与落地结果：

| 类 | 决定 | 落地 |
| --- | --- | --- |
| A | `voronoj_diagram` 改名，`Ellips` 不改 | `Layer.voronoi_diagram`；`crs.Ellips` 原样 |
| B | 四个公开旧名直接删，不留过渡 | `Dataset.stats`、`Band.get_statistics`、`Geometry.get_area`、`Geometry.get_length` 消失 |
| D | `MapBoundary` 不导出，其下别名全删 | `targe_bounds`、`frame_in_targe`、`world_in_targe` 消失 |
| E | 124 个常量别名保留 | `const` 模块 doc 注明短名是旧名 |

### 22.1 `Ellips` 为什么不改

不是「已经写进文档不好改」，而是两个名字语义完全不同：`Ellips` 下全是参数
字典（`Ellips.WGS_84` 给 `semi_major` 与 `inv_flattening`），`Ellipsoid` 是实例类。
改成 `Ellipsoids` 后与 `Ellipsoid` 只差一个字母，反而更容易混；现在的 `Ellips` 拼写不完整，
但与实例类一眼可分。

### 22.2 `ST_VoronojDiagram` 不能跟着改

方法名改正时，`_algos/geo/layer.py` 里传给 `SimpleSQL` 的几何函数名仍是
`ST_VoronojDiagram`——那是 GEOS 的拼法，改了会直接调不到函数。已加注释说明 Python 侧方法名
与几何函数名不同源。实测改后仍可用：12 个 Polygon，`edges_only=True` 得 LineString。

### 22.3 纠正一处误判

第二十一节把 `targe_bounds` 判成「指向不存在名字的死别名」，理由是 `dir(MapBoundary)` 里没有
`target_bounds`。**这个判断是错的**：`target_bounds` 不在类上，而是 `__init__` 里赋值的实例
属性（`self.target_bounds = _gen_bous_(*bounds)`），`dir(class)` 看不到。实跑
`hasattr(MapBoundary(), 'target_bounds')` 为 True，三个旧名都是有效别名。

教训：查「某名字是否存在」要用实例，不能用 `dir(类)`；实例属性、`__getattr__` 与类属性在
`hasattr(cls, ...)` 上是三种不同结果。

### 22.4 为什么直接删而不是补警告

盘点的原始建议是给四个旧名补 `DeprecationWarning`。最终改为直接删，理由是补警告只是把破坏性
变更推迟一个版本，而 3.0.x 尚未定型；这四个别名从上线起就没发过警告，不存在「用户已被提示、
需要缓冲期」的情况。代价写进 CHANGELOG：用旧名的代码会直接 `AttributeError`。

### 22.5 验证

| 项目 | 结果 |
| --- | --- |
| 删除生效 | 7 个旧名 `hasattr` 全 False |
| 保留项 | `Dataset.statistics`、`Band.statistics`、`Geometry.calculate_area`、`MapBoundary().target_bounds`、`crs.Ellips` 全在 |
| `voronoi_diagram` | 12 个 Polygon / `edges_only=True` 得 LineString |
| `pytest tests -q` | 336 passed（329 示例 + 7 smoke） |
| `_api_probe.py` | 232 条全 OK（原 237，减去删除与改名的 5 个成员） |
| 其余回归 | `_p0` 12、`_p1` 9、`_opt` 27、`_xrio` 49、`_thermo` 33、`_block_iter` 33 |
| 扫描基线 | 运行时别名 0、源码别名 124、deprecation 行 2、待修笔误 4 项全为 0、`Ellips` 2 处（预期） |

`api_hygiene.py` 现在把 `Ellips` 归入 `accepted_typos`，与 `known_typos` 分开输出，这样基线
能区分「还没修」和「决定不修」。
## 二十三、撤下 thermo 公开接口

第二十三节的口径来自作者：**「对外接口先去掉，目前还不想有这个内容」**，落地方式选「只撤公开接口，
实现留私有」——不删算法，只让它在 `gma` 的命名空间里消失。

### 23.1 落地清单

| 位置 | 改动 |
| --- | --- |
| `gma/climet/__init__.py` | `from . import astronomy, diagnosis, et0, index`，去掉 `thermo` |
| `gma/climet/thermo.py` | 删除（228 行公开外壳，7 个入口） |
| `gma/_algos/climet/thermo.py` | 保留，docstring 注明「Public shell withdrawn, private only」 |
| 站点 `climet/thermo/` | 7 页 md 整体删除 |
| 站点 `.vuepress/config/sidebar.js` | 删掉 `thermo` 分组（13 行） |
| 站点 `climet/README.md` | 删 1 行子模块表 + 7 行接口表；「five submodules」改「four」 |
| `CONTRIBUTING.md` | 示例路径 `climet/thermo/LCL.md#1` 改 `climet/et0/Hargreaves.md#1`；块计数 329 → 325 |
| `CHANGELOG.md` | `Removed` 段补 1 条，列出模块与 7 个入口 |

### 23.2 为什么删外壳而不加兼容垫层

「撤下对外接口」与「保留一个 `__getattr__` 转发、只打警告」是两件事：后者仍然是一次公开承诺，
只是把移除时间往后推。既然目标是「目前不对外提供」，就把名字从 `dir(gma.climet)` 里拿掉，
让 `hasattr(climet, 'thermo')` 直接 False。破坏性是明确的，也不写进过渡期。

### 23.3 恢复路径

算法层完整保留在 `gma/_algos/climet/thermo.py`（135 行，未改逻辑）。要恢复公开接口，只需
从 git 取回外壳文件并放回 `climet/__init__.py` 的导入列表——这也是「实现留私有」的实际含义：
移除的是命名空间里的入口，不是能力本身。

### 23.4 验证

| 项目 | 结果 |
| --- | --- |
| 命名空间 | `hasattr(gma.climet, 'thermo')` = False；`dir` 只剩 `astronomy / diagnosis / et0 / index` |
| 文档示例 | 332 → **325** 段（7 页各 1 段） |
| `pytest tests -q` | **332 passed**（325 示例 + 7 smoke），13 s |
| 站点残留 | `docs` 全量 grep `thermo|湿球|WetBulb` 命中 0 |
| 包内残留 | `gma 3.0.x` 的 `.py` 里只剩 `_algos/climet/thermo.py` 与其自述注释 |

---

## 二十四、`to_xarray` 惰性分块（P0）

对比评估里 P0 的第三条是「让 `to_xarray()` 支持惰性分块」，当时的判语是「唯一不做就会被
结构性替代的口子」：xarray 生态的分块语义已经固定，缺了这一条，大栅格只能整块进内存，
用户会绕开 gma 直接用 rioxarray。本轮落地，口径是不让 dask 变成必需依赖。

### 24.1 落地清单

| 位置 | 改动 |
| --- | --- |
| `_algos/geo/xrio.py` | 新增 `_import_dask_()`、`_chunk_sizes_()`、`_WindowArray`、模块级 `_READ_LOCK` |
| `_algos/geo/xrio.py` | `to_xarray` 加 `chunks = None` 形参，docstring 补参数、Note 与惰性说明 |
| `_algos/geo/dataset.py` | `Dataset.to_xarray` 加 `chunks = None` 并透传，docstring 同步 |
| 站点 `gio/Dataset.md` | 签名补 `chunks`、补参数条、正文补惰性语义、新增 1 段示例 |
| 站点 `gio/read_xarray.md` | 注明接受惰性对象：块在转换时计算进内存，因为栅格数据集永远持有值 |
| `tests/test_smoke.py` | 新增 3 个用例：与即时结果全等、构造期 0 次读盘、非法 `chunks` 被拒 |
| `CONTRIBUTING.md` | 块计数 325 → 326 |
| `CHANGELOG.md` | `Unreleased/Added` 补 1 条 |

### 24.2 `chunks` 的四种写法

`_chunk_sizes_` 只做一件事：把用户给的写法统一成 dask 的 `chunks` 参数。

| 写法 | 含义 | 备注 |
| --- | --- | --- |
| `None` | 整块读进内存 | 默认，原路径不变，不 import dask |
| `int` | 每个维度同尺寸 | 超过维度长度时按维度长度收敛（`min`） |
| `tuple` / `list` | 按变量维度顺序逐维给尺寸 | 长度必须等于维数，否则 `ParameterError` |
| `dict` | 按维度名给尺寸，未给的维度整维不分块 | 最贴近「只切空间、不切波段」的用法 |
| `'auto'` | 原样交给 dask | 由 dask 自行按目标块大小选 |

非正值一律 `ParameterError('Chunk size must be positive, got X.')`，不做静默修正——传 0 的
调用几乎都是变量值算错了，静默改成 1 会让人以为是库的分块策略有问题。

### 24.3 惰性怎么接上 GDAL 的窗口读

`dask.array.from_array` 需要的只是一个支持 `shape` / `dtype` / `ndim` / `__getitem__` 的对象。
`_WindowArray` 就是这个鸭子类型，它不持有数据，只持有句柄、波段号、目标形状与是否掩膜：

| 环节 | 做法 |
| --- | --- |
| 建数组 | `dask_array.from_array(lazy, chunks = sizes)`，此刻 **0 次读盘** |
| 取块 | `__getitem__` 把 dask 传来的切片换算成 `row_off / column_off / row_size / col_size`，调 `ds.to_numpy(..., sel_bands = band_ids)` |
| 掩膜 | `mask = True` 时块内转 `float64` 并把 `nodata` 置 NaN，与即时路径逐值一致 |
| 空切片 | dask 探测 meta 时会请求长度 0 的切片，直接返回 `np.empty(正确 shape/dtype)`，不读文件 |
| 步长 | 只允许单位步长，其余抛 `ParameterError`——GDAL 没有跨行跨列隔点读的窗口语义 |
| 并发 | 块共享一个栅格句柄，句柄不支持并发读，故读操作包在模块级 `threading.Lock` 里，逐块串行；读之外的重采样、归约仍并行 |

不新增公开的迭代器：数组模型由 xarray/dask 承担，库里再开一个 `iter_blocks` 只会得到
第二套语义（这条与第二十二节「必须私有」的口径同源）。

### 24.4 一个真实的缺陷与修正

第二轮探针在第 6 项崩溃：`xds['data'].isel(band = 0).mean(dim = 'y')` 报
`TypeError: object of type 'int' has no len()`。

原因不在 gma 的公开接口，而在 dask 的取块方式：归约把某个维度压成单值后，dask 会用**整数
索引**请求该维（`band = 0` 而不是 `slice(0, 1)`），`self._band_ids[0]` 返回的是 `int`，
后续 `len(band_ids)` 自然失败。

修法是把索引先归一化，而不是在每个使用点加类型判断：

- 新增 `_as_slice_(key, length)`：切片原样返回、单值索引转成 `slice(i, i + 1)`（负数先按维度
  长度折算），同时返回「这个轴是否需要降维」。
- 读完之后按这些标志一次性 `np.squeeze(values, axis = axes)`，需要降维的轴被去掉，返回形状与
  dask 的预期对齐；`ndim == 2` 时先摘掉波段轴，标志表相应改为 `(drop_r, drop_c)`。

这样整数索引、负数索引、空切片、`isel` 子区四类请求走同一条路径，不再有针对性分支。

### 24.5 验证

| 项目 | 结果 |
| --- | --- |
| `_chunks_probe.py` | 20 / 21 通过（唯一 FAIL 是样本 `dem` / `lst` 只有 1 个波段，多波段路径当时未覆盖） |
| `_chunks_probe2.py` | 15 / 15 通过（自造 3 波段、`nodata = -9999`、120×120 的 tif） |
| 惰性 | 构造 0 次读盘；`isel` 一个空间块后 `compute` 只读 1 次 |
| 数值 | 惰性 `compute` 与即时读取 `np.array_equal(..., equal_nan = True)` 全等，掩膜 NaN 位置一致 |
| 分块形态 | `chunks = 64` 得 `((64, 56), (64, 56))`；`{'y': 40, 'x': 50}` 得 `((40, 40, 40), (50, 50, 20))`；`{'band': 1, 'y': 60, 'x': 60}` 波段维也分块 |
| 调度 | `threads` 与默认调度器结果一致 |
| 单波段 | `bands = 2` 得 2 维变量，dict 分块正确 |
| 拒绝 | `chunks = 0`、`-5`、三元组全部被拒，错误文本含 chunk/chunks |
| `pytest tests -q` | **336 passed**（326 示例 + 10 smoke），16 s |
| 站点 | 新增的 `chunks` 示例输出与文本块逐字一致 |

一处口径要说明：`chunks = 40` 作用在 3 波段的栅格上，波段维按 `min(40, 3)` 收敛成一块，
探针最初把期望写成 `(1, 1, 1)`，是期望写错而非实现错——`int` 的语义是「每维同尺寸」，
不是「把波段切成 1」。

### 24.6 依赖边界

`xarray` 与 `dask` 都只在调用点 import，且分两条路：`to_xarray` 无论如何都要 xarray，只有传了
`chunks` 才 import dask，缺失时抛 `error.GMAError('dask is not installed, run "pip install dask" ...')`。
即时路径的签名、返回值、dtype 与掩膜行为一字未改，老代码不受影响。`read_xarray` 接受惰性对象
（块在转换时算进内存），所以往返链路不需要额外说明「先 compute」。

---

## 二十五、比例尺内置样式（对照 ArcGIS Pro）

`carto.inres.ScaleBar` 原来只有一个成员 `Normal1`（三段刻度线），比例尺风格实际上只有一种。
本轮按 ArcGIS Pro 的比例尺样式族补了六个，共七个成员；设计稿（`scalebar-styles-design.html`）
先把接口事实核清、样式和参数定下来，再落代码。

### 25.1 做之前先核实的接口事实

| 事实 | 结论 |
| --- | --- |
| `ScaleBar` 名表成员是谁 | 只有 `Normal1 = ScaleBarNormal1` |
| 注册表怎么来 | `MAP_APPS` 由 `Composs` 与 `ScaleBar` 的成员自动派生（`{app.__name__: app}`），类名即注册名，新增成员不用手登记 |
| `build()` 必须返回什么 | 字典，值是 `clt.Collection` / `PlotText` / 它们的 list；`MapAppearance._build_` 按类型自动归组，`plot` 再按组套 `_def_geom_style` / `_def_text_style` 与 `coll_prop_{group}` / `text_prop_{group}` |
| 长度与间距从哪来 | `ScaleBarBase._get_par_in_mf_()` 返回 `(mcrs, mloc, mpads, mlength)`，`mlength = length * xsize * (1 - pads[-1])`，`mpads` 已按 `length` 缩放过 |
| 标签数值怎么算 | `SpatialMeasure([p0, p1], mcrs).distance(unit)` 得整条长度，乘分段比例后 `round` 再 `:g` |

**顺带查出一个缺陷**：`MapFrame.add_appearance(cls, **kwargs)` 内部写的是
`MapAppearance(map_app, self, loc, size)`，`**kwargs` 只转给了 `plot`，构造器一个参数也收不到。
所以 `mf.add_appearance(inres.ScaleBar.Normal1, unit = 'm')` 会被静默忽略（实测仍是 `km`），
只有传实例才生效。这条在本轮一并补上（见 25.4）。

### 25.2 七个成员

| 名表成员 | 类 | 几何 |
| --- | --- | --- |
| `Ticks` | `ScaleBarTicks` | 原 `Normal1`，底线上加主/次刻度线 |
| `Alternating` | `ScaleBarAlternating` | 分格色块黑白交替，首格再细分成小格 |
| `DoubleAlternating` | `ScaleBarDoubleAlternating` | 上下两行色块，下行与上行反相 |
| `Hollow` | `ScaleBarHollow` | 白底黑框空心块，只在主分割处分隔 |
| `Stepped` | `ScaleBarStepped` | 单条折线，顶边在满高与半高之间跳变 |
| `Division` | `ScaleBarDivision` | 单条底线 + 标记，首格用短标记细分 |
| `DoubleDivision` | `ScaleBarDoubleDivision` | 两条平行线，标记夹在中间 |

命名按用户裁定的口径：名表成员取类名去掉 `ScaleBar` 前缀，`Normal1` 一并改成 `Ticks`，
旧名直接删除、不做过渡别名——`Normal1` 与 `Ticks` 并存会让「名表成员名 = 类名去前缀」这条
规律出现例外，而这条规律正是 `MAP_APPS` 自动派生的前提。

### 25.3 共用参数与只属于某几个样式的参数

六个分段样式共用一套参数，`Ticks` 保留它原有的三个：

| 参数 | 默认 | 作用域 | 含义 |
| --- | --- | --- | --- |
| `unit` / `decimals` / `pad` / `length` | 七个成员 | `'km'` / `1` / `0.02` / `0.3` | 与原来一致 |
| `height` | `0.12`（`DoubleDivision` 为 `0.08`） | 全部 | 条高，按条长取比例；原来的 `scale_height` 改名而来 |
| `divisions` | `4` | 六个分段样式 | 主分割数 |
| `subdivisions` | `2`（`Hollow`、`Stepped`、`DoubleDivision` 为 `0`） | 同上 | 首格细分格数，`0` 表示不细分 |
| `colors` | `('black', 'white')` | 同上 | 两色，第一格用第一个 |
| `numbers` | `'divisions'` | 同上 | `'divisions'` / `'ends'` / `'none'` |
| `labels` | `'above'` | 同上 | `'above'` / `'below'`，同时决定文字的对齐基准 |
| `marks` | `{'division': 1.0, 'subdivision': 0.6}` | `Division`、`DoubleDivision` | 两类标记的高度，按条高取比例 |
| `midpoint` | `False` | `Division` | 是否在首格中线补一根短标记 |
| `step` | `0.5` | `Stepped` | 低格的高度，按条高取比例 |
| `spindle` / `minor_ticks` | `0.5` / `{'position': [0.25, 0.75], 'height': 0.08}` | `Ticks` | `minor_ticks` 里拼错的 `'hight'` 一并改成 `'height'` |

`colors`、`numbers`、`labels`、`divisions`、`subdivisions` 五个参数都在构造期校验，越界或
枚举外一律 `ParameterError`，错误文本用英文并回显收到的值。

### 25.4 内部结构：一个私有基类 + 只写几何的子类

```
ScaleBarBase
├── ScaleBarTicks              原 Normal1 改写，不参与分段
└── _SegmentBar                私有：校验 / 分段 / 数字 / 单位
    ├── ScaleBarAlternating
    ├── ScaleBarDoubleAlternating
    ├── ScaleBarHollow
    ├── ScaleBarStepped
    ├── ScaleBarDivision
    └── ScaleBarDoubleDivision
```

`_SegmentBar` 只做四件事，子类只负责几何：

| 方法 | 职责 |
| --- | --- |
| `_check_()` | 校验上面五个参数 |
| `_layout_()` | 取 `(mcrs, mloc, mpads, mlength, height)`，算出格子列表与要标数字的位置 |
| `_distance_()` / `_texts_()` | 整条长度；数字文本（按 `labels` 定符号）与单位文本 |
| `_cell_box_()` / `_mark_heights_()` | 一格的闭合矩形；每根标记该多高（主分割还是细分，按 1e-9 容差判定，不用浮点相等） |

分段规则只有一条：**首格按 `subdivisions` 等分，其余格不细分**。`subdivisions = 0` 时首格
退化为整格，与其余格一致。

`app_kwargs` 通道同时加在 `MapFrame.add_appearance` 与 `MapAppearance.__init__` 上，
合并顺序是 `{**app_kwargs, **kwargs}`（显式关键字优先），传入实例时两者都被忽略：

```python
mf.add_appearance(inres.ScaleBar.Alternating, loc = (0.66, 0.10), size = 0.30,
                  app_kwargs = {'divisions': 5, 'unit': 'km'})
```

### 25.5 渲染验收中修掉的两个缺陷

设计稿给的是手写 SVG，代码落地要过真实渲染。逐个样式出图后修了两处：

1. **色块画成了三角**：`PolyCollection` 的路径码写成 `[1, 2, 2, 79]` 配 4 个顶点，
   `CLOSEPOLY` 的顶点被忽略，实际只画了两条边就闭合，矩形退化成三角形（渲染图上是一片
   斜切的楔形）。改成 5 个顶点（首点重复）+ `[1, 2, 2, 2, 79]`。
2. **单位文本压住最后一个数字**：`DoubleDivision` 最初把单位抬到上线的同一水平，
   与右端居中的末位数字重叠；改回与其余样式一致的基线位置，并把它自己的 `height`
   默认值从 `0.045` 提到 `0.08`，两条线在常规尺寸下才分得开。
3. **空集合让整个外观画不出来**：站点示例用 `DoubleDivision` 时直接崩在
   `get_paths_bounds(coll._paths)` —— `TypeError: cannot unpack non-iterable NoneType`。
   根因不是示例写错，而是「没有标记的集合」也进了返回字典：`DoubleDivision` 默认
   `subdivisions = 0` 后 `minor` 一条路径都没有，`Hollow` 在 `divisions = 1` 时 `main`
   同样为空，`get_paths_bounds([])` 返回 `None`，边界计算随即解包失败。改法是不把空集合
   放进结果字典（`Ticks` 的 `minor`、`Hollow` 的 `main`、两个线状样式的 `minor` 都已加判断），
   并补一个用例锁住这条边界。

### 25.6 验证

| 项目 | 结果 |
| --- | --- |
| 构造 + `build()` | 七个成员全部返回 `label` / `unit` / 几何，几何路径数与分段数逐项核对 |
| 分段几何 | `Stepped` 顶点序列实测「高—低—高—低」；`DoubleAlternating` 每格上下两块，共 `2 × 格子数` 条路径 |
| 参数校验 | `divisions = 0`、`subdivisions = -1`、单色 `colors`、`numbers = 'x'`、`labels = 'x'` 全部 `ParameterError` |
| 空集合 | `Hollow(divisions = 1)` 无 `main`、`DoubleDivision()` 无 `minor`，两者都能正常出图 |
| `app_kwargs` | `MapAppearance(... app_kwargs = {'unit': 'm', 'divisions': 5})` 后 `_unit == 'm'`、`_divisions == 5` |
| 渲染 | 七个样式先各出一张 200 dpi 单图，再拼成一张对照图逐行看过，色块形状、标记高度、单位位置确认 |
| `pytest tests -q` | **342 passed**（336 → 342，新增 6 个 smoke 用例），12.7 s |
| 站点 | `carto/inres/ScaleBar.md` 重写为七成员 + 分组参数，示例与输出块一致；`MapFrame.md`、`LayoutPatterns.md`、`carto/README.md` 的旧名同步 |

### 25.7 不做项

| 项 | 原因 |
| --- | --- |
| fitting strategy（自动调分段值凑整宽度） | 与 `length` 的语义冲突：一个是「占图框比例」，一个是「凑成整数公里」，同时存在会有两种尺寸来源 |
| 双单位（英里 + 公里并排） | 需要再造一套「第二单位」参数，`unit` 的语义会分叉；真要双单位，用两个比例尺并排即可 |
| 按页面物理单位定宽（cm/inch） | `MapAppearance` 的尺寸体系是「占图框宽度比例」，引入物理单位要改整条链路 |
| 旋转 / 斜放 | `_set_poly_in_sub_axes_` 用轴对齐的子图承载要素，旋转要换成变换矩阵，收益不足 |

## 二十六、指北针改名与外观构建标准化

上一节把比例尺补到七个成员时，指北针仍是 `CompassNormal1/2/3` + `Composs.Normal1/2/3`，
而「名表成员名 = 类名去前缀」这条规律只在比例尺一侧成立。本节把命名统一，并把「自建外观」
从「读源码猜」变成一个有文档的契约。

### 26.1 三个指北针改名

| 原名表成员 | 原类 | 新名表成员 | 新类 | 形态 |
| --- | --- | --- | --- | --- |
| `Normal1` | `CompassNormal1` | `Arrow` | `CompassArrow` | 黑白两半的经典指北箭头 + 'N' |
| `Normal2` | `CompassNormal2` | `Star` | `CompassStar` | 四角星，每角半黑半白 + 'N' |
| `Normal3` | `CompassNormal3` | `Rose` | `CompassRose` | 八角罗盘玫瑰 + N/W/S/E |

定名依据是先渲染三张实图再取名（`compass_Normal1/2/3.png`），按形状而不是序号命名；
旧名按要求直接删除、不留过渡别名。`MapFrame.add_appearance` 的默认值同步为
`'CompassArrow'`，`MAP_APPS` 里 `CompassNormal*` 三个键随之消失。

### 26.2 抽公共基类：`MapAppearanceBase`

原先是 `ScaleBarBase` 与 `CompassBase` 各写一份「占地比例 → 图框坐标」的换算，两份几乎逐行
相同，只有下标差一位。现在抽到公开基类，契约只有四件：

| 成员 | 默认 | 说明 |
| --- | --- | --- |
| `mtype` | `'custom'` | 外观种类，`str()` 与 `MapFrame._map_appearances` 的键都用它 |
| `_def_geom_style` | `{}` | 组名 → `Collection` 关键字 |
| `_def_text_style` | `{}` | 组名 → 文本关键字 |
| `build()` | 抛 `NotImplementedError` | 返回组名 → 要素，或直接返回一个要素（视作 `'base'` 组） |

另有 `_frame_span_(pad = 0.1)`：把 `_size` 换算成 `(crs, (x, y), pads, length)`，取代原来的
私有方法 `_get_par_in_mf_()`。顺带修掉一处不一致——无图框分支原先用 `mpads[1]`，有图框分支用
`pads[-1]`，`IterList` 取模下标让单值 `pad` 时两者恰好相等，掩盖了这个错位；现在统一用
`pads[-1]`。

`CompassBase` 与 `ScaleBarBase` 改为继承它：前者只补 `texts` / `poly_size` / `pad` 与
`_get_text_patch_`，后者只补 `unit` / `pad` / `length`、`_distance_` 与文本样式并表。

### 26.3 `register_appearance` 与公开模块

注册表 `MAP_APPS` 原来只由 `Composs`、`ScaleBar` 两个名表自动派生，外部类无从进入。
新增：

```python
appearance.register_appearance(*classes, overwrite = False) -> tuple of str
```

规则三条：类名即注册名（与内置一致）；没有 `build` 的类拒绝；名字已被别的类占住时默认抛
`ParameterError`，`overwrite = True` 才允许顶替——否则手滑的类名会静默顶掉一个内置样式。

同时新建公开模块 `gma.carto.appearance`，导出 `MapAppearanceBase` / `CompassBase` /
`ScaleBarBase` / `MapAppearance` / `MAP_APPS` / `register_appearance` 与绘图底座
`LineCollection` / `PolyCollection` / `PlotText`。自建外观要的东西一次给全，不必再从
`gma._algos.carto` 里挖。

### 26.4 两处参数对齐

1. **`ScaleBarBase` 的 `size` 改名 `length`**。原来它把「条长占图框比例」放在 `size` 位置，
   而 `size` 在指北针一侧是「字号」，`app_kwargs = {'size': 7}` 传给比例尺会直接死在
   `TypeError: got multiple values for argument 'size'`（位置参数与关键字撞车）。改名后两个
   家族的 `size` 都指字号。
2. **比例尺也读 `TextStyles` 关键字**。原先只有指北针把剩余关键字交给 `TextStyles`，比例尺
   静默丢弃，站点却写着「passed to TextStyles」。现在 `ScaleBarBase` 建 `TextStyles` 并把
   `fontproperties` / `color` 并进两个默认文本组（`_text_styles_()`），与指北针一套口径。

### 26.5 接口文档

新增站点页 `carto/Appearance`（侧边栏单独一组 `appearance`），把契约写成可执行的：

| 节 | 内容 |
| --- | --- |
| `MapAppearanceBase` | 四个契约成员 + `map_frame` / `loc` 两个可选参数 + `_frame_span_` 的返回结构 |
| `build` | 返回字典或裸要素；只能用 gma 的 `PolyCollection` / `LineCollection`（它们带 `_paths`）；空组不要放进返回字典；闭合路径要重复首点 + `[1, 2, 2, 2, 79]` |
| `Style tables` | 两张表的键是 `build` 的组名，值是对应的 matplotlib 关键字；`plot(coll_prop_* / text_prop_*)` 可按次覆盖 |
| `register_appearance` | 三参数与三条规则 |
| 两个完整示例 | 自建指北针 `CompassCross`（只写 `build`）、自建比例尺 `ScaleBarBracket`（继承 `ScaleBarBase`，复用 `_frame_span_` 与 `_distance_`） |

文档里的 ```python 块会被 `tests/test_docs_examples.py` 真跑，两段示例都带 ```text 输出块，
等于给这份接口文档配了两条回归用例。

### 26.6 验证

| 项目 | 结果 |
| --- | --- |
| 改名 | `MAP_APPS` 中只余 `CompassArrow` / `CompassStar` / `CompassRose`；`Composs` 不再有 `Normal1/2/3` |
| 渲染 | 三个指北针改名前后各出一张 250 dpi 图比对，形态未变（`compass_names.png`） |
| 三成员 `build()` | 路径数 3 / 3 / 6（1 或 4 条文字路径 + 2 条图形路径），`facecolors` 长度与路径数一致 |
| `register_appearance` | 自建类注册后可被 `add_appearance('CompassTick')` 找到；无 `build`、非类、重名（无 `overwrite`）三种情况全部 `ParameterError` |
| `ScaleBarBase` 文本 | `_def_text_style` 两个组都含 `fontproperties` / `color`，`app_kwargs = {'size': 7}` 生效 |
| `pytest tests -q` | **349 passed**（342 → 349：5 个新 smoke + 2 段文档示例），14.7 s |
| 站点 | 新页 `Appearance.md`；`Composs.md` 重写；`MapFrame.md`、`LayoutPatterns.md`、`carto/README.md` 旧名同步；`sidebar.js` 加 `appearance` 组 |

### 26.7 不做项

| 项 | 原因 |
| --- | --- |
| 把指北针的字母改成 `PlotText` | 字母现在烘成路径，随图形一起缩放，尺寸体系才自洽；改成注释文本会随外观尺寸失配 |
| 给外观基类加旋转 / 斜放 | `_set_poly_in_sub_axes_` 用轴对齐子图承载要素，旋转要换变换矩阵，收益不足 |
| 预置一个 `MapLegend` 外观 | 图例要跟图层栈联动，属于另一条链路，不塞进外观契约 |

## 二十七、指北针扩充到八种样式

### 27.1 落地顺序（用户要求）

这一轮按「**先改安装版，再同步回仓库**」的顺序做，与前一节相反：

| 步 | 动作 |
| --- | --- |
| 1 | 直接改 `C:\...\Lib\site-packages\gma\_algos\carto\appearance.py`，安装版就是运行现场 |
| 2 | 用安装版渲染八个指北针（`compass_render8.py` → `compass_all8.png`）确认形态 |
| 3 | `Copy-Item` 回 `gma 3.0.x\gma\_algos\carto\appearance.py`，仓库侧只做测试与文档 |

先前的做法是改仓库再拷进安装版，用户明确纠正了这个方向，后续都按本轮顺序走。

### 27.2 五个新类

新增类都只覆写 `_get_style_points_()` 与 `build()`，几何常量全部由文本外框推出，与三个老类同源：

| 类 | 调用点数 | 关键构造 |
| --- | --- | --- |
| `CompassCross` | 5（1 文字 + 4 臂） | 四个黑色箭头**离开中心**留白，形成十字准星；每臂只是一条四点闭合三角，没有共用边，中心的白十字由留白自然形成 |
| `CompassNeedle` | 4 | 上下三角共用腰线 + 横杆矩形，横向宽度取 `xsize * 0.34` |
| `CompassBullseye` | 4 | 两个 `mpath.Path.circle` 取 `vertices` / `codes` 后交给 `build_paths`，逐路径 `facecolors = none` + `edgecolors = black` |
| `CompassDial` | 3 + 12 | `{'base': 圆环 + 箭头, 'mark': 刻线}`；两组共用一次 `build_paths`（见 27.3） |
| `CompassChevron` | 2 | 单条七点闭合路径：尖点 → 右端 → 缺口右 → 缺口顶 → 缺口左 → 左端 → 尖点 |

`Composs` 名表补 `Bullseye` / `Chevron` / `Cross` / `Dial` / `Needle`，成员按字母排，base docstring
把 `texts`、`poly_size`、`pad` 之外新增的 `rings`（Bullseye）、`ticks` / `tick_size`（Dial）写进「Optional」。

### 27.3 两组要素必须一次归零

`build_paths` 末尾会把整组路径平移到原点。`CompassDial` 若把 `base` 与 `mark` 分成两次
`build_paths` 调用，两组的平移量不同，刻线就会相对圆环错位。做法是把圆环、箭头、12 条刻线
的顶点与编码拼进同一次调用，再按下标切分：

```python
verts = [rim.vertices, arrow] + [tick.vertices for tick in ticks]
codes = [rim.codes, np.array([1, 2, 2, 79])] + [tick.codes for tick in ticks]
paths = build_paths(t_paths, verts, codes)
base._paths, mark._paths = paths[:n_base], paths[n_base:]
```

刻线粗细不做逐路径设置：`LineCollection.set(linewidths = [1.8, 1.0])` 与路径数不匹配会报错，
所以主次刻线用**长度**区分（主刻度 `* 1.35`），线宽统一 1.2。

### 27.4 撞名与文档

站点 `carto/Appearance` 的自建示例原本叫 `CompassCross`，与本轮内置类同名，
`register_appearance` 直接 `ParameterError`（`test_docs_examples` 第一个用例就红）。
示例类改用 `CompassCrosshair`，示例本身不动——这也顺带证明了重名保护按预期工作。

### 27.5 验证

| 项目 | 结果 |
| --- | --- |
| 渲染 | 八个类同图 2×4 排布（`compass_all8.png`），形态与设计页一致 |
| `build()` 路径数 | Arrow 3 / Star 3 / Rose 6 / Cross 5 / Needle 4 / Bullseye 4 / Dial 3+12 / Chevron 2 |
| 样式表长度 | 除单色样式（Chevron）外，`facecolors` 长度与路径数一致，测试里逐类断言 |
| `ticks` 校验 | `ticks = 10` 抛 `ParameterError`；`ticks = 16` 产出 16 条刻线 |
| `pytest tests -q` | **351 passed**（349 → 351：改 2 个用例、新增 2 个用例），14.5 s |
| 站点 | `Composs.md` 三成员扩到八成员，补 `rings` / `ticks` / `tick_size`，示例改用 `Dial(ticks = 16)` |

### 27.6 设计页

`app_17mdz2tnpu0` 从静态设计稿升级为「样式实验室」：页面内嵌 JS 几何引擎（`measure` / `poly` /
`line` / `circ` / `text` 图元，`COMPASS` 与 `BAR` 两套 builder，包围盒自适应 + 每卡导出 PNG），
八个指北针与七个比例尺全部实时绘制，缩放、字号、`poly_size`、`pad`、`divisions` 等参数可即时调。
几何照 `appearance.py` 的常量逐条移植，页面与代码同源。

### 27.7 站点页归属迁移

指北针与比例尺的成员目录页原先挂在 `carto/inres/` 下，与 `MarkerPath`、`WorldLayer`、
`WorldDataset` 这类内置资源并列，找外观的人不会去那里翻。本轮只改归属、不改内容：两页连同
`Appearance` 契约页一起移入 `carto/appearance/`，`inres` 只留真正的资源类。

| 项目 | 结果 |
| --- | --- |
| 新位置 | `carto/appearance/Appearance.md`、`Composs.md`、`ScaleBar.md`（`git mv`，内容除链接外未动） |
| 侧边栏 | `appearance` 组收入三页，`inres` 组只留 `MarkerPath` / `WorldLayer` / `WorldDataset` |
| 链接 | `README.md` 正文与表格、`Appearance.md` 的 Related 段改到新路径，`Composs.md` 的 `./Appearance.md` 因同目录仍有效 |
| 顺带修正 | `Appearance.md` 的 “the three built-in compasses” 改为 “the eight”，`README.md` 表格的成员清单补齐八个 |
| 验证 | `pytest tests -q` **351 passed**（`test_docs_examples` 按 `GMA_DOCS` 递归扫描，换路径不影响用例收集） |
| 站点提交 | `4d5b07bb9` |

### 27.8 方位文字居中修正与站点成员图

渲染八个指北针时发现 `Cross`、`Needle`、`Chevron` 的方位文字偏右半个字宽：`CompassBase`
把 `TextPath` 直接放在原点，而各图形的竖直轴线就是 `x = 0`，于是字形左边缘压在轴上。
`Arrow`、`Star`、`Rose`、`Bullseye`、`Dial` 用 `corner[0] = (t_xmin + t_xmax) / 2`
反推轴线，所以看不出问题。

| 项目 | 结果 |
| --- | --- |
| 修正位置 | `CompassBase._get_text_patch_`：字形按自身包围盒横向平移到原点居中，一处改动管住全部成员 |
| 影响面 | `Arrow`/`Star`/`Rose`/`Bullseye`/`Dial` 输出逐字节不变（其几何本就以 `corner[0]` 为轴）；另三个类的轴线与字形同时归位 |
| 新增用例 | `test_compass_text_centred`：除 `Rose`（四方文字撑开包围盒）外，文字包围盒中心与整体包围盒中心一致 |
| 站点成员图 | `.vuepress/_make_carto_images.py` 逐路径还原真实输出，出八张 `public/img/carto/compass_<member>.png` |
| 站点页 | `carto/appearance/Composs.md` 的 Members 段由「成员名 + 类名」清单改成图 + 说明两列表格 |
| 验证 | `pytest tests -q` **352 passed**（351 → 352） |

### 27.9 比例尺成员图

`ScaleBar` 那页的 Members 段与指北针同病：只列 `ScaleBarTicks` 这类类名，看不出形态。照
27.8 的做法补七张图，渲染器与指北针共用 `.vuepress/_make_carto_images.py`。

| 项目 | 结果 |
| --- | --- |
| 渲染前提 | `_mf is None` 时 `_frame_span_` 退回 WGS84 与 `loc`、`_size`，无需真实地图框即可出图 |
| 两个坑 | 分段类的填充色烘在集合里（`fill.set_facecolor`），不在 `_def_geom_style`，取色要以集合为准、样式表只补边线与线宽；单位与数字在图形之外，得按文本包围盒撑开数据边界，否则 `km` 被裁 |
| 输出 | `public/img/carto/scalebar_<member>.png` 七张 |
| 站点页 | `carto/appearance/ScaleBar.md` 的 Members 段改为图 + 说明两列表格 |
| 验证 | `pytest tests -q` **352 passed**；`npm run build` 的初始化阶段通过，两个新页的 `<img>` 在 `.temp` 产物里解析正确 |

### 27.10 参数文档从名表迁到具体类

用户指出名表页上的 `Optional (Bullseye)` 这类段落读起来像「通用帮助」，要的是每个类自己
带参数。于是把参数说明从 `Composs` / `ScaleBar` 两个名表挪到 15 个具体外观类上。

| 项目 | 结果 |
| --- | --- |
| 基类 | `CompassBase` / `ScaleBarBase` 的 docstring 改为英文并列出三个公共参数（`texts`/`poly_size`/`pad` 与 `unit`/`decimals`/`pad`/`length`） |
| 成员类 | 8 个指北针、7 个比例尺各自带 Parameters：无自有参数的类注明「see CompassBase / ScaleBarBase」，有自有参数的（`Bullseye` 的 `rings`、`Dial` 的 `ticks`/`tick_size`、六个分段条的 `decimals`/`height`/`divisions`/`subdivisions`/`colors`/`numbers`/`labels` 等）逐一说明 |
| 名表 | 两个名表 docstring 只留 Members 与「Each member documents its own parameters, and XxxBase holds the three shared by all of them」 |
| 站点新增 | `.vuepress/_gen_carto_appearance_pages.py` 生成 15 个类页，每页含该成员的默认参数渲染图、参数表、最短示例（示例代码真实执行、输出块逐字填入） |
| 站点改写 | `Composs.md` / `ScaleBar.md` 改成链接目录：成员图链到类页，删掉全部 `Optional (...)` 参数段，图注改为「参数在各自页面上」 |
| 侧边栏 | `appearance` 组保留三页，新增 `compass`（8 页）与 `scale bar`（7 页）两组 |
| 验证 | `pytest tests -q` **367 passed**（352 → 367，`test_docs_examples` 新增 15 个示例块）；`.temp/internal/routes.js` 出现 16 条新路由，类页的 `<img>`、参数段与目录回链解析正确 |

### 27.11 参数改为每类自带完整清单

27.10 把三项公共参数挂在 `CompassBase` / `ScaleBarBase` 上，各成员只写「takes no
parameter of its own, see XxxBase」。实际每个类的 `__init__` 都重新声明了那三项，默认值还
各不相同（`CompassBase.pad` 默认 0.1，八个成员的 `pad` 默认 0.2；`CompasRose` 的 `texts`
是四个标签），所以「去基类看」既不准确也把人赶跑了。改为每个类写自己那份完整清单。

| 项目 | 结果 |
| --- | --- |
| 基类 | `CompassBase` / `ScaleBarBase` 不再列 Parameters，只说明这个基类管什么、以及「每个成员会用自身默认值重新声明这套参数」 |
| 8 个指北针 | 每个类列出 `texts` / `poly_size` / `pad`（Rose 为四个标签的 `texts`），有自有参数的在 `pad` 之后接 `rings`、`ticks`、`tick_size` |
| 7 个比例尺 | 每个类列出 `unit` / `decimals` / `pad` / `length`，再接自身那段：`spindle`/`height`/`minor_ticks`、`divisions`/`subdivisions`/`colors`/`numbers`/`labels`、`step`、`marks`/`midpoint`，默认值按各自实测结果写（Hollow 的 `subdivisions` 0 与白色 `colors`、DoubleDivision 的 `height` 0.08 与 `marks.subdivision` 0.5 等） |
| 名表 | 两个名表的收尾句由「CompassBase holds the three shared」改为「Each member documents the whole parameter set it takes, with the defaults of that member」 |
| 站点 | 重新生成 15 个类页，参数段改为完整清单（公共四项 + 自有参数），名表页只留成员图与链接 |
| 验证 | `pytest tests -q` **367 passed**；`npm run build` 初始化通过，`CompassRose` 等类页的参数段含 `texts` 的四个默认标签与 `poly_size` |

### 27.12 按 doc-style 约定重排外观类 doc

用户指出「参数有约定，你没按约定做」。查 `_dev/doc-style/README.md`：类 docstring 只留一行，
参数一律放在 `__init__` 上，且**有默认值的参数属于 `Optional` 段**（`name = type. Default x.`），
`Parameters` 段只给没有默认值的参数。27.11 把参数的 `Parameters` 段写在类上，两条都违反了。

| 项目 | 结果 |
| --- | --- |
| 类 docstring | 17 个类（2 个基类 + 15 个成员）改成单行摘要，句号结尾，与引号齐平 |
| 参数位置 | 全部参数移进各自的 `__init__`，段落用 `Optional` + 8 条横线，`**kwargs` 独占一行 |
| `Dial` 的分组说明 | 改用 `Note` 段（8 条横线），不再塞进参数说明里 |
| 六个分段条的签名 | `Alternating`、`DoubleAlternating`、`Hollow`、`Stepped`、`Division`、`DoubleDivision` 由 `(**kwargs)` 改成显式签名，参数与 `_SegmentBar` 同名同序、默认值沿用 `setdefault` 的实测值；`setdefault` 逻辑随之去掉，转发改为按名传参 |
| 站点 | 生成器改为直接读 docstring 与 `inspect.signature`：徽标里带真实签名（字符串默认值双引号、默认值着色），摘要取类 docstring 首行，参数段按 `Optional` 渲染，`Note` 段按段落渲染 |
| 附带修正 | `MapAppearanceBase` docstring 里一行 90 列的超宽行重新折行 |
| 验证 | `pytest tests -q` **367 passed**；`npm run build` 初始化通过，`ScaleBarHollow` 页的徽标含 `subdivisions = 0`、`colors = ('white', 'white')` 等真实默认值 |

### 27.13 落盘 3.0.6.3a1 与 README / 打包元数据

用户要求「落盘，编译新版本的轮子，版本为 3.0.6.3a1」，随后追加「README.rst 也要重写一下」和
「要适应新版 pypi」。落盘时顺手发现两个名表的 `Members` 标题被压成一行（`Members -------- Arrow:`），
是 27.12 重排时的连带损伤，一并在本轮修掉。

| 项目 | 结果 |
| --- | --- |
| 名表 docstring | `Composs` / `ScaleBar` 的 `Members` 恢复成标题 + 8 条横线，成员条目右移四列归位，`help()` 不再显示成一行 |
| 版本 | `gma-pyd/setup.py` 的 `version` 改为 `3.0.6.3a1`；`CHANGELOG.md` 的 `[Unreleased]` 之下列出 `[3.0.6.3a1] - 2026-12-21` |
| README | 整篇重写：以地理为主序（I/O、CRS、地形、制图在前，气象在后），代码块一律 `.. code::`（docutils 原生），只留 `list-table` / `code` 两类指令，PyPI 上不会再报未知指令；示例改用实测 API（`rsvi.index.NDVI`、`smc.extraction.extract_values(points, ds)`、`gio.Dataset(res.data, ...)`、`MapFrame(ax, crs, bounds=ds.bounds)`） |
| 打包元数据 | 走 PEP 639：`license_expression = 'MIT'` 取代自由文本 `license`，`LICENSE` 随轮子进 `dist-info/licenses/`；补 `keywords`、`project_urls`（Homepage / Documentation / Source / Changelog / Issues）与 10 条 classifiers，并去掉被新 PyPI 视作过期的 `Home-page` 字段 |
| 轮子 | `python build_ext.py build_ext --inplace` → `python setup.py bdist_wheel`，产出 `gma-3.0.6.3a1` 四个轮子（cp312 / cp313 / cp314 / cp315），旧 3.0.6.2 的四个轮子从 dist 与版本库一并删除 |
| 验证 | `twine check` **PASSED**（Metadata 2.4、`License-Expression: MIT`、`Requires-Python >=3.12`、tag `cp312-cp312-win_amd64`）；轮子装到 `D:\tmp\wheelcheck` 后 `gma.__version__` 为 `3.0.6.3a1`，两个名表 docstring 标题正常，`Dial(ticks=16)` + `DoubleDivision` 实绘正常；`pytest tests -q` **367 passed** |

**四个轮子的补充**（用户确认「要，3.0.6.2 轮子可以删掉」）：py313 / py314 / py315 三个 conda 环境逐个
`build_ext.py` + `setup.py bdist_wheel`。py313 首次失败于 `ImportError: Cannot import packaging.licenses`
（setuptools 75.1.0 太旧），把该环境的 setuptools 升到 84.2.1、`packaging` 升到 26.4 后重编通过。
四个轮子 `twine check` 全部 PASSED，均为 Metadata 2.4 + `License-Expression: MIT` + `dist-info/licenses/LICENSE`，
tag 各自正确；cp313 轮子装到独立目录后 `CompassRose` + `ScaleBarStepped` 实绘正常。
### 27.14 inres.MarkerPath 适应性改造

用户要求「inres.MarkerPath 也可以适应性改造一下，你先出个改造方案」，方案过完后指示「按你推荐的来，
不需要保留旧名」。要点是把标记形状拉进与 `Composs` / `ScaleBar` 同一套规矩：成员类化、参数进各自的
`__init__`、doc-style 约定、名表 + 登记表、每形态一页配真实渲染图。

| 项目 | 结果 |
| --- | --- |
| 结构 | `MarkerPath` 由「实例 + 5 个方法」改为 `@const` 类名表，成员是类：`MarkerFlower` / `MarkerGear` / `MarkerHeart` / `MarkerInfinity` / `MarkerPin` / `MarkerSpiral` / `MarkerStar`；新增 `MarkerPathBase(PlotMarkerStyle)`，`size` / `rotate` 只在基类声明 |
| 互操作 | 实例本身就是合法 matplotlib marker（`pointmarkers` 直接收），`.vertices` / `.codes` 转发到 `self._path`，旧写法 `inres.MarkerPath.Heart(size = 2).vertices.shape` 仍是 `(100, 2)`；`str` / `repr` 给成员名（`PlotMarkerStyle` 原名取自 `get_marker()`，路径标记会返回 Path 本身，`str()` 会抛 TypeError，这里一并绕开） |
| 合并口径 | `__eq__` / `__hash__` 按 `(类名, 顶点数组)`，同参数实例在 `GeometryStyles.build_points` 的 `groupby(['pointmarkers', ...])` 里合成一组 |
| 参数 | `Flower(petals, waist, points)`、`Gear(teeth, inner, depth)`、`Heart(points)`、`Infinity(height, points)`、`Pin(head, points)`、`Spiral(turns, points, start)`、`Star(points, inner)`；`Gear` 旧名 `n_teeth` / `outer_r` / `inner_r` / `tooth_depth` 按用户指示直接去掉，不做弃用期；`Gear` 原有的环半径不保留——归一化会把它约掉，留着等于一个不起作用的参数 |
| 归一化 | 路径先按 `max|v|` 归一到 1，再乘 `size`、按 `rotate` 逆时针旋转；因 matplotlib 把自定义标记缩放到 marker 框，`size` 只作用于顶点数值，实际点径由 `pointsizes` 决定，这一点写进 `size` 的说明 |
| 几何修正 | `Flower` 原先是六片楔形从圆心展开，填充后是带轮辐的星形，改为余弦玫瑰线（峰为花瓣尖、谷为凹口），小尺寸下才读得出是花 |
| 登记表 | `MARKERS`（类名 → 形状类，由名表派生）+ `register_marker(*markers, overwrite = False)`，与 `MAP_APPS` / `register_appearance` 同口径；`to_marker_obj` 收到字符串时先查登记表，命中按默认参数构造，未命中落回 matplotlib |
| 导出 | `gma.carto.inres` 增加 `MarkerPathBase`、`MARKERS`、`register_marker`；`MarkerPath` 由实例改为名表本体 |
| 站点 | 生成器 `_gen_carto_marker_pages.py`（同 `_gen_carto_appearance_pages.py` 套路）：`MarkerPath.md` 成名表页（7 张成员图 + 表 + `Shared parameters` + `Custom` 自建形状示例），另生 7 个类页（真实签名徽标、`Optional`、`Attributes`、真跑示例）；配图 `_make_carto_marker_images.py` 用真实 scatter 输出；侧边栏 `inres` 组平铺 10 项（MarkerPath + 7 形态 + WorldLayer + WorldDataset），`carto/README.md` 的成员清单同步 |
| 测试 | 新增 `tests/test_carto_marker.py`（62 项）：路径合法性、归一化、`size` / `rotate` 变换、名字与 marker 互操作、同参合并、登记表三条拒绝路径、坏参数、doc-style 检查（单行摘要、`Optional` 横线长度、`name = type. Default x.`、参数名集合与签名一致）、`Members` 标题回归 |
| 验证 | `pytest tests -q` **437 passed**（原 367 + 新增 62 + 新页示例 8）；`npm run build` 通过，`Rendering 175 pages`；`node .vuepress/_check_pages.cjs` **187 页 0 错误**；名表页 7 张图、侧边栏 7 个成员链接均在产物里核对到 |
