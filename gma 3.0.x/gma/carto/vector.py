# -*- coding: utf-8 -*-

from . import (Layer, Feature, Geometry, np, pd, error, create_ext, tools, env)

from .utils import polygon_list_to_points, line_list_to_points, point_list_to_points
from .styles import GeometryStyles, HandleStyles, TextStyles

VECTOR_STYPE_NAME = ["features", "labels"]
VECTOR_DATA_NAME = ['polygons', 'lines', 'points', 
                    'polygon_keys', 'line_keys', 'point_keys']

class PlotVectorUtils:

    def __init__(self, map_frame, **kwargs):

        self._mf = map_frame
        self.geom_colls = []
        self.legends = []
        self.labels = []

    def _gen_opt_info_(self, items):

        features = []
        polygons, lines, points = [], [], []

        for ft in items:
            if ft.geom.is_empty():
                continue
            features.append(ft)
            geom_base = ft.geom.to_geom_base()
            polygons.append(geom_base.get('Polygon', np.nan))
            lines.append(geom_base.get('LineString', np.nan))
            points.append(geom_base.get('Point', np.nan))

        opt = pd.DataFrame(index = range(len(features)), 
                           columns = VECTOR_STYPE_NAME + VECTOR_DATA_NAME, 
                           dtype = 'object')

        opt.loc[:, 'features'] = features
        opt.loc[:, "labels"] = ''

        opt.loc[:, 'polygons'] = polygons
        opt.loc[:, 'lines'] = lines
        opt.loc[:, 'points'] = points

        return opt    

    def _gen_plot_item_(self, item):

        ly_crs = item.crs
        if ly_crs == '':
            raise error.PlotError('The item has no coordinate system.')

        mf_crs = self._mf.crs
        if ly_crs == mf_crs:  # 坐标系相同
            ly_ext = create_ext(*item.bounds, ly_crs)
            mf_ext = self._mf._frame

            if mf_ext.contains(ly_ext):
                pass
            else:
                item = item.intersection(mf_ext)    
        elif ly_crs.central_longitude == mf_crs.central_longitude:
            item = item.intersection(self._mf._world)
            item = item.to_crs(mf_crs)
        else:
            ly_ext = create_ext(*item.bounds, ly_crs)
            mf_bou = self._mf._world.intersection(ly_ext)

            # self.test_bou = mf_bou

            item = item.intersection(mf_bou)
            item = item.to_crs(mf_crs)

        return item
    
    def _get_legend_items_(self, **kwargs):

        gtypes = ['polygon', 'line', 'point']

        handles, labels = [], []
        style = getattr(self, '_geom_style', None)
        if style is None:
            return handles, labels
        
        legend_style = HandleStyles(style)
        
        for gtype in gtypes:

            key = f'{gtype}_keys'
            if self.info[key].isna().any():
                continue
            
            ## 样式表包含的所有 handles
            st_handles = getattr(legend_style, f'{gtype}s')()

            ## 匹配样式表和 label
            for (k), data in self.info.groupby(key):

                sel_all_handles = st_handles[k]
                l = len(sel_all_handles)

                ##### 如果长度不一样，需要统一一下
                sel_labels = data.iloc[:l]['labels'].to_list()
                sel_handles = sel_all_handles[:len(sel_labels)]

                labels += sel_labels
                handles += sel_handles  

        self._legend_style = legend_style

        return handles, labels
    
    def _remove_labels_(self):
        for labels in self.labels:
            for label in labels:
                label.remove()
        self.labels = []

    def _remove_legends_(self):
        if self.legends:
            for ax, legend in self.legends:
                ax.remove()
        self.legends = []        

    def _remove_colls_(self):
        for coll in self.geom_colls:
            coll.remove()
        self._remove_legends_()
        self._remove_labels_()
        self.geom_colls = []

    def __str__(self):
        return f'<{self.__class__.__name__}:{self.name}>'
    
    def __repr__(self):
        return self.__str__()
    
