# -*- coding: utf-8 -*-
'''栅格绘制：裁剪、重采样与调色板。'''

from . import (warnings, Dataset, np, plt, cor, env, error, tools, dtypes,
               raster_translate)
## 备查：同 vector.py 的 VECTOR_STYPE_NAME 与 VECTOR_DATA_NAME，
##       同一常量只在一处定义，此处保留原写法备查
# VECTOR_STYPE_NAME = ["features", "labels"]
# VECTOR_DATA_NAME = ['polygons', 'lines', 'points',
#                     'polygon_keys', 'line_keys', 'point_keys']


class PlotRasterBase:

    '''栅格绘制基类：裁剪与重采样。'''
    def __init__(self, map_frame, **kwargs):

        self._mf = map_frame
        self.image = None
        self.legends = []

    def _remove_(self):
        '''移除本图层的图像与图例。'''
        for legend_ax, _ in self.legends:
            legend_ax.remove()
        self.legends = []

        if self.image is not None:
            self.image.remove()
            self.image = None

    def _set_resample_xy_size_(self, vf_pars, x_size, y_size, win_bounds = None,
        win_crs = None):

        '''把绘制范围收到交集窗口，窗口自身超限时才按比例缩小。'''
        ### 只画窗口时先限制输出范围，避免整幅重采样后再裁掉大半
        if win_bounds is not None:
            vf_pars['output_bounds'] = list(win_bounds)
            if win_crs:
                vf_pars['output_bounds_crs'] = win_crs

        pixel_zoom_limit = env.Carto['raster']['pixel.zoom_limit']
        if x_size * y_size <= pixel_zoom_limit:
            return

        scale = x_size / y_size
        new_size_y = int((pixel_zoom_limit / scale) ** 0.5)
        new_size_x = int(new_size_y * scale)
        vf_pars['xy_size'] = [new_size_x, new_size_y]

    def _gen_plot_item_(self, item, bands = None):

        '''按地图范围裁剪并重采样栅格。'''
        pars, vf_pars = {}, {}

        all_bands, rows, columns = item.shape

        if bands is None:
            if all_bands not in [1, 3, 4]:
                vf_pars['src_bands'] = [1]
        else:
            sel_bands = item._get_sel_bands_(bands)
            vf_pars['src_bands'] = sel_bands
            if len(sel_bands) not in [1, 3, 4]:
                raise error.ParameterError(f'Only 1, 3 or 4 bands can be plotted as an '
                    f'image. ' f'Got {len(sel_bands)} band(s) ' f'after selection. '
                    'Select 1, 3 or 4 bands with ' 'the `bands` parameter.')

        it_crs = item.crs
        if it_crs == '':
            self._set_resample_xy_size_(vf_pars, columns, rows)
            if vf_pars:
                item = raster_translate(item, tr_type = 'warp', **vf_pars)
        else:
            # 1.确定绘图数据可绘制范围
            ext_ly = item.extent()
            ext_bou = ext_ly[0].geom

            mf_crs = self._mf.crs

            if it_crs == self._mf.crs:
                d_world = self._mf._world
            else:
                d_world = self._mf._world.to_crs(it_crs)
                vf_pars['dst_crs'] = mf_crs

            d_plot_bou = ext_bou.intersection(d_world)
            if d_plot_bou.is_empty():
                raise error.ParameterError('The raster has no data within the plotting '
                    'range. ' 'Its extent does not overlap ' 'the map frame bounds. '
                    'Enlarge the map frame bounds ' 'or use another raster.')

            # 2 裁剪
            if not d_world.contains(ext_bou):
                pars['cutline'] = d_plot_bou.to_str()
                pars['cutline_crs'] = it_crs
                pars['crop_to_cutline'] = True

            nodata = item.nodata
            if nodata is None:
                vf_pars['dst_nodata'] = dtypes.get_numpy_dtype_range(
                    item.dtype.to_np_dtype())[0]
            else:
                vf_pars['src_nodata'] = nodata
                vf_pars['dst_nodata'] = nodata

            # 3 重采样
            ## 3.1 确定绘制范围内数据量是否超限
            ##     整幅入框时按整幅行列数判断；只画窗口时先收到窗口范围，按窗口原生行列数判断
            if d_world.contains(ext_bou):
                self._set_resample_xy_size_(vf_pars, columns, rows)
            else:
                ext_b = ext_bou.bounds
                win_b = d_plot_bou.bounds
                if ext_b[2] > ext_b[0] and ext_b[3] > ext_b[1]:
                    win_c = columns * (win_b[2] - win_b[0]) / (ext_b[2] - ext_b[0])
                    win_r = rows * (win_b[3] - win_b[1]) / (ext_b[3] - ext_b[1])
                else:
                    win_c, win_r = columns, rows
                ### 输出范围按目标坐标系给出：-te 本就以目标坐标系解释，
                ### 用源坐标系的窗口在带本初子午线偏移的坐标系里会绕圈，
                ### 被 GDAL 缩成一列
                self._set_resample_xy_size_(vf_pars, win_c, win_r,
                    self._mf._frame.bounds, mf_crs)

            if vf_pars:
                temp_ds = raster_translate(item, driver = 'VRT', tr_type = 'warp',
                    **vf_pars)
                item = raster_translate(temp_ds, tr_type = 'warp', **pars)

        return item

    def _get_palette_pars_(self, cmap = None):
        '''根据数据生成调色板！'''
        ## 步骤1：先初始化色带
        pars = env.Carto.get('image', {}).copy()

        if cmap is None:
            if len(self._raster) == 1:
                cmap = self._raster.get_palette()
            if cmap is None:
                cmap = plt.rcParams['image.cmap']
                palette = plt.get_cmap(cmap)
            else:
                vmin, vmax = dtypes.get_numpy_dtype_range(
                    self._raster.dtype.to_np_dtype())
                pars['vmin'] = vmin
                pars['vmax'] = vmax
                palette = cmap

        elif isinstance(cmap, str):
            palette = plt.get_cmap(cmap)
        elif isinstance(cmap, cor.Colormap):
            palette = cmap
        else:
            palette = cor.ListedColormap(tools.keep_iterable(cmap))

        pars['cmap'] = palette

        return pars

    def __repr__(self):
        return self.__str__()

    def __str__(self):
        return f'<{self.__class__.__name__}:{self.name}>'

