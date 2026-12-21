# 接口卫生清单（P3）

对比评估 P3 的原话是「一次性清理接口卫生：双名并存、命名笔误、模块位置迁移，集中到一个
不兼容升版里处理，并给出迁移脚本」。盘点之后按确认的口径执行完毕，本文记录清单、决定与
落地结果。

## 一、结论

| 类 | 项数 | 对外 | 处置 |
| --- | --- | --- | --- |
| A 公开名拼写错误 | 2 | 是 | `voronoj_diagram` 改名；`Ellips` 保留 |
| B 公开双名 | 4 | 是 | 旧名全部删除 |
| C 参数级过渡 | 1 | 是 | 保留，已合规 |
| D 内部别名 | 3 | 否 | 全部删除 |
| E 常量双名 | 124 | 是 | 保留，模块 doc 注明 |

运行时扫 `gma.*` 的公开属性，同一模块内「两个名字指向同一对象」的组数为 **0**。gma 没有
Cartopy 那种 `ax.coastlines` / `ax.add_feature` 式的平行入口，问题只落在个别成员上。

## 二、A. 公开名拼写错误

| 现名 | 处置 | 定义 |
| --- | --- | --- |
| `Layer.voronoj_diagram` | 已改为 `voronoi_diagram` | `_algos/geo/layer.py` |
| `crs.Ellips` | 保留不改 | `_algos/geo/crs.py`，对外经 `gma/crs.py` 导出 |

**`voronoi_diagram`**：方法名与 docstring 一并更正，站点没有该页，也没有其它页面引用，改名
无连带改动。

内部仍有一处 `ST_VoronojDiagram`，那是传给 GEOS 的几何函数名，拼法由 GEOS 决定，**不能跟着
改**，已在代码里加注释说明它与 Python 侧方法名不一致。

**`Ellips` 保留**，理由不是「已经写进文档不好改」，而是语义本身就不同：`Ellips` 下面全是参数
字典（`Ellips.WGS_84` 给出 `semi_major` 与 `inv_flattening`），`Ellipsoid` 是实例类。两者不是
同一事物的两种写法。改成 `Ellipsoids` 后与 `Ellipsoid` 只差一个字母，反而更容易混淆——现在的
`Ellips` 虽然拼写不完整，但与 `Ellipsoid` 一眼可分。

## 三、B. 公开双名，旧名已删

| 删除的旧名 | 保留的新名 | 位置 |
| --- | --- | --- |
| `Dataset.stats`（property） | `Dataset.statistics` | `dataset.py` |
| `Band.get_statistics()` | `Band.statistics()` | `dataset.py` |
| `Geometry.get_area()` | `Geometry.calculate_area()` | `geometry.py` |
| `Geometry.get_length()` | `Geometry.calculate_length()` | `geometry.py` |

确认删除前先查了内部引用：四个旧名在库内**没有任何自调用**，删除不影响既有路径。

盘点时的原始判断是「这四个旧名的 docstring 写着 `Deprecated alias of X.`，但运行时零提示，
应该补 `DeprecationWarning`」。最终口径是直接删：补警告只是把破坏性变更推迟，而 3.0.x 尚未
定型，没必要为一个从未发过提示的别名留过渡期。代价是用户代码若用了旧名会直接
`AttributeError`，这一点在 CHANGELOG 里写明。

## 四、C. 参数级过渡，保留

`smc.interp.idw(..., search_radius = 6)` 发 `'search_radius' is deprecated, use 'n_neighbors'
instead.`，`stacklevel = 4`。看似偏大，实测**正确落在用户调用行**：

```
message : 'search_radius' is deprecated, use 'n_neighbors' instead.
points  : _hygiene_probe.py line 17
```

`idw` 到真正解析参数之间隔了三层，`stacklevel = 4` 恰好穿回用户代码。这是全库唯一一处带运行时
提示的过渡，不动。

## 五、D. 内部别名，已删

`MapBoundary`（`_algos/geo/crs.py`）不对外导出，`gma.crs` 的公开名里没有它。删掉三个旧名：

| 旧名 | 对应的新名 |
| --- | --- |
| `targe_bounds` | `target_bounds` |
| `frame_in_targe` | `frame_in_target` |
| `world_in_targe` | `world_in_target` |

