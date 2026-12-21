# gma 模块设计与改造模板

参照实现：`gma/_algos/climet` + `gma/climet`（已按本模板整理完毕）。
适用范围：`gma/_algos/<pkg>` 下的每个算法包及其公开层 `gma/<pkg>`。
`<pkg>` 取 `arrmt`、`climet`、`spmis`、`interp`、`rsidx`、`geo` 等；`<Pkg>` 为 `env` 里的配置键（`Arrmt`、`Climet`、`Interp`）；没有运行时配置的包（如 `rsidx`）常量只放 `static.py`，不进 `env`。

---

## 一、分层

一个算法能力 = 一个算法包（`_algos/<pkg>`） + 一个公开包（`gma/<pkg>`）。两层职责严格分开：

| 层 | 位置 | 放什么 | 不放什么 |
|---|---|---|---|
| 算法层 | `gma/_algos/<pkg>/` | 类、算法函数、常量、共用底座 | 对外帮助文档、参数校验以外的分支、公开函数 |
| 公开层 | `gma/<pkg>/` | 薄函数 + 完整帮助文档 | 任何计算、校验、类定义、导入算法类的名字 |

规范示例（`climet`）：

```
gma/
├── climet/                     公开层（包）
│   ├── __init__.py             from . import astronomy, diagnosis, et0, index
│   ├── index.py                薄函数：SPEI/SPI/PAP/PCI/RMI/SWAP/CWDI/Palmers/scPDSI
│   ├── et0.py                  薄函数：PenmanMonteith/Thornthwaite/Hargreaves
│   ├── astronomy.py            薄函数：declination/time_angle/...
│   └── diagnosis.py            薄函数：MannKendall/Buishand/SNHT/Pettitt/PValue
└── _algos/
    └── climet/                 算法层
        ├── __init__.py         唯一依赖入口：无 docstring、无逻辑
        ├── static.py           算法常数
        ├── utils.py            共用底座：DataPreparation、DistributionBase
        ├── clindex.py          指数：IndicesBase + Percentage/Concentration/Standardized/...
        ├── meindex.py          气象指数：MoistureIndexBase + CropWaterDeficit
        ├── et0.py              蒸散：ET0Base + ETThornthwaite/ETHargreaves
        ├── cmana.py            诊断检验
        ├── astronomy.py        纯函数模块（无需类）
        └── palmer/             子包：__init__.py 只再导出
            ├── __init__.py     """Palmer 干旱指数族。""" + from .palmer import (...)
            ├── palmer.py       PalmerBase + Palmers/Scpdsi
            ├── balance.py  calibration.py  coefficients.py  recursion.py  static.py
```

算法文件与公开文件不必同名（`clindex.py` ↔ `index.py`），按各自主题命名。

---

## 二、导入规则

1. **算法层 `__init__.py` 是包内唯一跟外部打交道的地方**，只做依赖导入，除此之外不写任何东西（无 docstring、无函数、无类）：

```python
# gma/_algos/climet/__init__.py
# -*- coding: utf-8 -*-

from ..core import np, namedtuple, error, env
from ..arrmt import to_numeric_array, to_arrays, to_num_arrays_with_same_shape, axis_init
from scipy import stats, special, signal, optimize
```

2. **包内其它文件只用一行 `from . import ...` 取依赖**，再按需取共用底座与常量：

```python
from . import np, stats, error, axis_init, to_num_arrays_with_same_shape
from .utils import DataPreparation, DistributionBase
from .static import ET0PM, MonthDays
```

3. **禁止**：算法文件里写 `from ..core import ...` 或 `from scipy import ...`；公开层导入算法类。
4. **公开层按模块取别名**，一行一个，别名两字母小写：

```python
from .._algos.climet import clindex as _ci
from .._algos.climet import meindex as _mi
from .._algos.climet import palmer as _pm
```

---

## 三、命名

