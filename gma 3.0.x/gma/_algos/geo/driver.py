# -*- coding: utf-8 -*-

from .base import error, gdata, dtypes, call_gdal_fun, xet, env, mem_temp_path, ggdal

def _to_driver_shadow_(data, allow_error = True):

    if isinstance(data, Driver):
        data = data._driver
    if 'GDALDriverShadow *' in data.__repr__():
        return data
    else:
        this = getattr(data, 'this', None)
        if this:
            if 'GDALDriverShadow *' in this.__repr__():
                return this
    if not allow_error:
        raise error.FormatError(f'Driver({data}) is incorrect!')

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

    def __init__(self, name):
        '''
        Create a Dataset object!

        Parameters
        ----------
        name: str.
            A driver name.

        '''
        
        if isinstance(name, Driver):
            self._driver = name._driver
            self._open_opts = name._open_opts
            self._creation_opts = name._creation_opts
        else:
            if isinstance(name, int):
                self._driver = _to_driver_shadow_(ggdal.GetDriver(name), False)      
            elif isinstance(name, str):
                dr = ggdal.GetDriverByName(name)
                if dr is None:
                    dr = name
                self._driver = _to_driver_shadow_(dr, False)
            else:
                self._driver = _to_driver_shadow_(name, False)

            self._open_opts = {}
            self._creation_opts = {}

    def __repr__(self):
        return self.__str__()
    
    def __str__(self):
        return f'{self.name} - {self.category}'
 
    def _get_metadata_item_(self, psz):
        metadata = ggdal.MajorObject_GetMetadataItem(self._driver, psz)
        if not metadata:
            metadata = ''
        return metadata
    
    def _repr_html_(self):
        
        dl = gdata.GMAHTMLDetails()

        base_info = {'Name': self.name, 'Category': self.category, 'Creatable': self.creatable, 'Extension': self.extension}
        dl.set_base_info(base_info)

        data = {'Creation Options': self.creation_options_info, 'Open Options': self.open_options_info}
        dl.add_details(data)

        return dl.to_html()

    def _set_creation_options_info_(self, raster = None):
        '''creation options. --> list'''
        if self._creation_opts:
            return self._creation_opts
        
        if raster is None:
            if self.is_raster:
                add_opt_name, metadata_item = env.RasterConfig.get('creation.options', {}), 'DMD_CREATIONOPTIONLIST'
            else:
                add_opt_name, metadata_item = env.VectorConfig.get('creation.options', {}), 'DS_LAYER_CREATIONOPTIONLIST'
        else:
            if raster and self.is_raster:
                add_opt_name, metadata_item = env.RasterConfig.get('creation.options', {}), 'DMD_CREATIONOPTIONLIST'
            elif not raster and self.is_vector:
                add_opt_name, metadata_item = env.VectorConfig.get('creation.options', {}), 'DS_LAYER_CREATIONOPTIONLIST'
            else:
                add_opt_name, metadata_item = {}, 'DMD_CREATIONOPTIONLIST'

        opt_str = self._get_metadata_item_(metadata_item)
        self._creation_opts = read_xml_to_dict(opt_str)

        if not add_opt_name:
            return self._creation_opts

        def_opts = add_opt_name.get(self.name, {})
        for k, v in def_opts.items():
            if k in self._creation_opts:
                self._creation_opts[k]['current'] = v

        return self._creation_opts
    
    def _set_open_options_info_(self, raster = None):
        '''open options. --> list'''   
        if self._open_opts:
            return self._open_opts
        
        opt_str =  self._get_metadata_item_('DMD_OPENOPTIONLIST')
        self._open_opts = read_xml_to_dict(opt_str)

        if raster is None:
            if self.is_raster:
                add_opt_name = env.RasterConfig.get('creation.options', {})
            else:
                add_opt_name = env.VectorConfig.get('creation.options', {})
        else:
            if raster and self.is_raster:
                add_opt_name = env.RasterConfig.get('creation.options', {})
            elif not raster and self.is_vector:
                add_opt_name = env.VectorConfig.get('creation.options', {})
            else:
                return self._open_opts
            
        def_opts = add_opt_name.get(self.name, {})
        for k, v in def_opts.items():
            if k in self._creation_opts:
                self._creation_opts[k]['current'] = v 
        return self._open_opts
    
    def _set_opts_(self, opts, **kwargs):

        error_keys = [k for k in kwargs.keys() if k not in opts]
        if error_keys:
            raise error.FormatError(errors = error_keys, all_sels = opts)

        for k, v in kwargs.items():
            opts[k]['current'] = v

    @property
    def category(self):
        '''Driver category. --> str'''
        catg = []
        if self.is_raster:
            catg.append('Raster')
        if self.is_vector:
            catg.append('Vector')

        return '/'.join(catg)
    
    @property
    def creatable(self):
        '''Whether the target drive supports creation. --> bool'''
        return self._get_metadata_item_('DCAP_CREATE').upper() == 'YES'
    
    @property
    def creation_options(self):
        '''Creation options. --> dict'''
        opts = self.creation_options_info
        cr_ops = {k:v['current'] for k, v in opts.items() if 'current' in v}
        return cr_ops
    
    @property
    def creation_options_info(self):
        '''Creation options info. --> list'''
        return self._set_creation_options_info_(None)

    @property
    def extension(self):
        '''Driver extension. --> str''' 
        ext = self._get_metadata_item_('DMD_EXTENSION')
        if ext:
            return ext
        else:
            exts = self.extensions
            if exts:
                return exts[0]
            else:
                return ''
            
    @property
    def extensions(self):
        '''Driver extensions. --> list'''    
        return self._get_metadata_item_('DMD_EXTENSIONS').split()
    
    @property
    def is_raster(self):
        '''Is a raster driver. --> bool'''
        return self._get_metadata_item_('DCAP_RASTER').upper() == 'YES'
    
    @property
    def is_vector(self):
        '''Is a vector driver. --> bool'''  
        return self._get_metadata_item_('DCAP_VECTOR').upper() == 'YES'
 
    @property
    def long_name(self):
        '''Driver long name. --> str'''  
        return self._get_metadata_item_('DMD_LONGNAME')

    @property
    def name(self):
        '''Driver name. --> str'''  
        return ggdal.Driver_ShortName_get(self._driver)

    def open(self, in_src, sibling_files = []):
        '''
        Open a raster file of this driver as a Dataset.

        Parameters
        ----------
        in_src: str
            name of the file to open

        **Optional
        ----------
        sibling_files: list, Default None.
            A list of filenames that are auxiliary to the main filename.

        Returns
        -------
        Dataset

        '''
        open_ops = self.open_options

        if self.category == 'Raster':
            flags = 0x02 | 0x08 | 0x10
        elif self.category == 'Vector':
            flags = 0x04
        else:
            flags = 0x00
        
        if self.creatable:
            flags = flags | 0x01

        from .geodatabase import open_file
        ds = open_file(in_src, flags, [self.name], open_ops, sibling_files)

        return ds
    
    @property
    def open_options(self):
        '''Open options. --> dict'''
        opts = self.open_options_info
        open_ops = {k:v['current'] for k, v in opts.items() if 'current' in v}
        return open_ops
    
    @property
    def open_options_info(self):
        '''Open options info. --> list'''
        return self._set_open_options_info_(None)

    def set_creation_options(self, **kwargs):
        '''Set create options! For more, see ~.creation_options_info!'''
        opts = self.creation_options_info
        self._set_opts_(opts, **kwargs)

    def set_open_options(self, **kwargs):
        '''Set open options! For more, see ~.open_options_info!'''
        opts = self.open_options_info
        self._set_opts_(opts, **kwargs)   

    @property
    def updatable(self):
        '''Whether the target driver can be modified/updated. --> bool'''
        return self._get_metadata_item_('DCAP_UPDATE').upper() == 'YES'
    
    @property
    def virtualio(self):
        '''Whether the raster driver supports virtual dataset. --> bool'''
        return self._get_metadata_item_('DCAP_VIRTUALIO').upper() == 'YES'
 