class PlotRaster(PlotRasterBase):
    '''An object for plotting raster.'''

    def __init__(self, raster, map_frame, bands = None):
        '''
        Add a discrete dataset to the map frame.

        Parameters
        ----------
        raster: A gma Dataset.
            A raster object to be added to this map frame.

        map_frame: A gma MapFrame.
            A MapFrame object to plot.

        Optional
        --------
        bands = int, list or None. Default None.
            The band ID to be plotted. For multi-band data, only 1, 3 (RGB), and 4
            (RGBA) bands are supported for selection. Duplicate bands will only keep
            one. Default is the first four bands.
        '''
        super().__init__(map_frame)

        if isinstance(raster, Dataset):
            pass
        else:
            raise error.LayerError(f'Only a gma Dataset can be added as a raster '
                f'layer. ' f'Got {type(raster).__name__}. '
                'Open the raster into a gma ' 'Dataset before plotting.')
        self.name = raster.name
        self._raster = self._gen_plot_item_(raster, bands)
        self.bounds = self._raster.bounds

    def plot(self, cmap = None, **kwargs):

        '''
        Plot the raster onto the map frame.

        Optional
        --------
        cmap = str, list, matplotlib.color.Colormap or None. Default None.
            color map. For more, see matplotlib.color.Colormap. Note:
                1. If CMap is a list, the list must be in the format (R, G, B),(R, G, B,
                A) or HEX colors!
                    Otherwise, create your own matplotlib cmap!
                2. If the input dataset has a color table, do not configure CMap,
                otherwise the dataset color table will be ignored. Color priority: CMap
                > ColorTable.

        **kwargs
            Other parameters passed to matplotlib.image.AxesImage.

        Returns
        --------
        matplotlib.image.AxesImage.
        '''

        extent, plot_data = self._raster._to_plot_data_()

        base_pars = self._get_palette_pars_(cmap)
        base_pars['extent'] = extent

        if 'vmin' not in base_pars:
            vmin, vmax = np.nanmin(plot_data), np.nanmax(plot_data)
            base_pars['vmin'] = vmin
            base_pars['vmax'] = vmax

        base_pars.update(kwargs)

        ### 图像默认层级低于面/线，抬到同一层，叠放次序按添加顺序
        if base_pars.get('zorder') is None:
            base_pars['zorder'] = 1

        self.image = self._mf.ax.imshow(plot_data, **base_pars)

        return self.image

    def add_legend(self, loc = (0, 0), xsize = 0.1, ysize = 0.4, title = None,
        **kwargs):
        '''
        Place a legend of the raster on the map frame.

        Optional
        --------
        loc = tuple of float. Default (0, 0).
            Legend location in map frame, (x, y) ranging from 0 to 1

        xsize = float. Default 0.1.
            Legend width in map frame.

        ysize = float. Default 0.4.
            Legend height in map frame.

        title = str or None. Default None.
            Legend Name. Default(None) raster's name.

        **kwargs
            Other parameters passed to matplotlib.colorbar.Colorbar.

        Returns
        --------
        matplotlib.colorbar.Colorbar
        '''
        if self.image is None or self._raster.shape[0] in [3, 4]:
            warnings.warn('Only single band raster can add legend!')
            return

        legend_ax = self._mf._inset_axes_(bounds = (loc[0], loc[1], xsize, ysize))
        legend_ax.set_axis_on()

        kwargs['cax'] = legend_ax
        cbar = plt.colorbar(self.image, **kwargs)
        self.legends.append([legend_ax, cbar])

        if title is None:
            title = self.name

        legend_ax.set_title(title)

        return cbar