| 对象 | 规则 | 参照 |
|---|---|---|
| 模块文件 | 小写，主题词，可多词拼接 | `clindex.py`、`meindex.py`、`norvi.py` |
| 基类 | 带 `Base` 后缀 | `IndicesBase`、`MoistureIndexBase`、`ET0Base`、`PalmerBase`、`FilterBase` |
| 具体类 | 不带 `Base`、不带下划线 | `Percentage`、`CropWaterDeficit`、`Palmers`、`Scpdsi` |
| 模板方法 | `calculate()`（见 §十二 偏差 1） | `IndicesBase.calculate` |
| 私有方法 | `_x_`，首尾下划线 | `_calc_`、`_check_`、`_prepare_`、`_resolve_calibration_` |
| 私有属性 | `_x`，单下划线 | `self._data`、`self._axis`、`self._datas` |
| 常量 | 全大写 | `SHIFT_LOWER_BOUND`、`P3_LMOM_C`、`NODATA` |
| 公开函数 | 指数/方法专名；缩写全大写，其余首字母大写 | `SPEI`、`NDVI`、`EVI`、`PenmanMonteith`、`declination` |

约定补充：
- 不用 `__all__`；
- 死代码保留为注释（写明"备查"），不删；
- 参数默认值两侧留空格：`axis = None`、`delta = 0.01`；
- `Base` 只给"定义流程、子类只实现 `_calc_`"的抽象基类（`IndicesBase`、`DistributionBase`、`PalmerBase`）。可实例化、可继承复用但不定义流程的工具类不带 `Base`——`DataPreparation` 只有 `__init__`/`sum_scale`/`convolve`，`ET0Base` 只是实例化它、不继承，属此类。
- 混入类用 `XxxMixin` 后缀：不单独实例化、不定义流程，只给宿主类补一组方法（`AlgebraicMixin`、`AnalysisMixin`、`SpatialiteMixin`）。

---

## 四、类模板

核心是"构造收全部参数 → 模板方法跑流程 → 子类只实现 `_calc_`"。

```python
class XxxBase:
    '''一句话：本类提供的公共框架。'''

    def __init__(self, data, axis = None, ...):
        ## 1. 参数落私有属性
        self._xxx = xxx

        ## 2. 数据准备：形状对齐、掩膜转缺失、类型提升
        super().__init__(...)

        ## 3. 校验，非法输入尽早报错
        self._check_()

    def _check_(self):
        '''参数与数据校验，非法输入抛 XxxError。'''

    def _calc_(self):
        '''核心计算，由子类实现。'''
        raise NotImplementedError

    def calculate(self):
        '''模板：核心计算 + 结果还原。'''
        return self._calc_()


class ConcreteIndex(XxxBase):
    '''一句话：本指数的定义。'''

    def __init__(self, data, p = 0.5, axis = None):
        self._p = p
        super().__init__(data, axis)

    def _calc_(self):
        return ...
```

要点：
1. `__init__` 收全部参数（含可选参数），对外函数不传计算参数；
2. 基类不做实际计算，`_calc_` 内 `raise NotImplementedError`；
3. 子类只实现 `_calc_`，必要时加 `_check_`，不复制模板流程；
4. 结果结构不同（长度改变、返回 namedtuple）时**覆盖 `calculate()`**，但保留同名入口（先例：`Concentration` 覆盖 `calculate` 改变结果长度，`Palmers` 覆盖 `calculate` 逐字段还原 namedtuple）；
5. 全流程无副作用：数据传入传出，不把结果挂到 `self` 上供外部读取（`palmer` 例外，历史包袱）。

---

## 五、数据准备、缺失值与除零

1. **多输入对齐**：`to_num_arrays_with_same_shape`（`arrmt/arrays.py`），形状不符抛 `ArrmtError`，在包入口转成包异常。
2. **掩膜**：`np.ma.filled(data.astype(float), np.nan)`，即"掩膜 → NaN"。
3. **缺失值语义统一为"缺失进、缺失出"**：缺失参与运算后仍为缺失，不用邻域值或零填补。
4. **显式缺失标记参数**（`xxx_nodata`）：`None` = 不设标记，只认 `nan`；给定数值时该值视作缺失。
5. **除零**统一写法，不用 `np.where`（会先算除再选，0 除告警且 nan 污染）：

```python
res = np.full(numerator.shape, nodata, dtype = float)
np.divide(numerator, denominator, out = res, where = (denominator != 0))
```

6. **输出 dtype**：计算一律浮点；写入缺失值前把整型提升为浮点，避免截断。

---

## 六、常量与配置归属

| 类型 | 位置 | 参照 |
|---|---|---|
| 定义算法本身的常数（换值就不再是该指数） | `_algos/<pkg>/static.py` | `SHIFT_LOWER_BOUND`、`P3_LMOM_C`、`GEV_LMOM_A`、`ET0PM` |
| 运行期可调（随机器/数据规模才改） | `core/env.py` 的 `<Pkg>` 字典或独立键 | `env.ClimetSlice`、`env.Arrmt['filter.block_size']`、`env.Interp['krige.n_lags']` |

