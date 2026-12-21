# -*- coding: utf-8 -*-

'''文件数据库：多图层与多数据集的打开、创建与增删。'''

from . import (error, dtypes, gdata, tools, env)
from ._ffi import GeoDatabaseFfi, LayerFfi
from .base import (GIOTemporary, get_indices, get_name, open_ex,
                   randint_name, get_sel)

from .crs import CoordinateReferenceSystem
from .driver import VectorDriver, RasterDriver
from .layer import Layer, vector_translate
from .dataset import Dataset

def open_file(in_src, flag = None, allowed_drivers = None,
              open_options = None, sibling_files = None):
    '''Open any raster or vector file and return a GeoDatabase.'''
    allowed_drivers = [] if allowed_drivers is None else allowed_drivers
    open_options = [] if open_options is None else open_options
    sibling_files = [] if sibling_files is None else sibling_files
    if flag is None:
        flags = [1, 0]
    else:
        flags = [flag]

    bds = open_ex(in_src, flags, allowed_drivers, open_options, sibling_files)
    return GeoDatabase(bds)

def open_vector(in_src, name_or_id = 0, allowed_drivers = None,
                open_options = None, sibling_files = None):
    '''Open a layer of a vector file and return a Layer.'''

    allowed_drivers = [] if allowed_drivers is None else allowed_drivers
    open_options = [] if open_options is None else open_options
    sibling_files = [] if sibling_files is None else sibling_files
    flags = [1|4, 0|4]

    bds = open_ex(in_src, flags, allowed_drivers, open_options, sibling_files)
    gdb = GeoDatabase(bds)
    return gdb.get_layer(name_or_id)

def open_raster(in_src, name_or_id = 0, allowed_drivers = None,
                open_options = None, sibling_files = None):
    '''Open a dataset of a raster file and return a Dataset.'''

    allowed_drivers = [] if allowed_drivers is None else allowed_drivers
    open_options = [] if open_options is None else open_options
    sibling_files = [] if sibling_files is None else sibling_files
    flags = [1|2, 0|2]

    bds = open_ex(in_src, flags, allowed_drivers, open_options, sibling_files)
    gdb = GeoDatabase(bds)
    return gdb.get_dataset(name_or_id)

