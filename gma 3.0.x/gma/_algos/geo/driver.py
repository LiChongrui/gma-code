# -*- coding: utf-8 -*-

'''驱动登记表：能力查询、扩展名匹配与按类别筛选。'''

from . import (error, gdata, dtypes, xet, env)
from ._ffi import (DriverFfi)
from .base import (mem_temp_path)

def read_xml_to_dict(xlm_str):
    if not xlm_str:
        return {}
    root = xet.fromstring(xlm_str)
    res = {}
    for item in root:
        attrib = item.attrib
        name = attrib.pop('name')
        value = [it.text for it in item]
        if value:
            attrib['value'] = value
        res[name] = attrib

    return res

class Driver:

    '''A gma Driver object.'''

    # 读取哪一份选项列表：None 按驱动本性判断，True 取栅格那套，False 取矢量那套。
    _raster = None

    def __init__(self, name):
        '''
        Create a driver object!

        Parameters
        ----------
        name: int or str or object.
            Index in the driver registry, a driver name, or the C handle.
        '''

        self._ffi = DriverFfi(name)

        self._open_opts = {}
        self._creation_opts = {}

    def __repr__(self):
        return self.__str__()

    def __str__(self):
        return f'{self.name} - {self.category}'

    def _get_metadata_item_(self, psz):
        '''读取驱动的一项元数据，缺失时为空串 -> str。'''
        metadata = self._ffi.metadata_item(psz)
        if not metadata:
            metadata = ''

        return metadata

    def _repr_html_(self):
        '''Jupyter Notebook 中的 HTML 详情。'''
        dl = gdata.GMAHTMLDetails()

        base_info = {'Name': self.name, 'Category': self.category, 'Creatable'
            : self.creatable, 'Extension': self.extension}
        dl.set_base_info(base_info)

        data = {'Creation Options': self.creation_options_info, 'Open Options'
            : self.open_options_info}
        dl.add_details(data)

        return dl.to_html()

    def _fill_options_(self, metadata_item, cfg_section, raster):
        '''读取一类选项的规格，并填入配置里的默认当前值 -> dict。'''
        opts = read_xml_to_dict(self._get_metadata_item_(metadata_item))

        config = env.RasterConfig if raster else env.VectorConfig
        for k, v in config.get(cfg_section, {}).get(self.name, {}).items():
            if k in opts:
                opts[k]['current'] = v

        return opts

    def _set_creation_options_info_(self):
        '''创建选项，名称与规格的对应关系 -> dict。'''
        if not self._creation_opts:
            raster = self.is_raster if self._raster is None else self._raster
            item = 'DMD_CREATIONOPTIONLIST' if raster else 'DS_LAYER_CREATIONOPTIONLIST'
            self._creation_opts = self._fill_options_(item, 'creation.options', raster)

        return self._creation_opts

    def _set_open_options_info_(self):
        '''打开选项，名称与规格的对应关系 -> dict。'''
        if not self._open_opts:
            raster = self.is_raster if self._raster is None else self._raster
            self._open_opts = self._fill_options_('DMD_OPENOPTIONLIST',
                'open.options', raster)

        return self._open_opts

    def _set_opts_(self, opts, **kwargs):
        '''按关键字设定选项的当前值，键名非法时报错。'''
        error_keys = [k for k in kwargs.keys() if k not in opts]
        if error_keys:
            raise error.DriverError(errors = error_keys, all_sels = opts)

        for k, v in kwargs.items():
            opts[k]['current'] = v

    @property
    def category(self):
        '''Category names joined by '/' -> str.'''
        catg = []
        if self.is_raster:
            catg.append('Raster')
        if self.is_vector:
            catg.append('Vector')

        return '/'.join(catg)

    @property
    def creatable(self):
        '''Whether the driver can create datasets -> bool.'''
        return self._get_metadata_item_('DCAP_CREATE').upper() == 'YES'

    @property
    def creation_options(self):
        '''Creation options and their specifications -> dict.'''
        opts = self.creation_options_info
        cr_ops = {k: v['current'] for k, v in opts.items() if 'current' in v}

        return cr_ops

    @property
    def creation_options_info(self):
        '''Creation options with the current value filled in -> dict.'''
        return self._set_creation_options_info_()

    @property
    def extension(self):
        '''Primary extension, empty if the driver has none -> str.'''
        exts = self.extensions
        return exts[0] if exts else ''

    @property
    def extensions(self):
        '''All supported extensions -> list.'''
        return self._get_metadata_item_('DMD_EXTENSIONS').split()

    @property
    def is_raster(self):
        '''Whether the driver is a raster driver -> bool.'''
        return self._get_metadata_item_('DCAP_RASTER').upper() == 'YES'

    @property
    def is_vector(self):
        '''Whether the driver is a vector driver -> bool.'''
        return self._get_metadata_item_('DCAP_VECTOR').upper() == 'YES'

    @property
    def long_name(self):
        '''Long name of the driver -> str.'''
        return self._get_metadata_item_('DMD_LONGNAME')

    @property
    def name(self):
        '''Short name of the driver -> str.'''
        return self._ffi.short_name()

    def open(self, in_src, sibling_files = None):
        '''
        Open a data source of this driver as a GeoDatabase.

        Parameters
        ----------
        in_src: str name of the file to open

        Optional
        --------
        sibling_files = list, Default None.
            A list of filenames that are auxiliary to the main filename.

        Returns
        --------
        GeoDatabase

        Examples
        --------
        >>> from gma import driver, sample_data
        >>> rd = driver.RasterDriver('GTiff')
        >>> ds = rd.open(sample_data.path('lst')).get_dataset()
        >>> print(ds.name, ds.shape, ds.dtype)
        grid_lst (1, 120, 120) Float32
        '''
        sibling_files = [] if sibling_files is None else sibling_files
        open_ops = self.open_options

        flags = {'Raster': 0x02 | 0x08 | 0x10,
                 'Vector': 0x04}.get(self.category, 0x00)

        if self.creatable:
            flags = flags | 0x01

        from .geodatabase import open_file
        ds = open_file(in_src, flags, [self.name], open_ops, sibling_files)

        return ds

    @property
    def open_options(self):
        '''Open options and their current values -> dict.'''
        opts = self.open_options_info
        open_ops = {k: v['current'] for k, v in opts.items() if 'current' in v}

        return open_ops

    @property
    def open_options_info(self):
        '''Open options with the current value filled in -> dict.'''
        return self._set_open_options_info_()

    def set_creation_options(self, **kwargs):
        '''Set create options! For more, see creation_options_info!'''
        opts = self.creation_options_info
        self._set_opts_(opts, **kwargs)

    def set_open_options(self, **kwargs):
        '''Set open options! For more, see open_options_info!'''
        opts = self.open_options_info
        self._set_opts_(opts, **kwargs)

    @property
    def updatable(self):
        '''Whether the driver can be modified in place -> bool.'''
        return self._get_metadata_item_('DCAP_UPDATE').upper() == 'YES'

    @property
    def virtualio(self):
        '''Whether the driver supports virtual IO -> bool.'''
        return self._get_metadata_item_('DCAP_VIRTUALIO').upper() == 'YES'