- 同一数值只能有一处定义；
- `static.py` 里用 `##` 分节，每节一句注释说明用途与出处；
- `env` 里每个键后紧跟行内注释写单位/含义。

---

## 七、错误与消息

1. 每个包一个专属异常，定义在 `core/error.py`：`ArrmtError`、`ClimetError`、`SpmisError`、`RSVIError`、`PlotError`…
2. 消息三段式：**哪错了 → 实际取值 → 可选项/要求**：

```
'Undefined 5. Please select one from -2, -1, 0, 1.'
'Range must be increasing! Set value: (0.8, 0.2), (200.0, 350.0)!'
'At least 2 vegetation index bins require samples! Valid bins: 1!'
```

3. 跨包工具抛的异常在入口转换，保留原因链：

```python
try:
    ...
except error.ArrmtError as E:
    raise error.RSVIError(str(E)) from E
```

4. 不在库内部 `print`、不吞异常；空数组、全缺失等边界在入口显式拦截。

---

## 八、文档三档

| 层级 | 形式 | 长度 |
|---|---|---|
| 模块 | 一句话，写本文件核心内涵 | ≤ 40 字，单行 |
| 非对外接口（基类、`_x_` 方法、私有函数） | 一句话中文，写做了什么 | 一行 |
| 对外函数（公开层） | 英文四段：`Parameters` / `**Optional` / `Returns` / `**Note` | 按参数数量 |

对外函数文档要求：
- `Parameters` 只列必填，带单位与量纲；
- `**Optional` 列默认值、取值含义；
- `Returns` 写类型，namedtuple 逐字段说明；
- `**Note` 写边界口径（缺失值、除零、越界截断、等价实现）。

---

## 九、公开层薄函数

```python
# gma/climet/index.py
"""气候气象指数：标准化族 SPI/SPEI/SWAP、原量纲族 PAP/PCI/RMI/CWDI 与 Palmer 族。"""

from .._algos.climet import clindex as _ci


def PAP(pre, axis = None, scale = 1, periodicity = 12):
    '''
    Calculate the Percentage of Precipitation Anomaly.

    Parameters
    ----------
    pre: array.
        Precipitation (mm).

    **Optional
    ----------
    axis = int. Default None.
        Calculation axis.

    Returns
    ----------
    Type: array.
    '''
    return _ci.Percentage(pre, axis, scale, periodicity).calculate()
```

铁律：
1. 只做"构造类 → 调 `calculate()`"，**零计算、零分支、零校验**；
2. 一个公开函数对应一个具体类；
3. 公开层不导入类名，只导入模块别名；
4. `gma/<pkg>/__init__.py` 只写 `from . import <模块列表>`。

---

## 十、IO 与数据结构型包的口径

`geo`（公开入口 `gio`、`driver`）不属于数值算法包：对外单位是类（`Layer`、
`Dataset`、`GeoDatabase`），内部是驱动封装与数据访问，没有"输入数组 → 输出数组"
的形态。§四、§五、§九 的形态假定，以及 §十一 的数值回归，对它是空的，
按以下五条替代；其余各节（§一 分层、§二 导入、§三 命名、§六 常量、
§七 错误、§八 文档）照常执行。

### 十.1 类模板替代

| 环节 | 数值包（§四） | IO / 数据结构包 |
|---|---|---|
| 构造 | `__init__` 收全部计算参数 | 收全部句柄与配置参数，构造内完成打开 |
| 校验 | `_check_()` | 同名保留，只校验参数与句柄 |
| 模板方法 | `_calc_` + `calculate()` | 不设；每个对外方法自带前置校验 |
| 写操作 | — | 写前判可写，不可写抛异常（§十.4） |
| 资源释放 | — | `_close_()` + `__del__`；临时资源交 `XxxTemporary` 登记 |

```python
class XxxBase:
    '''一句话：本类提供的公共框架。'''

    def __init__(self, src, mode = 'r', **options):
        self._src = src
        self._mode = mode
        self._options = options

        self._handle = self._open_()
        self._check_()

    def _open_(self):
        '''打开句柄，失败抛 GeoError。'''
        raise NotImplementedError

    def _check_(self):
        '''参数与句柄校验，非法输入抛 GeoError 子类。'''
```