class PlotVector(PlotVectorUtils):
    '''An object for plotting raster.'''

    def __init__(self, vector, map_frame, **kwargs):
        '''
        Add a discrete dataset to the map frame.

        Parameters
        ----------
        raster: A gma Dataset.
            A raster object to be added to this map frame.

        map_frame: A gma MapFframe.
            A MapFframe object to plot.     

        '''

        super().__init__(map_frame, **kwargs)

        if isinstance(vector, Layer):
            self.name = vector.name
            self._vector = self._gen_plot_item_(vector)
            self.bounds = self._vector.bounds
        else:
            if isinstance(vector, Feature):
                feature = vector.copy()
                geom = self._gen_plot_item_(feature.geom)
                self.name = f'Feature-{geom.gtype}'
                feature.set_geom(geom)
            elif isinstance(vector, Geometry):
                geom = self._gen_plot_item_(vector)
                self.name = f'Geometry-{geom.gtype}'
                feature = Feature(geom)
            else:
                raise error.PlotError('Please enter a gma Layer, Feature or Geometry.')
            self._vector = [feature]
            self.bounds = geom.bounds
        self.info = self._gen_opt_info_(self._vector)
        
    def _get_labels_(self, labels = None, fields = None, connector = ''):

        '''获取标注'''
        if labels is None:
            if fields is None:
                return self.info['labels']
            
            fields = tools.keep_iterable(fields)
            labels = []

            for ft in self.info['features']:
                ft_labels = [ft[f] for f in fields]
                label = connector.join(ft_labels)
                labels.append(label)
        else:
            labels = tools.resize_items(labels, len(self.info), True)

        self.info['labels'] = labels

        return labels

    def plot(self, style = None, **kwargs):
        '''
        Add a map vector(Layer/Feature/Geometry) to this map frame.

        **Optional
        ----------
        style = None or styles.GeometryStyles. Default None.
            Plotting Styles. For more, see: ~styles.GeometryStyles

        **kwargs
            Other plotting parameters when style = None. For more, see:
                ~.utils.PolyCollection/LineCollection/PointCollection.

        Returns
        -------
        list of PolyCollection/LineCollection/PointCollection

        '''
        self._remove_colls_()

        def _get_vertices_codes_from_geoms_list(geoms_list, fun):
            vertices, codes = [], []
            for geoms in geoms_list:
                points, nodes = fun(geoms, 2, True)
                vertices.append(points)
                codes.append(nodes)
            return vertices, codes

        ### 生成 style（可以先检查参数配置）
        if not style:
            style = GeometryStyles(**kwargs)

        if style._ax is None:
            style._ax = self._mf.ax

        #### polygons / lines / points
        for tp, fun in zip(['polygons', 'lines', 'points'], 
                           [polygon_list_to_points, line_list_to_points, point_list_to_points]):
            opt = self.info.query(f'{tp}.notna()')

            if not opt.empty:
                colls = getattr(style, f'build_{tp}')()
                l_coll = len(colls)

                for pid, coll in colls.items():
                    i = int(pid)
                    sel = opt.iloc[i::l_coll]
                    if sel.empty:
                        break
                    vertices, codes = _get_vertices_codes_from_geoms_list(sel[tp], fun)
                    set_fun = getattr(coll, f'set_{tp}')
                    set_fun(vertices, codes)

                    self._mf.ax.add_collection(coll)
                    self.info.loc[sel.index, f'{tp[:-1]}_keys'] = pid
                    self.geom_colls.append(coll)

        self._geom_style = style
        
        return self.geom_colls

    def add_legend(self, labels = None, fields = None, connector = '', title = None, **kwargs):
        '''
        Place a legend of the vector on the map frame.

        **Optional
        ----------
        labels = str, list or None. Default None.
            Manually set the feature labels. The number should be the same as the number of layer features.
            Otherwise, the shortfall will be assigned as null. Default(None) no labels.
        
        fields = list, str or None. Default None.
            Layer field used to configure the label. If 'fields' is configured, 'label' will be disabled.
            Default(None) no labels.
        
        connector = str. Default ''.
            If 'fields' configures more than one field, the fields are connected with this symbol.

        title = str or None. Default None.
            Legend Name. Default(None) vector's name.

        **kwargs
            Other parameters passed to matplotlib.legend.Legend.
        
        Returns
        -------
        matplotlib.legend.Legend
        
        '''

        self._get_labels_(labels, fields, connector)
        handles, labels = self._get_legend_items_()
        
        legend_ax = self._mf._inset_axes_()

        base_pars = env.Carto.get('legend', {}).copy()
        base_pars['title'] = self.name if title is None else title
        base_pars.update(kwargs)

        legend = legend_ax.legend(handles, labels, **base_pars)
        self.legends.append([legend_ax, legend])

        return legend

    def add_labels(self, labels = None, fields = None, connector = '', selects = 0, 
                  family = None, color = None, weight = None, size = None, **kwargs):
        
        '''
        Add label of the vector to the map frame.

        **Optional
        ----------
        labels = str, list or None. Default None.
            Manually set the labels. The number should be the same as the number of plotted items.
            Otherwise, the shortfall will be assigned as null. Default(None) no labels.
        
        fields = list, str or None. Default None.
            Field used to configure the label. If 'fields' is configured, 'labels' will be disabled.
            Default(None) no labels.
        
        connector = str. Default ''.
            If 'FieldName' configures more than one field, the fields are connected with this symbol.
            
        selects = list or int. Default 0.
            If there are multiple geometries in an feature. Then label in these geometry.(Sorted by
            area in descending order.)

        family = str, list or None. Default None.
            The font of the label. If it is a list, assign a different font to each label.
            Default(None) matplotlib.pyplot.rcParams['font.family']

        color = str, list, tuple or None. Default None.
            The label color. If it is a list, assign a different color to each label. If None,
            a random color will be generated. Default(None) matplotlib.pyplot.rcParams['text.color']

        weight = str, list, tuple or None. Default None.
            A numeric value in the range 0-1000 or one of 'ultralight', 'light', 'normal', 'regular', 
            'book', 'medium', 'roman', 'semibold', 'demibold', 'demi', 'bold', 'heavy',
            'extra bold', 'black'. Default(None) matplotlib.pyplot.rcParams['font.weight']     
        
        size = float or list. Default None.
            The font size of the label. If it is a list, assign a different font size to each label.
            Default(None) matplotlib.pyplot.rcParams['font.size']    

        **kwargs:
            Other parameters passed to matplotlib.text.Text.
            
        Returns
        ----------
        list of matplotlib.text.Text.

        '''  
        # self._remove_labels_()

        labels = self._get_labels_(labels, fields, connector)

        selects = tools.IterList(selects)

        base_pars = env.Carto.get('label', {}).copy()
        base_pars.update(kwargs)

        style = TextStyles(family = family, color = color, weight = weight, size = size, 
                           **base_pars)
        
        self._label_style = style

        def _sum_geoms_(d):
            geoms, stats = [], []

            geom_list = d['polygons']
            if isinstance(geom_list, list):
                geoms += geom_list  
                stats += [geom.get_area() for geom in geom_list]

            geom_list = d['lines']
            if isinstance(geom_list, list):
                geoms += geom_list  
                stats += [geom.get_length() for geom in geom_list]

            geom_list = d['points']
            if isinstance(geom_list, list):
                geoms += geom_list  
                stats += [0] * len(geom_list)
            geoms = [geoms[i] for i in np.argsort(stats)[::-1]]

            return geoms
        
        def _add_text_(label, geoms, select, pl_kwargs):
            txs = []
            select = tools.keep_iterable(select)
            for sid in select:
                if sid >= len(geoms):
                    continue
                geom = geoms[sid].centroid() #point_on_surface()
                xy = geom.to_points()[0][0]
                tx = self._mf.ax.annotate(label, xy, **pl_kwargs) 
                txs.append(tx)
            return txs
        
        for i, d in self.info.iterrows():
            label = d['labels']
            pl_kwargs = style[i]
            geoms = _sum_geoms_(d)
            select = selects[i] # 

            txs = _add_text_(label, geoms, select, pl_kwargs)
            self.labels.append(txs)

        # self._mf._autoscale_()

        return self.labels