class RasterDriver(Driver):
    '''Raster driver object.'''

    _raster = True

    def __init__(self, name = 'GTiff'):
        '''
        Create a raster driver object.

        Optional
        --------
        name = str. Default 'GTiff'.
            A raster driver name.

        Examples
        --------
        >>> from gma import driver
        >>> rd = driver.RasterDriver('GTiff')
        >>> print(rd, rd.name, rd.category)
        GTiff - Raster GTiff Raster
        '''

        super().__init__(name)
        if not self.is_raster:
            raise error.DriverError(f'"{name}" is not a raster driver!')

    def _create_(self, out_dst, bands, ysize, xsize, dtype = 'Float32'):
        '''按当前创建选项建立栅格数据集 -> 句柄。'''
        opts = self.creation_options

        if out_dst is None:
            out_dst = mem_temp_path(self.extension)

        dtype = dtypes.get_raster_dtype(dtype)
        ds_shadow = self._ffi.create(out_dst, xsize, ysize, bands,
                                     dtype.code, opts)
        return ds_shadow

    @property
    def category(self):
        '''Always 'Raster' -> str.'''
        return 'Raster'

    @property
    def compress_modes(self):
        '''Compression methods supported by the driver -> list.'''
        opts = self.creation_options_info
        return opts.get('COMPRESS', {}).get('value', [])

    @property
    def coordinate_epoch(self):
        '''Whether the driver supports coordinate epochs -> bool.'''
        return self._get_metadata_item_('DCAP_COORDINATE_EPOCH').upper() == 'YES'

    @property
    def copyable(self):
        '''Whether the driver can copy datasets -> bool.'''
        return self._get_metadata_item_('DCAP_CREATECOPY').upper() == 'YES'

    def create(self, out_dst, bands, ysize, xsize, dtype = 'Float32'):
        '''
        Create a new Dataset with this driver.

        Parameters
        ----------
        out_dst: str.
            Path of the dataset to create. None for memory.

        bands: int.
            Number of bands.

        ysize: int.
            Height of created raster in pixels.

        xsize: int.
            Width of created raster in pixels.

        Optional
        --------
        dtype = str or RasterDataType. Default 'Float32'.
            Raster data type, can also be a constant of `gma.const.RaDT_*`.

        Returns
        --------
        GeoDatabase
            The created database, use `GeoDatabase.get_dataset()` for the Dataset.

        Examples
        --------
        >>> from gma import driver
        >>> rd = driver.RasterDriver('GTiff')
        >>> ds = rd.create(None, 1, 10, 20).get_dataset()
        >>> print(ds.shape, ds.dtype)
        (1, 10, 20) Float32
        '''
        ds_shadow = self._create_(out_dst, bands, ysize, xsize, dtype)

        from .geodatabase import GeoDatabase
        return GeoDatabase(ds_shadow)

    @property
    def creation_dtypes(self):
        '''Supported data storage types -> list.'''
        return self._get_metadata_item_('DMD_CREATIONDATATYPES').split()

    @property
    def sub_datasets(self):
        '''Whether the driver supports sub datasets -> bool.'''
        return self._get_metadata_item_('DMD_SUBDATASETS').upper() == 'YES'

    @property
    def transformable(self):
        '''Whether the driver can copy or create datasets -> bool.'''
        return self.copyable or self.creatable