要点：构造不吞异常、不返回半初始化对象（基类属性必须全部初始化，不能留给子类
补——`SQLBuilder` 早期版本是反例，现已改为在 `__init__` 里全量初始化）；读写
分离，读方法不加 `_check_` 之外的副作用。

### 十.2 公开层是"类单位"

§九 的"只做构造 → `calculate`"针对函数型包。以类为对外单位的包（`carto`、
`gio`、`driver`）允许公开层再导出类，但必须别名导入，禁止
`from ._algos.geo.layer import Layer` 这种直导：

```python
from ._algos.geo import dataset as _ds
from ._algos.geo import geodatabase as _gd
from ._algos.geo import layer as _ly

Layer = _ly.Layer
Dataset = _ds.Dataset
```

工厂函数（`open_file`、`open_vector`、`open_raster`、`read_dataframe`）在公开层
写薄壳，只为把 `__module__` 与帮助文档归位到 `gma.gio`：

```python
def open_raster(src, open_options = None):
    '''四段文档写在这里，不写在算法层。'''
    return _gd.open_raster(src, open_options = open_options)
```

薄壳内不得出现计算、分支与校验。重导出与薄壳同时存在时，类走别名赋值、函数走
薄壳，二者不混用（`__module__` 一致性是这条的目的）。

### 十.3 常量与配置

- 数据模型表进 `static.py`：几何类型表、椭球与基准面表、行星半径、默认边界偏移、
  字段类型宽度上限。每节一句注释写用途与出处。
- 驱动默认值进 `env.<Pkg>Config`，且 `open.options` 与 `creation.options` 必须
  分开：打开时的默认选项不得复用创建表（gio 现状违反，见
  `_dev/gio-audit/README.md` C4）。
- 临时目录、内存驱动名这类运行期路径由 `env` 提供，不在函数里拼字面量。

### 十.4 错误与可写性

- 每包一个基类：`GeoError(GMAError)`，`FormatError`、`GeomError`、`LayerError`、
  `FieldError`、`TranslateError`、`ParameterError`、`SpatRefError` 继承它；
  外部只需 `except GeoError`。
- 写不进去必须报错：只读句柄上的 `set_metadata`、`set_nodata`、`add_field`、
  `add_feature` 一律抛 `GeoError` 子类，禁止静默返回。
- 读失败不得返回假值：`bounds` 在空图层上返回 `None` 或全 `nan`，不用
  `(0, 0, 1, 1)` 顶替；确需兜底的地方，异常体里必须写清"哪种输入会走到这里"。

### 十.5 验收（替代 §十一 的数值回归一条）

- **读写一致性**：`to_file(out)` → 重新 `open` → 逐值、逐字段、逐 CRS 比对。
- **连调一致性**：同一方法连续调两次（换 `gtype`、换 `dtype`），第二次不得受
  第一次影响——可变默认参数一个不留。
- **只读源**：对只读数据集调用四个写方法，必须抛异常。
- **边界**：空图层、空数据集、0 要素、无 CRS 四种输入都要有定义好的结果。
- **`pyflakes` 无新增告警**：公开层按 §十.2 的别名写法，重导出告警应清零。

`geo` 的现状与本节的差距逐条列在 `_dev/gio-audit/README.md`（A 档 9 条、
B 档 7 条、C 档 10 条），改造按那份报告的第七节顺序推进。

---

## 十一、改造流程与验收

分三档推进，每档单独验证、单独交付：

| 档 | 内容 |
|---|---|
| A | 实测缺陷：除零、掩膜、缺失、校验缺失、错误文案、性能瓶颈。先给问题清单，再动手 |
| B | 命名与文档：`_x_`、`Base`、方法名小写、模块说明一句话、文档与实现对齐 |
| C | 语义与常量：缺失值语义、`axis` 语义、常量进 `static`/`env`、向量化 |

验收清单（每档都跑一遍）：

- [ ] 模块说明均为一句话
- [ ] 算法文件无 `from ..core` / `from scipy`
- [ ] 基类带 `Base`，具体类不带
- [ ] 私有方法 `_x_`，私有属性 `_x`
- [ ] 模板方法统一
- [ ] 无常量硬编码，`static` / `env` 分工正确
- [ ] 异常类型与文案符合 §七
- [ ] 公开函数为薄函数，文档四段齐全
- [ ] 数值回归逐位一致（rtol=0，atol ≤ 1e-15 量级）
- [ ] IO / 数据结构型包改用 §十.5 的清单：读写一致性、连调一致性、只读源、边界
- [ ] 缺陷复测逐条通过
- [ ] `py_compile` 通过、`pyflakes` 无新增告警、`BOM=False`、`CRLF=0`
- [ ] 不留备份文件、不留临时脚本