class GeoDatabase:
    '''
    A file holding one or more layers or datasets.
    '''

    def __init__(self, data = None, driver = None, out_dst = None):
        '''
        Create a database from a file, or a new empty database.

        Optional
        --------
        data = str, GeoDatabase or None. Default None.
            File to open, or an existing GeoDatabase. None for a new empty database.

        driver = str or None. Default None.
            Driver of the new database. Only used when data is None.

        out_dst = str or None. Default None.
            Output file of the new database. Only used when data is None.

        Examples
        --------
        >>> from gma import gio, sample_data
        >>> gdb = gio.open_file(sample_data.path('counties'))
        >>> print(gdb.layer_count, gdb.driver.category, gdb.layer_names)
        1 Vector ['vec_counties']
        '''

        if data is None:
            if driver is None:
                driver = env.VectorConfig.get("exchange.format", 'GPKG')
            ve_driver = VectorDriver(driver)
            ods = ve_driver._create_(out_dst)

            self._ffi = GeoDatabaseFfi(ods)
            self._options = ve_driver.creation_options

        else:
            if driver or out_dst:
                raise error.ParameterError(
                    'If data is not None, driver and out_dst can not '
                    'be set!')
            if isinstance(data, GeoDatabase):
                gdb = data._ffi
            elif isinstance(data, str):
                gdb = open_file(data)._ffi
            else:
                gdb = GeoDatabaseFfi.parse(data)
                if not gdb._h_:
                    raise error.DriverError(
                        f'Cannot open {data} as a GeoDatabase!')

            self._ffi = gdb
            self._options = {}

        self._giot = GIOTemporary(self)

    def __del__(self):
        '''Release the opened file.'''
        giot = getattr(self, '_giot', None)
        if giot is not None:
            giot.close_opened()

    def __getitem__(self, indices):
        '''
        Get a dataset or a layer by index or by name. -> Dataset/Layer
        '''

        indices, dtype = get_indices(indices)

        if dtype not in (int, str):
            raise ValueError('GeoDataBase indices must be int or str type!')
        else:
            ra_count = self.dataset_count
            ve_count = self.layer_count

            if len(indices) != 1:
                raise IndexError('GeoDataBase index out of range!')

            ind = indices[0]
            if dtype == int:
                if ind < ra_count:
                    return self.get_dataset(ind)
                elif ind < ra_count + ve_count:
                    return self.get_layer(ind - ra_count)
                else:
                    raise IndexError('GeoDataBase index out of range!')
            elif dtype == str:
                try:
                    return self.get_dataset(ind)
                except Exception:
                    # 这个名字属于矢量图层而非栅格数据集，改按图层取
                    return self.get_layer(ind)

    def __iter__(self):

        '''Iterate over raster datasets, then vector layers.'''
        for ds in self._iter_dataset_():
            yield ds

        for ly in self._iter_layer_():
            yield ly

    def __repr__(self):
        '''Format this database as its name.'''
        return f'<GeoDatabase:{self.name}({id(self)})>'

    def __str__(self):
        '''Format this database as its name.'''
        return f'<GeoDatabase:{self.name}({id(self)})>'

    def _close_(self):
        '''关闭数据库。'''
        self._ffi.close()
        del self

    def _get_dataset_path_(self, name_or_id = 0):

        '''按名称或序号取栅格数据集的路径。'''
        if isinstance(name_or_id, int):
            i = name_or_id
        else:
            i = -1

        for path, ds_info in self._iter_dataset_names_(i):
            if name_or_id in ds_info:
                return path

        raise error.ParameterError(f'Cannot get the DataSet({name_or_id})')

    def _iter_dataset_(self, **kwargs):
        '''遍历栅格数据集。'''
        for path, _ in self._iter_dataset_names_():
            bds = open_ex(path, **kwargs)
            yield Dataset(bds)

    def _iter_dataset_names_(self, i = -1):
        '''遍历栅格数据集的路径与名称、序号。'''
        if not self.driver.is_raster:
            return

        ds_info = self.info
        metadata = ds_info.get('metadata', {}).get('SUBDATASETS', {})

        if metadata:
            if i == -1:
                dsid = 0
                for k, v in metadata.items():
                    if k.endswith('_NAME'):
                        name = get_name(v)
                        yield v, (name, dsid)
                        dsid += 1
            else:
                path = metadata.get(f'SUBDATASET_{i + 1}_NAME', '')
                name = get_name(path)
                yield path, (name, i)
        else:
            if self._ffi.band_count() == 0:
                return
            if i < 1:
                path = self.link
                name = get_name(path)
                yield self.link, (name, 0)
            else:
                raise error.ParameterError(f'Non-existent name or ID({i})!')

    def _iter_layer_(self):
        '''遍历矢量图层。'''
        for i in range(self.layer_count):
            yield self.get_layer(i)

    def _repr_html_(self):
        '''Jupyter Notebook 中的 HTML 表。'''

        ve_count, ra_count = self.layer_count, self.dataset_count
        item_count = ve_count + ra_count

        col_name = ['Category', 'ID', 'Type', 'Shape', 'Coordinate Reference System']
        if ve_count != 0:
            col_name += ['Geometry', 'ObjectID']

        l_fields = len(col_name)
        table = gdata.GMAHTMLTable(l_fields, 1, False)
        table.add_head(['Name'] + col_name)

        base_infos = {
            'GeoDataBase Name': self.name, 'Driver': self.driver.name,
            'Sub-items Count': item_count}
        table.set_base_info(base_infos)

        text_stats = []
        if ve_count:
            text_stats.append(f'{ve_count} Vector Layers')
        if ra_count:
            text_stats.append(f'{ra_count} Raster Datasets')
        table.add_text(" + ".join(text_stats))

        max_rows, max_cols = env.JupyterShowMaxShape
        sel_item_range, _ = get_sel(item_count, max_rows)

        def set_data(range_f):
            l = l_fields - 2
            for i in range(*range_f):
                sbitem = self[i]
                if i < ra_count:
                    cate, iid = 'Dataset', i
                else:
                    cate, iid = 'Layer', i - ra_count
                data = [sbitem.name, cate, iid] + sbitem._jupyter_info[:l]
                table.add_row(data)

        set_data(sel_item_range[0])
        if sel_item_range[1] != (0, 0):
            data = ['...'] * (l_fields + 1)
            table.add_row(data)
            set_data(sel_item_range[1])

        return table.to_html()

    def add_layer(self, layer, new_name = None, over_write = False, **kwargs):
        '''
        Add a layer to this database.

        Parameters
        ----------
        layer: Layer.
            The layer to add.

        Optional
        --------
        new_name = str or None. Default None.
            Name of the new layer inside the database. None for the name of layer.

        over_write = bool. Default False.
            Whether to replace a layer with the same name.
        '''
        if isinstance(layer, Layer) is False:
            raise error.LayerError(f'{layer} is not a GMA Layer!')

        if new_name is None:
            new_name = layer.name
        else:
            new_name = str(new_name)

        if new_name in self.layer_names:
            if over_write: # 图层存在，但是覆盖模式，则删除原图层
                kwargs['access_mode'] = 'overwrite'
            else: # 图层存在，但不是覆盖模式，则报错
                raise error.LayerError(
                    f'Layer "{new_name}" already exists. '
                    'Use over_write = True to replace it.')

        add_gds = layer
        kwargs['dst_layer'] = new_name

        # 结果与 self 共用同一份已打开的数据，不能再单独关闭，否则
        # self 中的图层句柄失效（访问冲突），因此忽略返回值即可
        vector_translate(add_gds, self, **kwargs)

    def create_layer(self, name = None, crs = None, gtype = 'Polygon', options = None):
        '''
        Create an empty layer in this database.

        Optional
        --------
        name = str or None. Default None.
            Name of the new layer. None for a random name.

        crs = str, int or CoordinateReferenceSystem. Default None.
            Coordinate system of the new layer. None for no CRS.

        gtype = str or int. Default 'Polygon'.
            Geometry type of the new layer.

        options = dict or list or None. Default None.
            Creation options of the layer, empty for the options of driver.

        Returns
        --------
        Layer
            The created layer.
        '''
        options = {} if options is None else options
        if name is None:
            name = randint_name()
        if crs is not None:
            crs = CoordinateReferenceSystem(crs)
        else:
            crs = CoordinateReferenceSystem('')

        gtype = dtypes.get_gtype(gtype)

        if not options:
            options = self._options

        base_ly = self._ffi.create_layer(name, crs, gtype.code, options)
        layer = Layer({'gdb': self._ffi, 'layer': base_ly})
        layer._flush_()

        return layer

    @property
    def dataset_count(self):
        '''
        Number of raster datasets. -> int
        '''
        return len(self.dataset_names)

    @property
    def dataset_names(self):
        '''
        Name of each raster dataset. -> list
        '''
        names = [name for _, (name, _) in self._iter_dataset_names_()]
        return names

    def delete_layer(self, name_or_id):
        '''
        Delete one layer from this database.

        Parameters
        ----------
        name_or_id: int or str Layer id or name in the database.
        '''
        if isinstance(name_or_id, str):
            name_or_id = name_or_id.lower()
            for i in range(self.layer_count):
                ly = self.get_layer(i)
                if ly.name.lower() == name_or_id:
                    info = self._ffi.delete_layer(i)
                    if info != 0:
                        raise error.LayerError(
                            f'Failed to delete the layer {name_or_id}!')
                    return
            raise error.LayerError(f"Layer {name_or_id} not found to delete!")
        elif isinstance(name_or_id, int):
            info = self._ffi.delete_layer(name_or_id)
            if info != 0:
                raise error.LayerError(
                    f'Failed to delete the layer {name_or_id}!')
        else:
            raise error.LayerError(f"Layer {name_or_id} not found to delete!")

    @property
    def driver(self):
        '''
        Driver of this database. -> VectorDriver
        '''
        dr = self._ffi.driver()
        if dr:
            try:
                return VectorDriver(dr)
            except Exception:
                # 该驱动不提供矢量能力，按栅格驱动包装
                return RasterDriver(dr)
        else:
            return VectorDriver('memory')

    @property
    def files(self):
        '''
        Files of this database. -> list
        '''
        return self._ffi.files()

    def get_dataset(self, name_or_id = 0):
        '''
        Get one raster dataset from this database.

        Optional
        --------
        name_or_id = int or str. Default 0.
            Dataset id or name in the database.

        Returns
        --------
        Dataset
            The dataset of the given index or name.
        '''
        flags = [1|2, 0|2]
        path = self._get_dataset_path_(name_or_id)
        bds = open_ex(path, flags)
        return Dataset(bds)

    def get_layer(self, name_or_id = 0):
        '''
        Get one layer from this database.

        Optional
        --------
        name_or_id = int or str. Default 0.
            Layer id or name in the database.

        Returns
        --------
        Layer
            The layer of the given index or name.
        '''

        if isinstance(name_or_id, int):
            layer = self._ffi.layer_by_index(name_or_id)
        else:
            layer = self._ffi.layer_by_name(name_or_id)

        if layer is None:
            raise RuntimeError(f'Cannot get the Layer({name_or_id}).')

        glayer = Layer({'gdb': self._ffi, 'layer': layer})

        return glayer

    @property
    def info(self):
        '''
        Source metadata of this database. -> dict
        '''
        return self._ffi.info()

    def iteritems(self, category = None, **kwargs):
        '''
        Iterate over layers and raster datasets.

        Optional
        --------
        category = int, str or None. Default None.
            'Layer' or 0 for vector layers, 'Dataset' for raster datasets, None for
            both.

        **kwargs
            Passed to the reader of each item.
        '''
        ra_count = self.dataset_count
        ve_count = self.layer_count

        if category:
            if category == 'Layer':
                for i in range(ve_count):
                    yield self.get_layer(i)
            elif category == 'Dataset':
                for i in range(ra_count):
                    yield self.get_dataset(i)
            else:
                raise RuntimeError(f'Unknown Category type: {category}!')
        else:
            for i in range(ra_count):
                yield self.get_dataset(i)
            for i in range(ve_count):
                yield self.get_layer(i)

    @property
    def layer_count(self):
        '''
        Number of vector layers. -> int
        '''
        return self._ffi.layer_count()

    @property
    def layer_names(self):
        '''
        Name of each vector layer. -> list
        '''
        names = [self.get_layer(i).name for i in range(self.layer_count)]
        return names

    @property
    def link(self):
        '''
        Path of this database. -> str
        '''
        path = self._ffi.path()
        return path

    @property
    def name(self):
        '''
        Name of this database. -> str
        '''
        des = self.link.replace('"', '')
        return get_name(des)

    def query(self, expr, tran_opts = None, **kwargs):
        '''
        Query a layer of this database with an SQL expression.

        Parameters
        ----------
        expr: str.
            The sql(ite) query string to evaluate.

        Optional
        --------
        tran_opts = dict. Default None.
            Options of the translation that carries the result. None for an empty
            option.

        **kwargs
            Other options of the translation that carries the result.

        Returns
        --------
        Layer
            The query result layer.
        '''
        tran_opts = {} if tran_opts is None else dict(tran_opts)

        from .vrt import execute_sql

        glayer = execute_sql(self.link, expr, tran_opts = tran_opts, **kwargs)

        return glayer

