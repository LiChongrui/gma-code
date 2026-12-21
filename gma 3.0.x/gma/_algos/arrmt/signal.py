# -*- coding: utf-8 -*-
'''
信号平滑：滑动平均与 Savitzky-Golay 滤波。
'''

from . import np, error, _sg, to_numeric_array, _unmask_values_, axes_init

class SmoothBase:

    def __init__(self, data, window_size, times = 1, edge_mode = 'interp', axis = None):
        '''初始化 平滑参数'''
        self._data, self._axes = axes_init(_unmask_values_(to_numeric_array(data)),
            axis)

        if isinstance(window_size,
            (int, np.integer)) is False or window_size < 3 or window_size % 2 != 1:
            raise error.ParameterError(
                f'The smoothing window size must be a positive odd '
                f'integer not less than 3! Set ' f'value: {window_size}!')

        # 窗口不能超过任一平滑轴的长度，超出时取不超过该长度的最大奇数
        axis_lengths = [self._data.shape[ax] for ax in self._axes]
        max_window_size = min(axis_lengths)
        if max_window_size % 2 == 0:
            max_window_size -= 1
        if max_window_size < 3:
            raise error.ParameterError(
                f'The smoothing axis requires at least 3 elements! '
                f'Set length: {min(axis_lengths)}!')

        self._window_size = min(int(window_size), max_window_size)

        if isinstance(times, (int, np.integer)) is False or times < 1:
            raise error.ParameterError(
                f'The smoothing times must be a positive integer! '
                f'Set value: {times}!')

        self._times = int(times)

        modes = ['mirror', 'nearest', 'wrap', 'interp']
        if edge_mode not in modes:
            raise error.ParameterError(errors = edge_mode, all_sels = modes)

        self._edge_mode = edge_mode

class Smooth(SmoothBase):
    '''数据平滑（滤波）。'''
    def __init__(self, data, window_size, times = 1, edge_mode = 'interp', axis = None):
        super().__init__(data, window_size, times, edge_mode, axis)

    def _smooth_base_(self, polyorder = 2, delta = 1):
        '''基础平滑'''
        if isinstance(polyorder, (int, np.integer)) is False or polyorder < 0:
            raise error.ParameterError(f'The polynomial order must be a non-negative '
                f'integer! Set value: {polyorder}!')

        if polyorder >= self._window_size:
            raise error.ParameterError(f'The polynomial order must be less than the '
                f'window size ' f'({self._window_size})! Set ' f'value: {polyorder}!')

        if np.isnan(self._data).sum() == self._data.size:
            return np.full(self._data.shape, np.nan)

        sm_data = self._data

        mode = self._edge_mode
        if mode == 'interp' and np.isnan(sm_data).any():
            # interp 模式的边缘多项式拟合不接受缺失值，退回 nearest 并让缺失沿窗口传播
            mode = 'nearest'

        # 多轴时逐轴平滑，一维输入只有一根轴，与逐轴循环前的行为一致
        for ax in self._axes:
            for i in range(self._times):
                sm_data = _sg.savgol_filter(sm_data, self._window_size, polyorder,
                                            delta = delta,
                                            mode = mode, axis = int(ax))
        return sm_data

    def savitzky_golay(self, polyorder = 2, delta = 1):
        '''【Savitzky-Golay】。利用 SavitzkyGolay 方法对数据进行平滑。'''
        sg_data = self._smooth_base_(polyorder, delta)

        return sg_data

    def moving_average(self):
        '''【滑动平均】平滑。'''
        ma_data = self._smooth_base_(1, 1)

        return ma_data