class RasterDriver(Driver):
    '''Raster driver object.'''

    def __init__(self, name = 'GTiff'):
        '''
        Create a raster driver object.

        **Optional
        ----------
        name = str. Default 'GTiff'.
            A raster driver name.
        '''   

        super().__init__(name)
        if not self.is_raster:
            raise error.FormatError(f'"{name}" is not a raster driver!')
        
    def _create_(self, out_dst, bands, ysize, xsize, dtype = 'Float32'):
        opts = self.creation_options

        if out_dst is None:
            out_dst = mem_temp_path(self.extension)

        dtype = dtypes.get_raster_dtype(dtype)
        ds_shadow = call_gdal_fun(ggdal.Driver_Create, self._driver, out_dst, xsize, ysize, bands, 
                                  dtype.code, opts)
        return ds_shadow    

    @property
    def category(self):
        '''Driver category. --> str'''
        return 'Raster' 
    
    @property
    def compress_modes(self):
        '''The compression methods supported by the raster driver.--> list'''
        opts = self.creation_options_info
        return opts.get('COMPRESS', {}).get('value', [])

    @property
    def coordinate_epoch(self):
        '''Whether the raster driver supports georeferencing. --> bool'''
        return self._get_metadata_item_('DCAP_COORDINATE_EPOCH').upper() == 'YES'
    
    @property
    def copyable(self):
        '''Whether the target drive supports copy. --> bool'''  
        return self._get_metadata_item_('DCAP_CREATECOPY').upper() == 'YES'
    
    def create(self, out_dst, bands, ysize, xsize, dtype = 'Float32'):
        '''
        Create a new Dataset with this driver.

        Parameters
        ----------
        out_dst: str.
            Path of the dataset to create. None for memory.

        xsize: int.
            Width of created raster in pixels. 

        ysize: int.
            Height of created raster in pixels. 

        bands: int.
            Number of bands. 

        **Optional
        ----------
        dtype: int. str or RaterDataType, Default 'Float32'.
            Raster data type. Set to `dtypes.DefinedRaterDataTypes` for raster datasets.

        Returns
        -------
        Dataset    

        '''
        ds_shadow = self._create_(out_dst, xsize, ysize, bands, dtype)

        from .geodatabase import GeoDatabase
        return GeoDatabase(ds_shadow)
            
    @property
    def creation_dtypes(self):
        '''Supported data storage types.--> list'''
        return self._get_metadata_item_('DMD_CREATIONDATATYPES').split()
    
    @property
    def creation_options_info(self):
        '''creation options. --> list'''
        return self._set_creation_options_info_(True)

    @property
    def open_options_info(self):
        '''open options. --> list'''
        return self._set_open_options_info_(True)
    
    @property
    def sub_datasets(self):
        '''Whether the raster driver supports sub dataset. --> bool'''
        return self._get_metadata_item_('DMD_SUBDATASETS').upper() == 'YES' 
    
    @property
    def transformable(self):
        '''Whether the raster driver supports transformable. --> bool'''
        return self.copyable | self.creatable
    
