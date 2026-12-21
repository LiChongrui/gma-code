# 接口卫生清单（P3 盘点）

对比评估 P3 的原话是「一次性清理接口卫生：双名并存、命名笔误、模块位置迁移，集中到一个
不兼容升版里处理，并给出迁移脚本」。这份文档只做盘点与定性，不改任何代码；每条都标了
「能不能在兼容期内动」，因为能兼容期修的不该拖到升版，必须升版的也不该提前制造破坏。

扫描口径：AST 扫源码的模块级别名赋值 + 运行时扫 `gma.*` 公开模块的属性 `id()` 重复 +
逐条实跑确认是否真的警告。脚本见本文末。

## 结论

| 类 | 项数 | 对外 | 能否兼容期内处理 |
| --- | --- | --- | --- |
| A 公开名拼写错误 | 2 | 是 | 否，只能进不兼容升版 |
| B 公开双名，旧名无警告 | 4 | 是 | 是，补 `DeprecationWarning` |
| C 参数级过渡，已合规 | 1 | 是 | 无需动作 |
| D 内部死别名 | 3 | 否 | 是，可直接删 |
| E 常量双名 | 124 | 是 | 否，属兼容层，保留 |

运行时扫 `gma.*` 的公开属性，同一模块内「两个名字指向同一对象」的组数为 **0**。也就是说
gma 没有 Cartopy 那种 `ax.coastlines` / `ax.add_feature` 式的平行入口，双名问题只出现在
个别成员上，规模比预想小。

## A. 公开名拼写错误

| 现名 | 应为 | 定义 | 站点覆盖 |
| --- | --- | --- | --- |
| `crs.Ellips` | `Ellipsoids` | `_algos/geo/crs.py:792`，对外经 `gma/crs.py` 导出 | 有独立页 `Ellips.md`，另在 6 个页面的正文引用 |
| `Layer.voronoj_diagram` | `voronoi_diagram` | `_algos/geo/layer.py:2008` | 无页面，未进文档 |

`Ellips` 不是「Ellipsoid 的复数缩写」，它是一个只装内置椭球参数的表类（`Ellips.WGS_84` 给出
`semi_major` 与 `inv_flattening`），实例类已经叫 `Ellipsoid`，所以复数形式只能取 `Ellipsoids`。

这两个名字已经写进文档与用户代码，改名是破坏性变更。建议的升版动作：

1. 新增 `Ellipsoids` / `voronoi_diagram`；
2. 旧名保留为别名，并在访问时发 `DeprecationWarning`；
3. 站点 7 个页面同步改名，`Ellips.md` 重命名为 `Ellipsoids.md`；
4. 至少跨一个次版本再删除旧名。

## B. 公开双名，旧名不提示

| 旧名 | 新名 | 位置 | 实测是否警告 |
| --- | --- | --- | --- |
| `Dataset.stats`（property） | `Dataset.statistics` | `dataset.py:1649` | 否 |
| `Band.get_statistics()` | `Band.statistics()` | `dataset.py:2036` | 否 |
| `Geometry.get_area()` | `Geometry.calculate_area()` | `geometry.py:560` | 否 |
| `Geometry.get_length()` | `Geometry.calculate_length()` | `geometry.py:586` | 否 |

四个旧名的 docstring 都写着 `Deprecated alias of X.`，但**没有任何运行时提示**：

```python
with warnings.catch_warnings(record = True) as caught:
    warnings.simplefilter('always')
    ds.stats
# caught 为空
```

「Deprecated」只存在于 docstring，等于只对读源码的人可见。这是本轮盘点的核心缺陷——比名字
拼错更值得修，因为它让用户没有任何迁移信号，旧名会一直有人用下去。

建议：四个旧名内部加一条 `warnings.warn(..., DeprecationWarning, stacklevel = 2)`。`stats` 是
property，每次访问都会走一遍，但 `warnings` 默认过滤对同一代码位置只报一次，不会刷屏。
加之前要先确认库内部没有 `self.stats` / `self.get_area()` 这类自调用，否则会自己触发自己。

## C. 参数级过渡，已合规

`smc.interp.idw(..., search_radius = 6)` 会发 `'search_radius' is deprecated, use 'n_neighbors'
instead.`，`stacklevel = 4`。实测警告位置**正确落在用户调用行**：