class VirtualVectorGeoDatabase(GeoDatabase):
    '''
    Several layers kept in memory as one database.
    '''
    def __init__(self, gma_lys, **kwargs):
        '''
        Create an in-memory database that holds several layers.

        Parameters
        ----------
        gma_lys: Layer, GeoDatabase, str or list Layers, databases or file paths to put
        in the database.

        Optional
        --------
        **kwargs
            Passed to the adding of each layer.

        Examples
        --------
        >>> from gma import gio, sample_data
        >>> ly = gio.open_vector(sample_data.path('counties'))
        >>> vg = gio.VirtualVectorGeoDatabase([ly, ly])
        >>> print(vg.layer_count, vg.driver.category)
        2 Vector
        '''

        from .vrt import VRTGeoDatabase

        layers = []
        for ly in tools.keep_iterable(gma_lys):
            if isinstance(ly, Layer):
                layers.append(ly)
            else:
                ly_sh = LayerFfi.parse(ly)
                if ly_sh._h_:
                    ly = Layer(ly_sh)
                    layers.append(ly)
                    continue
                if isinstance(ly, GeoDatabase):
                    gdb = ly
                else:
                    gdb_sh = GeoDatabaseFfi.parse(ly)
                    if gdb_sh._h_:
                        gdb = GeoDatabase(gdb_sh)
                    else:
                        gdb = open_file(ly, flag = 0|4)
                for l in gdb.iteritems('Layer'):
                    layers.append(l)

        vrt_ds = VRTGeoDatabase()
        for _, ly in enumerate(layers):
            vrt_ds.add_layer(ly, new_name = ly.name, **kwargs)
        file = vrt_ds.to_file()
        ds = open_ex(file)
        super().__init__(ds)