class VectorDriver(Driver):
    '''Vector driver object.'''

    def __init__(self, name = 'ESRI Shapefile'):
        '''
        Create a vector driver object.

        **Optional
        ----------
        name = str. Default 'ESRI Shapefile'.
            A vector driver.
        '''   

        super().__init__(name)
        if not self.is_vector:
            raise error.FormatError(f'"{name}" is not a raster driver!')
    
    def _create_(self, out_dst):

        # opts = self.creation_options

        opts = []
        if out_dst is None:
            out_dst = mem_temp_path(self.extension)
        ds_shadow = call_gdal_fun(ggdal.Driver_Create, self._driver, out_dst, 0, 0, 0, 0, opts)

        return ds_shadow
     
    @property
    def category(self):
        '''Driver category. --> str'''
        return 'Vector' 
    
    def create(self, out_dst):
        '''
        Create a new GeoDatabase with this driver.

        Parameters
        ----------
        out_dst: str.
            Path of the geo database to create. None for memory.

        Returns
        -------
        GeoDatabase    

        '''

        ds_shadow = self._create_(out_dst)

        from .geodatabase import GeoDatabase
        return GeoDatabase(ds_shadow)
    
    @property
    def creation_ftypes(self):
        '''Supported field storage types.--> list'''
        return self._get_metadata_item_('DMD_CREATIONFIELDDATATYPES').split()
    
    @property
    def creation_options_info(self):
        '''creation options. --> list'''
        return self._set_creation_options_info_(False)

    @property
    def dimension(self):
        '''Get the dimension vector driver. --> str'''

        dim = 'XY'
        if self._get_metadata_item_('DCAP_Z_GEOMETRIES').upper() == 'YES':
            dim += 'Z'
        if self._get_metadata_item_('DCAP_MEASURED_GEOMETRIES').upper() == 'YES':
            dim += 'M'

        return dim
    
    @property
    def multi_layers(self):  
        '''Whether the vector driver supports multi layers. --> bool'''
        return self._get_metadata_item_('DCAP_MULTIPLE_VECTOR_LAYERS').upper() == 'YES'

    @property
    def open_options_info(self):
        '''open options. --> list'''
        return self._set_open_options_info_(False)
    
    @property
    def sql_dialects(self):  
        '''The vector driver support's sql dialects. --> list'''
        return self._get_metadata_item_('SQL_DIALECTS').split()
    
    @property
    def transformable(self):
        '''Whether the vector driver supports transformable. --> bool'''
        return self.creatable
    
