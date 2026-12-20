# gma.climet 的 Palmer 干旱指数

一套独立实现的 Palmer 干旱强度指数族，为 `gma.climet` 而写，但**尚未并入**。这个
目录以外的东西都没有动：包只依赖 numpy，不依赖 gma。

## 为什么单独放

`gma.climet` 里已有的七个指数共用一条流水线：先累积，再按日历相位折叠，逐相位
拟合分布，最后变换成正态分位数。PDSI 用不了这条流水线。它某个月的值取决于前一个
月——土壤水分要往前带，持续期（spell）的递推是跑在整段历史上的状态机。按相位拟
合任何东西都没有意义。

所以这是第二条流水线，而不是 `Standardized` 里的又一个条目。

## 现状

只有类，还没有函数式前端：`PalmersBase` 和 `ScpdsiBase` 就是全部对外的面，
`calculate()` 返回一个 dict。

| 类 | 成员 | 来源 |
| --- | --- | --- |
| `PalmersBase` | `PDSI`、`PHDI`、`PMDI`、`Z` | NCEI `pdi.f` |
| `ScpdsiBase` | `scPDSI` | Wells et al. (2004) |
| `PalmerBase` | — | 共用的水量平衡、系数与校准 |

`PalmersBase` 一趟递推就得到四个标准成员，所以要其中一个和要四个的代价一样。

保留两套递推，是因为两条公开实现路线确实不一样：`pdi.f` 在严重度为 1 时建立持续
期，在缓解概率为 100 时结束它；Wells 在 1/2 处建立，再沿记账轨迹回溯。它们的持
续期权重也不同——`c = b / (m + b)` 对 `c = 1 - m / (m + b)`——在精确算术下一致，
逐位比较则不然，而两个状态机都按精确比较分支。统一它们会改变结果，所以各自保留
自己的模块级实现。

两者还各有两种形态：逐点循环，和跨点分块推进，按点数选择（见「耗时」）。两种形
态逐位一致。

## 用法

```python
import numpy as np
from gma.climet import Thornthwaite   # in gma; here any monthly PET will do
from gmapalmer import PalmersBase, ScpdsiBase

pet = Thornthwaite(tem, lat=34.6, start_year=1961, start_month=1)

standard = PalmersBase(pre, pet, awc=150.0).calculate()
pdsi, phdi, pmdi, z = (standard["PDSI"], standard["PHDI"], standard["PMDI"],
                       standard["Z"])

scpdsi = ScpdsiBase(pre, pet, awc=150.0, calibration=(0, 29)).calculate()
```

`pre` 和 `pet` 是毫米单位的逐月序列，形状为 `(time,)` 或 `(time, *cells)`，时间
轴由 `axis` 指定（默认 0）。`awc` 是土壤有效持水量，单位毫米，可以是一个标量，
也可以每个点一个值。`calibration` 是折叠后年份轴上的一对年索引，两端都含，与标准
化指数沿用的口径一致。

## 单位

输入是毫米。算法本身按英寸定义，换算只在数据准备阶段做一次——水量平衡和系数计算
里从不出现换算。表层土壤按定义持一英寸，所以持水量不足 25.4 mm 时底层留空，而不
会报错。

## 参考系数

Palmer 固定的全国持续期因子是 `p = 0.897`、`q = 1/3`，两种持续期符号下都给出
`m = 0.3093` 和 `b = 2.691`。它们作为 `PalmersBase` 的 `p` 和 `q` 参数暴露出来，
这样区域重新校准可以传进去而不必改代码；但默认值就是所有已发表的 PDSI 序列所用
的那一组。

## 验证

与 `climate_indices` 3.4.0 做过交叉核对。后者是 Python 的参考实现，本身也已对
NCEI nClimDiv 验证过。

`tests/check_climate_indices.py` —— 单点、三点、全记录校准，以及一个两端都被
排除在外的校准窗口：

```
                    max|d| over all cases   agree within 1e-9
PDSI                2.7e-15                 100.00%
PHDI                2.7e-15                 100.00%
PMDI                2.7e-15                 100.00%
Z                   1.8e-15                 100.00%
scPDSI              1.0e-14                 100.00%
```

残差来自逐月求均值的浮点累加顺序，不是算法差异：全部用例里最大的单点差是 1e-14，
即一个接近 1 的值在末位上的几个单位。

`tests/check_recursion.py` —— 两套递推对各自早先的字典状态实现，跑七个用例
（尺度 0.4 / 1.0 / 2.5、一处缺测、一段干旱、一段湿润、全零序列）：两者的最大差
都是 0.0。

`tests/check_block.py` —— 两个族都跑过分块阈值两侧，一次走逐点循环，一次走分块
递推：标准族 600 点，自校准族 1300 点，且其中一点有一段连续缺测。两者逐位一致。

`tests/check_edges.py` —— 缺测月、校准期内的一处断档、10 mm 到 400 mm 的持水
量、记录止于 7 月，以及预热：

- 出现缺测月时该点记录就此结束，结束月份与参考实现相同。
- 校准期内有断档会被明确拒绝，而不是算出一个只拟合了一半的 K 因子。
- 持水量不足一英寸时底层留空，结果仍与参考实现完全一致。
- 记录不在 12 月结束时做补齐，补齐部分从不参与计算；在被截断的年份上校准会被拒
  绝，这与参考实现自身的规则一致。

