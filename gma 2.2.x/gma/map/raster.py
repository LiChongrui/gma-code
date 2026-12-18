# -*- coding: utf-8 -*-

from .base import (DataSet, np, pd, cor, plt, tools, env, error, dtype,
                   GMARasterTranslate)

from . import adjust, utils, cltbase

class PlotRasterUtils:
    '''通用数据集绘制'''
    
    def __init__(self, GMADataSet, BaseMapProj, WorldFeature, Axes, Bands = None, 
                 ForcedZoom = True, OnlyForPreview = False, **kwargs):
        
        if isinstance(GMADataSet, DataSet):
            self.GMADataSet = GMADataSet
        else:
            raise error.PlotError('Please enter a gma DataSet.')
            
        self._plot_gds_name = self.GMADataSet.Name
            
        self.BaseMapProj = BaseMapProj
        self.WorldFeature = WorldFeature
        self.Axes = Axes

        # 重建栅格数据集
        self._gen_plot_item_(Bands, ForcedZoom, OnlyForPreview)

        ## 用来记录绘制信息
        self.OptInfo = pd.DataFrame(columns = cltbase.OPT_INFO_NAMES, dtype = 'object')
    
    def _get_bands_(self, bands = None):

        ds_nbands = self.GMADataSet.Bands

        if bands is None:
            if ds_nbands >= 4:
                sel_bands = [1, 2, 3, 4]
            elif ds_nbands == 3:
                sel_bands = [1, 2, 3]
            else:
                sel_bands = [1]
        else:
            sel_bands = tools.keep_iterable(bands)

        all_bands = np.arange(1, ds_nbands + 1).tolist()

        error_bands = [b for b in sel_bands if b not in all_bands]
        if error_bands:
            raise error.PlotError(errors = error_bands, all_sels = all_bands)
        
        if sel_bands == all_bands:
            return None
        
        return sel_bands
    
    def _gen_plot_item_(self, bands = None, forced_zoom = True, only_for_preview = False):

        pars, vf_pars = {}, {}

        sel_bands = self._get_bands_(bands)
        if sel_bands:
            vf_pars['src_bands'] = sel_bands

        def set_resample_xy_size(bou, xy_res):
            res_x, res_y = xy_res
            x_size = (bou[2] - bou[0]) // res_x
            y_size = (bou[3] - bou[1]) // res_y
            if x_size * y_size <= env.PlotRasterForcedZoomLimit:
                pass
            else:
                scace = x_size / y_size
                new_size_y = int((env.PlotRasterForcedZoomLimit / scace) ** 0.5)
                new_size_x = int(new_size_y * scace)
                vf_pars['xy_size'] = [new_size_x, new_size_y]

        if only_for_preview or self.GMADataSet.Projection == '':
            d_bou = self.GMADataSet.Boundary
            xy_res = self.GMADataSet.Resolution
            set_resample_xy_size(d_bou, xy_res)
            if vf_pars:
                self.GMADataSet = GMARasterTranslate(self.GMADataSet, tr_type = 'warp', **vf_pars)
        else:
            # 1.确定绘图数据可绘制范围
            ext_bou_ft = self.GMADataSet._extent_()  

            d_spat = self.GMADataSet.SpatRef
            if d_spat == self.BaseMapProj:
                d_world_feature = ext_bou_ft
            else:
                vf_pars['dst_srs'] = self.BaseMapProj.Export()
                d_world_feature = self.WorldFeature.Reproject(d_spat)

            d_plot_bou_ft = ext_bou_ft.Intersection(d_world_feature)

            if d_plot_bou_ft.IsEmpty():
                raise error.PlotError('No data within the plotting range!')

            # 2 裁剪
            if not d_world_feature.IsContains(ext_bou_ft):
                pars['cutline'] = d_plot_bou_ft.ExportGeom()
                pars['cutline_srs'] = d_spat.Export()        
                pars['crop_to_cutline'] = True

            nodata = self.GMADataSet.NoData
            if nodata is None:
                vf_pars['dst_nodata'] = dtype.get_default_nodata_value(self.GMADataSet.DataType)
            else:
                vf_pars['src_nodata'] = nodata
                vf_pars['dst_nodata'] = nodata
    
            # 3 重采样
            ## 3.1 确定绘制范围内数据量是否超限 
            d_bou = d_plot_bou_ft.Boundary
            xy_res = self.GMADataSet.Resolution
            set_resample_xy_size(d_bou, xy_res)

            if vf_pars:
                temp_ds = GMARasterTranslate(self.GMADataSet, format = 'VRT', tr_type = 'warp', **vf_pars)
                self.GMADataSet = GMARasterTranslate(temp_ds, tr_type = 'warp', **pars)
    
    def __str__(self):  
        return f'<{self.__class__.__name__}:{self._plot_gds_name}>'
    
    def __repr__(self):
        return f'<{self.__class__.__name__}:{self._plot_gds_name}>' 

    def _colortable_to_cmap_(self):
        '''从色彩映射表生成调色板！'''

        if self.GMADataSet.Bands == 1:
            color_table = self.GMADataSet.GetColorTable(1)
            if color_table:
                self._color_table = True
        else:
            color_table = {}
        
        if color_table: ## 将色彩色彩映射表转换为 matplolib 色带
            colors = np.array(list(color_table.values())) / 255
            palette = cor.ListedColormap(colors)
        else:
            palette = None

        return palette

    def _create_palette_(self, cmap = None):
        '''根据数据生成调色板！'''
        ## 步骤1：先初始化色带
        if cmap is None:      
            palette = None                
        elif isinstance(cmap, str):
            palette = plt.get_cmap(cmap) # cor.Colormap(CMap).name 
        elif isinstance(cmap, cor.Colormap):
            palette = cmap
        else:
            palette = cor.ListedColormap(tools.keep_iterable(cmap))

        ## 步骤2：更新色带
        self._color_table = False
        if palette is None: # 波段只有一个且调色板未配置
            palette = self._colortable_to_cmap_()
            
        if palette is None:
            palette = plt.get_cmap()

        return palette

    def _get_plot_data_(self):
        '''获取绘图数据'''

        bou = self.GMADataSet.Boundary
        nodata = self.GMADataSet.NoData

        draw_data = self.GMADataSet.ToArray()

        if draw_data.ndim == 3:
            draw_data = np.transpose(draw_data, [1, 2, 0])

        if nodata is not None: 
            np_dt = draw_data.dtype
            if np.isfinite(nodata): 
                ### 超过数据范围的 nodata 值无法掩膜
                dvmin, dvmax = dtype.get_raster_data_range(np_dt)
                if (dvmin <= nodata <= dvmax):

                    ## 对于 unit8 来说，绘制时掩膜是没有用的，这里添加一个 alpha 波段 
                    if np_dt == np.uint8 and draw_data.shape[-1] == 3:
                        shape = list(draw_data.shape)[:2] + [1]
                        alpha = np.zeros(shape, dtype = np.uint8)
                        alpha[draw_data[:, :, [0]] != nodata] = 255
                        draw_data = np.concatenate((draw_data, alpha), axis = 2)
                        self.draw_data = draw_data

                    draw_data = np.ma.masked_values(draw_data, nodata)
            else:
                ### 只有浮点数可以用掩膜 np.nan 和 np.inf
                if np_dt.kind == 'f':
                    draw_data = np.ma.masked_invalid(draw_data)
    
        extent = [bou[0], bou[2], bou[1], bou[3]]
        
        return extent, draw_data
    