class DriveStatistics:
    '''Drive statistics object.'''

    def __init__(self):
        ''''''
        
        self._drivers = []
        for i in range(ggdal.GetDriverCount()):
            dr = Driver(i)
            self._drivers.append(dr)

    def __getitem__(self, indices):
        if isinstance(indices, int):
            return self._drivers[indices]
        else:
            name = str(indices).lower()
            for dr in self._drivers:
                if dr.name.lower() == name:
                    return dr
            raise error.FormatError(f'"{indices}" is not a driver!')
        
    def __len__(self):
        return len(self._drivers)
        
    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
        ########################################################################### 
        from .base import get_sel

        ft_count = len(self)

        field_names = ['name', 'category', 'extension', 'creatable', 'updatable', 'virtualio']
        field_count = len(field_names)

        max_rows, max_cols = env.JupyterShowMaxShape

        sel_fid_range, _ = get_sel(ft_count, max_rows)
        sel_fields_range, l_fields = get_sel(field_count, max_cols)

        l_info = 1 
        table = gdata.GMAHTMLTable(l_fields, l_info, 0, False) 

        base_infos = {'Rasters': len(self.rasters), 'Vectors': len(self.vectors), 'Total': len(self)}
        table.set_base_info(base_infos)

        ### 数据
        def get_fields(i, sel_fields_range):
            dr = self[i]
            sel_fields = [i, dr.name, dr.category, dr.extension, dr.creatable, dr.updatable, dr.virtualio]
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
        '''List of supported drivers that can be created. --> list'''
        return [dr for dr in self._drivers if dr.creatable]

    @property
    def rasters(self):
        '''List of supported drivers that can be raster. --> list'''
        return [dr for dr in self._drivers if 'Raster' in dr.category]
        
    @property
    def updatables(self):
        '''List of supported drivers that can be updatables. --> list'''
        return [dr for dr in self._drivers if dr.updatable]   

    @property
    def vectors(self):
        '''List of supported drivers that can be vector. --> list'''
        return [dr for dr in self._drivers if 'Vector' in dr.category] 

    @property
    def virtualios(self):
        '''List of supported drivers that can be virtualios. --> list'''
        return [dr for dr in self._drivers if dr.virtualio]