`tests/check_smoke.py` —— 形状、有限性、Z 与距平的正负一致、干旱过程中 PHDI 至
少与 PDSI 一样干、scPDSI 在两端接近 ±4。

## 耗时

50 年、单进程、三次取最好，与 `climate_indices` 3.4.0 在同一份输入上对比。参考
实现把标准族的空间块当作三个维度处理，而自校准变体是逐点跑的，所以 scPDSI 那一
列是同口径对比。

| 点数 | 指数 | 本包 | climate_indices | 加速比 |
| --- | --- | --- | --- | --- |
| 1 | PDSI | 2.2 ms | 123.3 ms | 56.2× |
| 1 | scPDSI | 3.7 ms | 63.0 ms | 16.9× |
| 10 | PDSI | 28.2 ms | 383.3 ms | 13.6× |
| 10 | scPDSI | 41.5 ms | 609.2 ms | 14.7× |
| 50 | PDSI | 54.6 ms | 755.7 ms | 13.8× |
| 50 | scPDSI | 123.8 ms | 3057.8 ms | 24.7× |
| 200 | PDSI | 149.2 ms | 1167.5 ms | 7.8× |
| 200 | scPDSI | 428.5 ms | 12337.8 ms | 28.8× |
| 500 | PDSI | 341.2 ms | 1543.7 ms | 4.5× |
| 500 | scPDSI | 1035.7 ms | 30873.0 ms | 29.8× |
| 1000 | PDSI | 436.5 ms | 1982.1 ms | 4.5× |
| 1000 | scPDSI | 2054.6 ms | 62624.3 ms | 30.5× |
| 2000 | PDSI | 619.4 ms | — | — |
| 2000 | scPDSI | 3279.1 ms | — | — |

参考实现把标准族在空间块上向量化了，所以它的 PDSI 那一列会趋于平台，而我们的本来
是线性增长；它的自校准变体逐点跑，所以那一列始终差着三十倍。到两千点时参考实现
要按分钟计，没有计时。

提速来自五处：

- 水量平衡跨点向量化；单点时走标量分支，逐月结果放在普通 Python 容器里——单点
  情况下，每月的 `numpy` 调用开销比算术本身大一个数量级。
- 标准族的四个成员出自同一趟递推，PHDI 和 PMDI 从递推自身的轨迹整列取出，而不是
  逐月拼装。
- 两套递推的状态都用局部 float 和普通 list，不用数组或 dict，`pdi.f` 的持续期语
  句内联进一个循环。
- 自校准的滚动求和是卷积，十个持续期窗口各一趟，干湿两侧共用。
- 三趟重标定跳过它们不读的候选轨迹，最后只留下 PDSI。

递推是唯一严格串行的部分，有两种形态。低于 `BLOCK_MIN_CELLS`（512）点时是逐点
的 Python 循环；高于它，整块按月推进，状态以数组携带，`pdi.f` 语句表的每个分支
都折成掩码。两种形态逐位一致——`tests/check_block.py` 用同一份数据跑了两条路径，
`tests/block_probe.py` 给出交叉点的时间。

交叉点偏高，是因为状态机每月要做六到八十次小的 `numpy` 调用，这份固定开销相当于
标量循环跑几百个点。合成序列上盈亏平衡在 220 点附近；真实降水序列上待定的持续期
更长，记账要逐层走，所以要到 500 点左右。过了这一点分块形态就划算：1000 点时
1.6×，2000 点时 2.1×。

Wells 递推的阈值更高（`WELLS_BLOCK_MIN_CELLS`，1200），原因相同：没有按月派
发，但同样要对待定月份逐层走。1500 点时它值 1.1×，2000 点 1.3×，3000 点 1.6×。

## 与论文公式的出入

三处是刻意为之，每一处都是因为公开实现彼此一致、而与 1965 年的原文不一致：

1. **潜在径流。** 用 `gamma = ΣRO / ΣSP`，即累加的土壤水分，而不是原文印的
   `ΣRO / ΣPRO`。这是 `pdi.f` 的定义，所有已发表的 PDSI 序列都建在它上面。
2. **湿侧距平滤波。** 自校准会丢弃与第 98 百分位之比达到 1.25 的湿侧滚动和；干侧
   不过滤。
3. **百分位锚点。** 重标定用的是截断的顺序统计量而不是插值百分位，所以锚点是实测
   值。

每一处都在对应位置加了注释。

## 合并进 gma 之前

- 把 `import numpy as np` 换成 gma 的 `np`（来自 `._algos.climet`），面向用户的
  报错从 `ValueError` 改为 `error.ClimetError`。
- 确定函数式前端——每个成员一个，还是用一个函数返回整个族——并从
  `gma/climet/__init__.py` 导出。
- 把模块加进包的文档构建，以及 `CHANGELOG.md`。

## 参考文献

- Palmer, W. C. (1965). *Meteorological Drought*. U.S. Weather Bureau Research
  Paper No. 45.
- Wells, N., Goddard, S., Hayes, M. J. (2004). A self-calibrating Palmer Drought
  Severity Index. *Journal of Climate*, 17, 2335–2351.
- Heddinghaus, T. R., Sabol, P. (1991). A review of the Palmer Drought Severity
  Index and where do we go from here? *Preprints, 7th Conf. on Applied Climatology*.