---

## 十二、climet 自身偏差（已闭合，2026-12-19）

1. **模板方法名统一为 `calculate()`**：`et0`（`ET0Base`、`ETPenmanMonteith`）与 `meindex`（`MoistureIndexBase`）的 `cal()` 已改名，公开层 `climet/et0.py`、`climet/index.py` 的调用点同步。
2. **`ETPenmanMonteith` 改为继承 `ET0Base`**：复用 `_calc_` + `calculate` 模板，`__init__` 仍走自己的广播对齐 `_align_()`，不调用 `ET0Base._prepare_`——PM 没有计算轴参数，轴向准备与二维展开对它不适用。
3. **`cmana.Permutation` 构造传参**：`test`/`method`/`n_sim`/`seed` 移入 `__init__`，校验下沉到 `_check_()`，`calculate()` 无参；`climet/diagnosis.PValue` 同步改为构造传参。
4. **`utils.DataPreparation` 保留原名**（本轮曾改名 `DataPreparationBase`，已回退）：它只有 `__init__`/`sum_scale`/`convolve`，没有模板方法；只有 `IndicesBase` 继承它，`ET0Base` 与 `clindex` 的尺度累积都是直接实例化。属工具类而非抽象基类，命名口径见 §三 补充第 4 条。
5. **`palmer.Palmers` 覆盖 `calculate()`**：多指数的逐字段还原写在子类，返回 `namedtuple('Palmers', ['PDSI', 'PHDI', 'PMDI', 'Z'])`（与 `TVDI`、`PValue` 一致，`_asdict()` 可退回字典）；`PalmerBase.calculate()` 只还原单数组，不再做 `isinstance(..., dict)` 分支；`_z_series_` 里只写不读的 `self._k` 已删除。

验证口径：20 项数值回归（SPEI/SPI/PAP/PCI/RMI/SWAP/CWDI/Palmers/scPDSI、PM/Thornthwaite/Hargreaves、MannKendall/Pettitt/SNHT/Buishand×4/PValue）改动前后逐位一致（atol=0，NaN 位置一致），Palmers 的字段名与 scPDSI 的返回结构不变。

---

## 十三、按本模板待改造的包

| 包 | 现状 | 差距 |
|---|---|---|
| `arrmt` | 已整理（`arrays.py` 底座、依赖入口、一句话说明） | 无 `static.py`（常量已进 `env.Arrmt`）；类已有 `Base` |
| `climet` | 参照实现（§十二 5 处偏差已闭合） | 无 |
| `spmis` | 函数为主，`variogram.py` 吸收了 `krige/`、`poly.py`；A/B/C 三档已闭合（缺陷与异常文案、模块说明一句话、`SpatialMeasure`、`GCV` 具名元组、公开层文档四段与 `Returns` 对齐、`static.py` 收数值常数、跨包深导入归口到包入口） | 无类模板：插值的模板方法是 `_fit_` 对应 `_calc_`、`predict_region`/`predict_xys` 对应 `calculate`；数值常数进 `static.py`、运行期可调进 `env.Interp`；`MODELS` 保留在 `variogram.py`（函数登记表而非数值常数，移出会与模型函数循环导入）；`meatran` 的旧名兼容壳已随 `carto` 改造删除 |
| `interp` | 函数为主 | 同上 |
| `rsidx` | 已按 §一~§九 改造：`static.py`/`utils.py` 拆分、公开层改包 `gma/rsvi/`、17 个指数公开并按标准定义去重 | 无 |
| `carto` | 制图核心全部下沉 `_algos/carto`，公开层只留 `inres`、`plot` 两个入口；A/B/C 三档已闭合（`raster` 两处失效 `dtypes` 引用、`eval` 换 `MAP_APPS` 登记表、`PlotError` 三段式、`exPath` 比较改 `operator`、4 处文档失效指向改指 matplotlib、公共类补英文文档） | 无类模板（绘制参数不设 `static.py`）；两处登记例外见下 |
| `geo` | 驱动封装与数据访问，公开入口 `gio`、`driver`；按 §十 的 IO 口径审计完毕 | 依赖入口在 `base.py` 而非包入口；无 `static.py`；无 `GeoError` 基类；`tran_opts = {}` 被写入 `dim`（实测污染）；公开层直导类名。逐条见 `_dev/gio-audit/README.md` |