class VectorDriver(Driver):
    '''Vector driver object.'''

    _raster = False

    def __init__(self, name = 'ESRI Shapefile'):
        '''
        Create a vector driver object.

        Optional
        --------
        name = str. Default 'ESRI Shapefile'.
            A vector driver.

        Examples
        --------
        >>> from gma import driver
        >>> vd = driver.VectorDriver('ESRI Shapefile')
        >>> print(vd, vd.name, vd.category)
        ESRI Shapefile - Vector ESRI Shapefile Vector
        '''

        super().__init__(name)
        if not self.is_vector:
            raise error.DriverError(f'"{name}" is not a vector driver!')

    def _create_(self, out_dst):
        '''建立空矢量数据集，图层创建选项留到建层时使用 -> 句柄。'''

        # 这里的创建选项是图层级的，建立图层时才生效，而不是建立数据库时。
        if out_dst is None:
            out_dst = mem_temp_path(self.extension)

        return self._ffi.create(out_dst, 0, 0, 0, 0, [])

    @property
    def category(self):
        '''Always 'Vector' -> str.'''
        return 'Vector'

    def create(self, out_dst):
        '''
        Create a new GeoDatabase with this driver.

        Parameters
        ----------
        out_dst: str.
            Path of the geo database to create. None for memory.

        Returns
        --------
        GeoDatabase

        Examples
        --------
        >>> from gma import driver
        >>> vd = driver.VectorDriver('ESRI Shapefile')
        >>> gdb = vd.create(None)
        >>> print(type(gdb).__name__, gdb.layer_count)
        GeoDatabase 0
        '''

        ds_shadow = self._create_(out_dst)

        from .geodatabase import GeoDatabase
        return GeoDatabase(ds_shadow)

    @property
    def creation_ftypes(self):
        '''Supported field storage types -> list.'''
        return self._get_metadata_item_('DMD_CREATIONFIELDDATATYPES').split()

    @property
    def dimension(self):
        '''Dimension supported, such as 'XY' or 'XYZM' -> str.'''

        dim = 'XY'
        if self._get_metadata_item_('DCAP_Z_GEOMETRIES').upper() == 'YES':
            dim += 'Z'
        if self._get_metadata_item_('DCAP_MEASURED_GEOMETRIES').upper() == 'YES':
            dim += 'M'

        return dim

    @property
    def multi_layers(self):
        '''Whether the driver supports several layers in one file -> bool.'''
        return self._get_metadata_item_('DCAP_MULTIPLE_VECTOR_LAYERS').upper() == 'YES'

    @property
    def sql_dialects(self):
        '''SQL dialects supported by the driver -> list.'''
        return self._get_metadata_item_('SQL_DIALECTS').split()

    @property
    def transformable(self):
        '''Whether the driver can create datasets -> bool.'''
        return self.creatable

