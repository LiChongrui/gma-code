# -*- coding: utf-8 -*-
"""分级符号化：分等、配色与区间标签。"""

from . import np, plt, cor, error


def _values_(values):

    '''把字段取值整理为浮点数组，非数值记为缺失。-> numpy.ndarray'''
    out = np.full(len(values), np.nan)
    for i, v in enumerate(values):
        try:
            out[i] = float(v)
        except (TypeError, ValueError):
            pass

    return out


def _sorted_(values, k):

    '''取升序有效值，并按唯一值数量收缩分级数。'''
    v = np.sort(_values_(values))
    v = v[~np.isnan(v)]

    if v.size == 0:
        raise error.PlotError('No numeric value is available for classification. '
                              'Check the field, or drop the records without a value first.')

    k = max(1, min(int(k), np.unique(v).size))

    return v, k


def _jenks_(v, k):

    '''Fisher-Jenks 自然断点（动态规划，内层向量化）。-> numpy.ndarray'''
    n = v.size
    s1 = np.concatenate([[0.0], np.cumsum(v)])
    s2 = np.concatenate([[0.0], np.cumsum(v ** 2.0)])

    d = np.full((k + 1, n + 1), np.inf)
    b = np.zeros((k + 1, n + 1), dtype = int)
    d[0, 0] = 0.0

    for c in range(1, k + 1):
        for i in range(c, n + 1):
            j = np.arange(c - 1, i)
            cost = (s2[i] - s2[j]) - (s1[i] - s1[j]) ** 2.0 / (i - j)
            val = d[c - 1, j] + cost
            pos = int(np.argmin(val))
            d[c, i] = val[pos]
            b[c, i] = j[pos]

    ### 回推各类起点，取相邻值中点为断点，避免断点落在样本值上
    cuts, i = [], n
    for c in range(k, 0, -1):
        i = int(b[c, i])
        cuts.append(i)
    cuts = sorted({c for c in cuts if 0 < c < n})

    breaks = [v[0]] + [(v[c - 1] + v[c]) / 2.0 for c in cuts] + [v[-1]]

    return np.array(breaks)


def breaks_(values, method = 'quantile', k = 5):

    '''
    Classify values and return the class breaks.

    Parameters
    ----------
    values: list or array.
        Numeric values to be classified. Missing values are ignored.

    **Optional
    ----------
    method = str. Default 'quantile'.
        Classification method: 'quantile' (equal count), 'equal' (equal interval)
        or 'jenks' (natural breaks).

    k = int. Default 5.
        Number of classes, at least 1. Reduced to the number of unique values when
        that is smaller.

    Returns
    -------
    numpy.ndarray. Class breaks with both ends included, length = classes + 1.

    **Note
    ----------
    When 'jenks' meets more than 2000 values, the breaks are estimated on a rank-even
    subsample of 2000 values so the cost stays bounded; the classes are then assigned
    by the estimated breaks. The subsample is deterministic, not random.

    '''

    method = str(method).lower()
    if method not in ('quantile', 'equal', 'jenks'):
        raise error.PlotError(f"Unknown classification method '{method}'. "
                              "Use one of: 'quantile', 'equal', 'jenks'.")

    v, k = _sorted_(values, k)

    if k == 1:
        return np.array([v[0], v[-1]])

    if method == 'equal':
        breaks = np.linspace(v[0], v[-1], k + 1)
    elif method == 'quantile':
        breaks = np.quantile(v, np.linspace(0.0, 1.0, k + 1))
    else:
        ## 站点过多时按秩等距抽样估断点：确定性，且比随机抽样更贴近全量分布
        if v.size > 2000:
            v = v[np.linspace(0, v.size - 1, 2000).astype(int)]
        breaks = _jenks_(v, k)

    ### 断点重复时级别自然收缩
    breaks = np.unique(breaks)
    if breaks.size < 2:
        breaks = np.array([v[0], v[-1]])

    return breaks


def classes_(values, breaks):

    '''按断点归类，缺失值记为 -1。-> numpy.ndarray'''
    v = _values_(values)
    breaks = np.asarray(breaks, dtype = float)
    idx = np.searchsorted(breaks[1:-1], v, side = 'right')
    idx = np.where(np.isnan(v), -1, idx)

    return idx.astype(int)


def colors_(k, cmap = None, edges = False):

    '''按级别从色带取色：定性色带按索引，连续色带按等分或中点。-> list of str'''
    cm = plt.get_cmap(cmap)

    ### 定性色带（条目有限、不插值）：按顺序取，第 i 级就是第 i 个色
    if isinstance(cm, cor.ListedColormap) and 1 < cm.N <= 20:
        return [cor.to_hex(cm(i % cm.N)) for i in range(k)]

    if k == 1:
        return [cor.to_hex(cm(0.5))]

    if edges:
        return [cor.to_hex(cm(p)) for p in np.linspace(0.0, 1.0, k)]

    return [cor.to_hex(cm((i + 0.5) / k)) for i in range(k)]


def labels_(breaks):

    '''把断点合并为区间文本。-> list of str'''
    edges = [f'{b:.4g}' for b in np.asarray(breaks, dtype = float)]

    return [f'{edges[i]} – {edges[i + 1]}' for i in range(len(edges) - 1)]


def groups_(values):

    '''把字段取值归并为类别，缺失记为 -1。-> (list of str, numpy.ndarray)'''
    def text(value):
        if value is None:
            return ''
        try:
            if np.isnan(value):
                return ''
        except (TypeError, ValueError):
            pass

        return str(value).strip()

    texts = [text(value) for value in values]

    counts = {}
    for t in texts:
        if t:
            counts[t] = counts.get(t, 0) + 1

    if not counts:
        raise error.PlotError('No value is available for classification. '
                              'Check the field, or drop the records without a value first.')

    levels = list(counts)

    ### 能不能整体当数值看：能则同频按数值升序，否则按文本升序（'12' 要排在 '3' 前面时选前者）
    def numeric(text):
        try:
            return float(text)
        except (TypeError, ValueError):
            return None

    nums = {t: numeric(t) for t in levels}
    if all(num is not None for num in nums.values()):
        levels.sort(key = lambda t: (-counts[t], nums[t]))
    else:
        ### 按出现次数降序、同次数按文本升序：两次调用得到同一顺序，图例不跳
        levels.sort(key = lambda t: (-counts[t], t))

    pos = {t: i for i, t in enumerate(levels)}

    return levels, np.array([pos.get(t, -1) for t in texts], dtype = int)