class PlotDataSet(PlotRasterUtils):
    '''绘制栅格数据集'''
    
    def __init__(self, GMADataSet, BaseMapProj, WorldFeature, Axes, Bands = None, 
                 ForcedZoom = True, OnlyForPreview = False, **kwargs):
        
        super().__init__(GMADataSet, BaseMapProj, WorldFeature, Axes, Bands, 
                         ForcedZoom, OnlyForPreview, **kwargs) 

    def _get_data_and_par_(self, cmap = None, use_data_range = None, zorder = None, **kwargs):

        kwargs['cmap'] = self._create_palette_(cmap)
        kwargs['zorder'] = utils.get_zorder(zorder)

        # 1.自动调整数据
        extent, draw_data = self._get_plot_data_()
        kwargs['extent'] = extent
        
        # 2.处理绘制范围
        if 'vmin' in kwargs or 'vmax' in kwargs:
            pass
        else:
            if use_data_range is None:
                use_dr = False if self._color_table else True
            else:
                use_dr = True if use_data_range else False

            if not use_dr:
                vmin, vmax = dtype.get_raster_data_range(draw_data.dtype)
            else:
                vmin, vmax = np.nanmin(draw_data), np.nanmax(draw_data)

            kwargs['vmin'] = vmin
            kwargs['vmax'] = vmax

        if 'interpolation' not in kwargs:
            kwargs['interpolation'] = 'none'

        if 'resample' not in kwargs:
            kwargs['resample'] = False

        return draw_data, kwargs

    def plot_discrete(self, cmap = None, use_data_range = None, zorder = None, **kwargs):

        draw_data, kwargs = self._get_data_and_par_(cmap, use_data_range, zorder, **kwargs)

        self.IM = self.Axes.imshow(draw_data, **kwargs)
  
        return self.IM
    
    def plot_classify(self, cmap = None, remap = None, method = 'Range', labels = None, zorder = None, 
                      **kwargs):

        draw_data, kwargs = self._get_data_and_par_(cmap, True, zorder, **kwargs)

        # 重分类
        if remap is None:
            pass
        else:
            palette = kwargs['cmap']

            nodata = draw_data.fill_value
            mask = draw_data.mask
            cond_list, values, avalues, s_nodata = adjust.remap_range(remap, nodata, method)

            draw_data = eval(f'np.select([{",".join(cond_list)}], [{",".join(values)}], {s_nodata})')

            # 根据重分类表数目提取颜色组成新色带
            draw_data[~np.isfinite(draw_data)] = nodata
            draw_data[mask] = nodata

            avalues = np.unique(avalues[np.isfinite(avalues)])

            if np.isfinite(nodata):
                draw_data = np.ma.masked_values(draw_data, nodata)
                avalues = avalues[avalues != nodata]
            else:
                draw_data = np.ma.masked_invalid(draw_data)

            self.data = draw_data

            # 移除 nan
            size = avalues.size
            colors = palette(np.linspace(0, 1, size))
            kwargs['cmap'] = cor.ListedColormap(colors)
            kwargs['vmin'] = avalues.min()
            kwargs['vmax'] = avalues.max()

            ### 生成图例参数以供绘制
            facecolors = utils.get_colors_in_hex(colors, size)

            if labels:
                labels = utils.get_items(labels, size)
            else:
                labels = [''] * size
        
            self.OptInfo['FaceColors'] = facecolors
            self.OptInfo['Labels'] = labels

            self.OptInfo['GeomTypes'] = 'ConRaster'

            self.OptInfo.fillna('', inplace = True)
   
        self.IM = self.Axes.imshow(draw_data, **kwargs)
  
        return self.IM