`rsidx` 的落地结构：

```
gma/
├── rsvi/
│   ├── __init__.py             from . import index
│   └── index.py               17 个指数薄函数（NDVI/NDBI/NDWI/MNDWI/NDMI/
│                              CIRedEdge/CIGreen/CI/CRI/GI/BRI/SAVI/EVI2/EVI/
│                              VSWI/CMI/TVDI）
└── _algos/rsidx/
    ├── __init__.py             仅依赖
    ├── static.py               NODATA、EVI_*、EVI2_*、SAVI_L
    ├── utils.py                _safe_div_、VIDataPreparationBase
    ├── norvi.py                NormalizedDifference、SimpleRatio、IndexDifference、
    │                           SoilAdjustedVegetation、TwoBandEnhancedVegetation、
    │                           EnhancedVegetation、ChlorophyllIndex、
    │                           ChlorophyllReflectanceIndex
    └── recalvi.py              VegetationSupplyWaterIndex、TemperatureVegetationDrought
```

类与公开函数的对应（同式不同波段次序的指数共用一个具体类，薄函数只负责传对次序）：

| 公开函数 | 具体类 | 公式 | `calculate()` 返回 |
|---|---|---|---|
| `NDVI` / `NDBI` / `NDWI` / `MNDWI` / `NDMI` / `CIRedEdge` / `CIGreen` | `NormalizedDifference` | (data1 − data0) / (data1 + data0) | array |
| `GI` / `BRI` | `SimpleRatio` | 分子 / 分母 | array |
| `CMI` | `IndexDifference` | data0 − data1 | array |
| `SAVI` | `SoilAdjustedVegetation` | (1 + l)(nir − red) / (nir + red + l) | array |
| `EVI2` | `TwoBandEnhancedVegetation` | 2.5(nir − red) / (nir + 2.4red + 1) | array |
| `EVI` | `EnhancedVegetation` | 2.5(nir − red) / (nir + 6red − 7.5blue + 1) | array |
| `CI` | `ChlorophyllIndex` | nir / red_edge − 1 | array |
| `CRI` | `ChlorophyllReflectanceIndex` | 1 / green − 1 / red_edge | array |
| `VSWI` | `VegetationSupplyWaterIndex` | ndvi / lst | array |
| `TVDI` | `TemperatureVegetationDrought` | 分桶干湿边拟合 | namedtuple（底座不做维度还原，直接由 `_calc_` 返回，无需覆盖 `calculate()`） |

同式复名只留最合适的名字，被删的写法：`VI`（同 `NDVI`）、`NDSI`（同 `MNDWI`）、`CAI`（同 `CIRedEdge`）、`SI`（同 `NDMI` 的旧名）。

`spmis` 的落地结构（`spmis` ↔ `smc`，包名不对应属历史命名，不做结构迁移）：

```
gma/
├── smc/
│   ├── __init__.py             from . import extraction, interp, query
│   ├── extraction.py           extract_values、zonal_statistics
│   ├── interp.py               9 个插值薄函数（b_spline/idw/kriging/natural_neighbor/
│   │                           nearest/rbf/trend/anusplin）
│   └── query.py                coord_transform、calculate_distance、calculate_area
└── _algos/spmis/
    ├── __init__.py             仅依赖（含 VirtualRasterDataset 等跨包类型的唯一取用口）
    ├── static.py               EARTH_RADIUS、_MB/_FLOAT_BYTES、_STPS_*、_KNOT_*、_VAR_WT_*
    ├── prepare.py              输入整理：init_points、init_points_and_values、init_boundary
    ├── extraction.py           提取与分区统计（DEFAULT_AGG）
    ├── meatran.py              量算纯函数 + SpatialMeasure（旧名 Miscellaneous 兼容壳）
    ├── variogram.py            半变异模型、MODELS 登记、参数校验与实验变差函数
    ├── thinplate.py            薄板样条：径向基、球面核、节点筛选、TPSFit、GCV
    └── interp.py               四种基类 + 9 个具体方法与 interpolate_by 调度
```

`spmis` 的口径补充：

