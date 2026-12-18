# -*- coding: utf-8 -*-

from . import (Dataset, np, plt, cor, env, error, tools, dtypes, 
               raster_translate)
from .styles import GeometryStyles, HandleStyles, TextStyles

VECTOR_STYPE_NAME = ["features", "labels"]
VECTOR_DATA_NAME = ['polygons', 'lines', 'points', 
                    'polygon_keys', 'line_keys', 'point_keys']

class PlotRasterUtils:

    def __init__(self, map_frame, **kwargs):

        self._mf = map_frame
        self.image = None
        self.legends = []

    def _gen_plot_item_(self, item, bands = None):

        pars, vf_pars = {}, {}

        all_bands, rows, columns = item.shape

        if bands is None:
            if all_bands not in [1, 3, 4]:
                vf_pars['src_bands'] = [1]
        else:
            sel_bands = item._get_sel_bands_(bands)
            vf_pars['src_bands'] = sel_bands
            if len(sel_bands) not in [1, 3, 4]:
                raise error.PlotError('Only support 1, 3, 4 bands!')

        def set_resample_xy_size(x_size, y_size):

            pixel_zoom_limit = env.Carto.get('raster', {}).get('pixel.zoom_limit', 8000000)
            if x_size * y_size <= pixel_zoom_limit:
                pass
            else:
                scace = x_size / y_size
                new_size_y = int((pixel_zoom_limit / scace) ** 0.5)
                new_size_x = int(new_size_y * scace)
                vf_pars['xy_size'] = [new_size_x, new_size_y]

        it_crs = item.crs
        if it_crs == '':
            set_resample_xy_size(columns, rows)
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
                raise error.PlotError('No data within the plotting range!')

            # 2 裁剪
            if not d_world.contains(ext_bou):
                pars['cutline'] = d_plot_bou.to_str()
                pars['cutline_crs'] = it_crs       
                pars['crop_to_cutline'] = True

            nodata = item.nodata
            if nodata is None:
                vf_pars['dst_nodata'] = dtypes.get_default_nodata_value(item.dtype)
            else:
                vf_pars['src_nodata'] = nodata
                vf_pars['dst_nodata'] = nodata
    
            # 3 重采样
            ## 3.1 确定绘制范围内数据量是否超限 
            set_resample_xy_size(columns, rows)

            if vf_pars:
                temp_ds = raster_translate(item, driver = 'VRT', tr_type = 'warp', **vf_pars)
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
                vmin, vmax = dtypes.get_raster_data_range(self._raster.dtype)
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
    
class PlotRaster(PlotRasterUtils):
    '''An object for plotting raster.'''

    def __init__(self, raster, map_frame, bands = None):
        '''
        Add a discrete dataset to the map frame.

        Parameters
        ----------
        raster: A gma Dataset.
            A raster object to be added to this map frame.

        map_frame: A gma MapFframe.
            A MapFframe object to plot.     

        **Optional
        ----------
        bands = int, list or None. Default None.
            The band ID to be plotted. For multi-band data, only 1, 3 (RGB), and 4 (RGBA) bands are
            supported for selection. Duplicate bands will only keep one. Default is the first four bands.

        '''
        super().__init__(map_frame)

        if isinstance(raster, Dataset):
            pass 
        else:
            raise error.PlotError('Please enter a gma Dataset.')
        self.name = raster.name
        self._raster = self._gen_plot_item_(raster, bands)
        self.bounds = self._raster.bounds

    def plot(self, cmap = None, **kwargs):

        '''
        Add a discrete dataset to the map frame.

        **Optional
        ----------
        cmap = str, list, matplotlib.color.Colormap or None. Default None.
            color map. For more, see matplotlib.color.Colormap.
            *Note:
                1. If CMap is a list, the list must be in the format (R, G, B),(R, G, B, A) or HEX colors!
                    Otherwise, create your own matplotlib cmap!
                2. If the input dataset has a color table, do not configure CMap, otherwise the dataset
                    color table will be ignored. Color priority: CMap > ColorTable.

        **kwargs:
            Other parameters passed to matplotlib.image.AxesImage.

        Returns
        ----------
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

        self.image = self._mf.ax.imshow(plot_data, **base_pars)

        return self.image
    
    def add_legend(self, loc = (0, 0), xsize = 0.1, ysize = 0.4, title = None, **kwargs):
        '''
        Place a legend of the raster on the map frame.

        **Optional
        ----------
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
        -------
        matplotlib.colorbar.Colorbar
        
        '''
        if self.image is None or self._raster.shape[0] in [3, 4]:
            import warnings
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
    