class DriverStatistics:
    '''Driver statistics object.'''

    def __init__(self):
        '''
        Load the statistics of the drivers available in the build.

        Attributes
        ----------
        rasters, vectors, creatables, updatables, virtualios
            Driver objects grouped by the ability they support.

        Examples
        --------
        >>> from gma import driver
        >>> st = driver.DriverStatistics()
        >>> names = [str(d) for d in st.rasters]
        >>> print(len(names) > 0, 'GTiff - Raster' in names)
        True True
        '''

        self._drivers = []
        for i in range(DriverFfi.count()):
            dr = Driver(i)
            self._drivers.append(dr)

    def __getitem__(self, indices):
        '''Get a driver by its index or its name -> Driver.'''
        if isinstance(indices, int):
            return self._drivers[indices]
        else:
            name = str(indices).lower()
            for dr in self._drivers:
                if dr.name.lower() == name:
                    return dr
            raise error.DriverError(f'"{indices}" is not a driver!')

    def __len__(self):
        return len(self._drivers)

    def _repr_html_(self):
        '''Jupyter Notebook 中的 HTML 样式。'''
        ###########################################################################
        from .base import (get_sel)

        ft_count = len(self)

        field_names = ['name', 'category', 'extension', 'creatable', 'updatable',
            'virtualio']
        field_count = len(field_names)

        max_rows, max_cols = env.JupyterShowMaxShape

        sel_fid_range, _ = get_sel(ft_count, max_rows)
        sel_fields_range, l_fields = get_sel(field_count, max_cols)

        l_info = 1
        table = gdata.GMAHTMLTable(l_fields, l_info, 0, False)

        base_infos = {'Rasters': len(self.rasters), 'Vectors': len(self.vectors),
            'Total': len(self)}
        table.set_base_info(base_infos)

        ### 数据
        def get_fields(i, sel_fields_range):
            dr = self[i]
            sel_fields = [i, dr.name, dr.category, dr.extension, dr.creatable,
                dr.updatable, dr.virtualio]
            return sel_fields

        def set_items(sel_fid_range, sel_fields_range):
            fid_range0 = sel_fid_range[0]
            for i in range(*fid_range0):
                table.add_row(get_fields(i, sel_fields_range))

            fid_range1 = sel_fid_range[1]
            if fid_range1 != (0, 0):
                table.add_row(['...'] * (l_info + l_fields))
                for i in range(*fid_range1):
                    table.add_row(get_fields(i, sel_fields_range))

        ### 表格内容
        set_items(sel_fid_range, sel_fields_range)

        #### 表头
        table.add_head([''] + field_names)

        return table.to_html()

    @property
    def creatables(self):
        '''Drivers that can create data -> list.'''
        return [dr for dr in self._drivers if dr.creatable]

    @property
    def rasters(self):
        '''Raster drivers -> list.'''
        return [dr for dr in self._drivers if 'Raster' in dr.category]

    @property
    def updatables(self):
        '''Drivers that can be modified -> list.'''
        return [dr for dr in self._drivers if dr.updatable]

    @property
    def vectors(self):
        '''Vector drivers -> list.'''
        return [dr for dr in self._drivers if 'Vector' in dr.category]

    @property
    def virtualios(self):
        '''Drivers that support virtual IO -> list.'''
        return [dr for dr in self._drivers if dr.virtualio]