```
message : 'search_radius' is deprecated, use 'n_neighbors' instead.
points  : _hygiene_probe.py line 17
```

`stacklevel = 4` 看起来偏大，但 `idw` 到真正解析参数之间隔了三层，实测能穿回用户代码，不需要
调整。这是全库唯一一处合规的 deprecation，B 类照这个模板写即可。

## D. 内部死别名

`MapBoundary`（`_algos/geo/crs.py:76`）**未对外导出**，`gma.crs` 的公开名里没有它，实例只能从
`MapFrame` 之类的内部路径拿到。它上面挂了三个旧名：

| 旧名 | 声称的新名 | 新名是否存在 |
| --- | --- | --- |
| `targe_bounds` | `target_bounds` | **不存在** |
| `frame_in_targe` | `frame_in_target` | 存在 |
| `world_in_targe` | `world_in_target` | 存在 |

`targe_bounds` 的 docstring 说它是 `target_bounds` 的别名，而 `MapBoundary` 上根本没有
`target_bounds`（实际成员是 `frame`、`frame_in_crs`、`frame_in_target`、`world`、`world_in_crs`、
`world_in_target`）。这是**指向不存在名字的死别名**，抄的时候把新名一起写错了一位。
因为 `MapBoundary` 不对外，三个旧名可以直接删，不需要过渡期。

## E. 常量双名

`gma/const.py` 有 124 个模块级别名：`FiDT_*`（约 54 个，字段类型）+ `GeDT_*`（70 个，几何类型），
各自指向短名（`FiDT_Binary <- BINARY`、`GeDT_LineString <- LINE`、`GeDT_3DCurve <- CURVE3D` …）。
`gma.const` 是对外模块，两套名字都在 `dir()` 里。

这不是笔误，是给 GDAL 常量加类型前缀时留下的兼容层，而且 `FiDT_*` / `GeDT_*` 更易读。处理方式：
保留，在 `const` 的模块 doc 里注明短名是旧名即可。不建议删除——删了会打断所有写
`const.LINE` 的旧代码，收益只是 `dir()` 短一点。

## 迁移脚本设计

映射表驱动，用 `tokenize` 而不是正则改写用户代码，避免注释、字符串、文档里的同名文字被误伤。

```python
NAME = {
    'Ellips': 'Ellipsoids',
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

- `get_area` / `get_length` / `statistics` 这类词太常见，只在 token 前一个非空白 token 是 `.`
  时才替换，且 `stats` 只报不改（用户自己的对象也可能有 `stats`）。
- 每处替换打印 `文件:行:旧名 -> 新名`，默认 dry-run，`--write` 才落盘。
- `search_radius` 只在关键字实参位置替换，不动同名变量。

## 需要定的口径

1. B 类是否现在就补 `DeprecationWarning`（会给用户代码带出警告，属行为变化）。
2. A 类的目标名（`Ellipsoids` / `voronoi_diagram`）与旧名保留时长。
3. D 类三个旧名是否直接删（含那个指向不存在名字的 `targe_bounds`）。

## 复现

同目录的 `api_hygiene.py` 是扫描脚本，路径由自身位置推断，不写死盘符：

```bash
python _dev/gdal-reference/api_hygiene.py                 # 摘要
python _dev/gdal-reference/api_hygiene.py --json out.json # 附原始数据
```

输出四组：`runtime_aliases`（同一模块内指向同一对象的公开名）、`source_aliases`（模块级
`A = B` 赋值）、`deprecations`（提到 deprecation 的行）、`known_typos`（仍含笔误名的文件）。
`known_typos` 按整词匹配，所以 `Ellipsis` 不会误报成 `Ellips`。

实测基线：运行时别名组 **0**、源码别名赋值 **124**、deprecation 行 **9**、笔误分布
`targe_bounds`/`frame_in_targe`/`world_in_targe` 各 1 个文件（都在 `_algos/geo/crs.py`）、
`voronoj_diagram` 1 个（`_algos/geo/layer.py`）、`Ellips` 2 个（`_algos/geo/crs.py` 定义与
`gma/crs.py` 导出）。

另有一个一次性探针用来确认「某条警告到底触发没有、指向哪一行」，逻辑已并入本文 C 节的实测
记录，不需要长期留在仓库里。