**这里要纠正盘点时的一处误判。** 原稿写「`targe_bounds` 指向不存在的 `target_bounds`，是死
别名」——错在只看了 `dir(MapBoundary)`。`target_bounds` 不在类上，而是 `__init__` 里赋值的
**实例属性**（`self.target_bounds = _gen_bous_(*bounds)`），`dir(class)` 看不到它。实跑
`hasattr(MapBoundary(), 'target_bounds')` 为 True，三个旧名都是有效别名，只是目标名要靠实例
才能看到。

`MapBoundary` 仍不对外导出，删掉别名后类上只剩 `frame`、`frame_in_crs`、`frame_in_target`、
`world`、`world_in_crs`、`world_in_target` 六个名字。

## 六、E. 常量双名，保留

`gma/const.py` 有 124 个模块级别名：`FiDT_*`（约 54 个）与 `GeDT_*`（70 个）指向短名
（`FiDT_String <- OBJECT`、`GeDT_LineString <- LINE`、`GeDT_3DCurve <- CURVE3D` …）。

这不是笔误，是给 GDAL 常量加类型前缀时的兼容层，且带前缀的名字更易读。按建议保留，已在模块
doc 里注明：带前缀的是首选名，其指向的短名是给既有代码留的旧拼法。

## 七、迁移脚本

设计保留在这里，供改名的旧代码迁移使用：`tokenize` 遍历而不是正则替换，避免注释、字符串、
文档里的同名文字被误伤。

```python
NAME = {
    'voronoj_diagram': 'voronoi_diagram',
    'targe_bounds': 'target_bounds',
    'frame_in_targe': 'frame_in_target',
    'world_in_targe': 'world_in_target',
}
METHOD = {
    'get_statistics': 'statistics',
    'get_area': 'calculate_area',
    'get_length': 'calculate_length',
}
ATTRIBUTE = {'stats': 'statistics'}
KEYWORD = {'search_radius': 'n_neighbors'}
```

三条约束：

- `get_area` / `get_length` 这类词太常见，只在 token 前一个非空白 token 是 `.` 时替换；
  `stats` 只报不改（用户自己的对象也可能有 `stats`）。
- 每处替换打印 `文件:行:旧名 -> 新名`，默认 dry-run，`--write` 才落盘。
- `search_radius` 只在关键字实参位置替换，不动同名变量。

本轮实际只涉及 `voronoi_diagram` 一项对外改名，其余都是删除，所以没有必须跑的迁移；脚本留作
下次改名时用。

## 八、验证

| 项目 | 结果 |
| --- | --- |
| 删除生效 | 7 个旧名 `hasattr` 全 False，新名全 True |
| `MapBoundary` 实例 | `target_bounds` 仍存在 |
| `voronoi_diagram` | 12 个 Polygon；`edges_only=True` 得 LineString |
| `pytest tests -q` | 336 passed（329 示例 + 7 smoke） |
| `_api_probe.py` | 232 条全 OK（原 237，减去删除与改名的 5 个成员） |
| 其余回归 | `_p0_verify` 12、`_p1_verify` 9、`_opt_verify` 27、`_xrio_check` 49、`_thermo_check` 33、`_block_iter_check` 33 |

## 九、复现

同目录的 `api_hygiene.py` 路径由自身位置推断，不写死盘符：

```bash
python _dev/gdal-reference/api_hygiene.py                 # 摘要
python _dev/gdal-reference/api_hygiene.py --json out.json # 附原始数据
```

输出五组：`runtime_aliases`（同一模块内指向同一对象的公开名）、`source_aliases`（模块级
`A = B` 赋值）、`deprecations`（提到 deprecation 的行）、`known_typos`（仍含笔误名的文件）、
`accepted_typos`（有意保留的拼写）。按整词匹配，`Ellipsis` 不会误报成 `Ellips`。

执行后的基线：

```
runtime alias groups : 0
source alias assigns : 124      # const 的兼容层
deprecation lines    : 2        # search_radius 那一处
  targe_bounds       0 files
  frame_in_targe     0 files
  world_in_targe     0 files
  voronoj_diagram    0 files
  accepted Ellips    2 files    # 定义与导出各一处，预期
```