- 插值没有 `calculate()`，模板方法是 `_fit_` 对应 `_calc_`、`predict_region`/`predict_xys` 对应 `calculate`；
- 函数型模块（`meatran`、`variogram`、`thinplate`、`prepare`）的算法函数用 plain 名，只有单模块实现细节用 `_x_`；
- `MODELS` 是"名称 → (模型函数, 参数名)"的登记表，不是数值常数，留在 `variogram.py`。

`carto` 的落地结构：

```
gma/
├── carto/
│   ├── __init__.py             from . import inres, plot
│   ├── inres.py                内置资源：WorldLayer、WorldDataset、MarkerPath、
│   │                           Composs、ScaleBar（实例与名表别名）
│   └── plot.py                 制图入口：MapFrame、GeometryStyles、TextStyles
└── _algos/carto/
    ├── __init__.py             仅依赖（matplotlib 别名 + core/geo/arrmt/spmis 取用口）
    ├── appearance.py           指北针、比例尺、MapAppearance、名表与 MAP_APPS 登记表
    ├── grid.py                 经纬网：Graticule、GraticuleTick、GraticuleLabel、GraticuleOutline
    ├── layout.py               地图框：MapFrameBase、MapFrame
    ├── raster.py               栅格绘制：PlotRasterBase、PlotRaster
    ├── resources.py            内置世界底图与标记路径：MarkerPath、WorldLayer、WorldDataset
    ├── styles.py               样式表：HandleStyles、StylesBase、GeometryStyles、TextStyles
    ├── utils.py                绘图基础件：GeoAxes、PlotText、PlotMarkerStyle、各 Collection
    └── vector.py               矢量绘制：PlotVectorBase、PlotVector
```

`carto` 的两处登记例外：

1. **类再导出**（全库唯一）：`gma/carto/plot.py` 里 `MapFrame = _lt.MapFrame`、`GeometryStyles = _st.GeometryStyles`、`TextStyles = _st.TextStyles`。§九 的"公开层不导入类名"针对函数型包；`carto` 的对外单位就是类（用户要 `MapFrame(...)` 构造并调用其方法），因此按类再导出处理，对象 `__module__` 仍指向 `_algos.carto`；
2. **`MAP_APPS` 登记表**：`{"名字": 外观类}`，供 `add_appearance` 用字符串取用；它不是数值常数（故不设 `static.py`），也不是公开函数，留在 `appearance.py` 末尾。`add_appearance` 同时接受名字、外观类与外观实例；传实例时内部 `copy.copy`，避免多张地图共享 `_mf`/`_loc`/`_size`。外观类不在导入期实例化，以免把 `env.Carto` 配置固化在模块导入时。

`carto` 的三处口径补充：

1. **`pixel.zoom_limit` 只在 `env.Carto['raster']` 定义**：`raster.py` 直接取值，不再写 `8000000` 兜底字面值；`geo/dataset.py` 的同名兜底待下一轮收敛；
2. **`MarkerPath` 是标记形状名表**：`Flower`、`Gear`、`Heart`、`Infinity`、`Pin`、`Spiral`、`Star` 为类（各自 `__init__` 收自己的形状参数），名表本身与 `Composs`/`ScaleBar` 同构（`@const` 实例）；形状类继承 `MarkerPathBase`（即 `PlotMarkerStyle` 子类），实例既是合法 matplotlib marker 又暴露 `.vertices`/`.codes`，`str`/`repr` 给出成员名，`__eq__`/`__hash__` 按几何量，故同参数实例在样式表里合并成一组；`size`/`rotate` 在基类，路径按 `max|v|` 归一后乘 `size`、再逆时针旋转，matplotlib 绘制时再缩放到 marker 框；
3. **`MARKERS` / `register_marker`**：`{"类名": 形状类}`，由名表派生，`to_marker_obj` 认名字时先查它，命中则按默认参数构造，未命中落回 matplotlib；与 `MAP_APPS`/`register_appearance` 同签名口径；
4. **标记样式不改第三方类**：`to_marker_obj` 返回 `PlotMarkerStyle`（`MarkerStyle` 子类，`str`/`repr` 给出标记名，供样式表分组与图例标签），传入的 `MarkerStyle` 就地改类，不修改 matplotlib 的全局类；`MarkerPathBase` 本身已是 `PlotMarkerStyle`，走首分支直接返回，不会被就地改类。


