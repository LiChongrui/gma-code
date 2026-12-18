# -*- coding: utf-8 -*-

from .base import (error, dtypes, gdata, tools, ggdal, env, GIOTemporary,
                   get_indices, get_name, call_gdal_fun, open_ex,
                   randint_name, get_info, get_sel, get_link)

from .crs import CoordinateReferenceSystem
from .driver import VectorDriver, RasterDriver
from .layer import Layer, vector_translate
from .dataset import Dataset

def _to_geodatabase_shadow_(data, exact = False):

    this = getattr(data, '_dataset', None)
    if this:
        data = this
    if 'GDALDatasetShadow *' in data.__repr__():
        return data
    else:
        this = getattr(data, 'this', None)
        if this:
            if 'GDALDatasetShadow *' in this.__repr__():
                return this
    if exact:
        raise error.GMAError(f'"{data}" is not a dataset!')

def open_file(in_src, flag = None, allowed_drivers = [], open_options = [], sibling_files = []):
    '''
    Open a raster or vector file as a Dataset.

    Parameters
    ----------
    in_src: str.
        Name of the file to open.
     
    **Optional
    ----------
    flag = int or None. Default None.
        Flag controlling how the Dataset is opened. None for auto.

    allowed_drivers = list. Default [].
        A list of the names of drivers that may attempt to open.

    open_options = dict/list. Default [].
        A dict or list of name=value driver-specific opening options.

    sibling_files = list. Default [].
        A list of filenames that are auxiliary to the main filename.

    Returns
    -------
    Type: GeoDatabase.

    '''
    if flag is None:
        flags = [1, 0]
    else:
        flags = [flag]

    bds = open_ex(in_src, flags, allowed_drivers, open_options, sibling_files)
    return GeoDatabase(bds)

def open_vector(in_src, name_or_id = 0, allowed_drivers = [], open_options = [], sibling_files = []):
    '''
    Open a raster or vector file as a Dataset.

    Parameters
    ----------
    in_src: str.
        Name of the file to open.
     
    **Optional
    ----------
    name_or_id = int or str. Default 0.
        Layer id or name in the GeoDatabase to get.

    allowed_drivers = list. Default [].
        A list of the names of drivers that may attempt to open.

    open_options = dict/list. Default [].
        A dict or list of name=value driver-specific opening options.

    sibling_files = list. Default [].
        A list of filenames that are auxiliary to the main filename.

    Returns
    -------
    Type: Layer.

    '''

    flags = [1|4, 0|4]

    bds = open_ex(in_src, flags, allowed_drivers, open_options, sibling_files)
    gdb = GeoDatabase(bds)
    return gdb.get_layer(name_or_id)

def open_raster(in_src, name_or_id = 0, allowed_drivers = [], open_options = [], sibling_files = []):
    '''
    Open a raster or vector file as a Dataset.

    Parameters
    ----------
    in_src: str.
        Name of the file to open.
     
    **Optional
    ----------
    name_or_id = int or str. Default 0.
        Dataset id or name in the GeoDatabase to get.

    allowed_drivers = list. Default [].
        A list of the names of drivers that may attempt to open.

    open_options = dict/list. Default [].
        A dict or list of name=value driver-specific opening options.

    sibling_files = list. Default [].
        A list of filenames that are auxiliary to the main filename.

    Returns
    -------
    Type: Dataset.

    '''

    flags = [1|2, 0|2]

    bds = open_ex(in_src, flags, allowed_drivers, open_options, sibling_files)
    gdb = GeoDatabase(bds)
    return gdb.get_dataset(name_or_id)

class GeoDatabase:
    '''
    A GeoDatabase wraps a GDAL Dataset object, and provides functions to 
    access its layers and datasets.
    
    '''

    def __init__(self, data = None, driver = None, out_dst = None):
        '''
        Initialize a GeoDatabase object.

        **Optional
        ----------
        data = None or str. Default None.
            If None, create a new empty GeoDatabase. If str, open the file path as GeoDatabase.

        driver = str or None. Default None.
            If data is None, the driver name to create the GeoDatabase.

        out_dst = str or None. Default None.
            If data is None, the output file path to create the GeoDatabase.
            
        '''

        if data is None:
            if driver is None:
                driver = env.VectorConfig.get("exchange.format", 'GPKG')
            ve_driver = VectorDriver(driver)
            ods = ve_driver._create_(out_dst)

            self._geodatabase = _to_geodatabase_shadow_(ods)
            self._options = ve_driver.creation_options

        else:
            if driver or out_dst:
                raise error.GMAError(f'If data is not None, driver and out_dst can not be set!')  
            if isinstance(data, GeoDatabase):
                self._geodatabase = data._geodatabase
            elif isinstance(data, str):
                self._geodatabase = open_file(data)._geodatabase
            else:
                self._geodatabase = _to_geodatabase_shadow_(data)
                if not self._geodatabase:
                    raise error.GMAError(f'Does not support {data} to GeoDataBase!')
                
            self._options = {}

        self._giot = GIOTemporary(self)

    def __del__(self):
        self._giot.close_opened()

    def __getitem__(self, indices):
        '''Sclice[index] GeoDataBase. -> Layer/DataSet.'''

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
                except:
                    return self.get_layer(ind)

    def __iter__(self):

        for ds in self._iter_dataset_():
            yield ds

        for ly in self._iter_layer_():
            yield ly  

    def __repr__(self):
        return f'<GeoDatabase:{self.name}({id(self)})>'

    def __str__(self):
        return f'<GeoDatabase:{self.name}({id(self)})>'
                
    def _close_(self):
        ggdal.Dataset_Close(self._geodatabase)
        del self

    def _get_dataset_path_(self, name_or_id = 0):

        if isinstance(name_or_id, int):
            i = name_or_id
        else:
            i = -1

        for path, ds_info in self._iter_dataset_names_(i):
            if name_or_id in ds_info:
                return path
            
        raise error.GMAError(f'Cannot get the DataSet({name_or_id})') 
        
    def _iter_dataset_(self, **kwargs):
        for path, _ in self._iter_dataset_names_():
            bds = open_ex(path, **kwargs)
            yield Dataset(bds)

    def _iter_dataset_names_(self, i = -1):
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
            if ggdal.Dataset_RasterCount_get(self._geodatabase) == 0:
                return
            if i < 1:
                path = self.link
                name = get_name(path)
                yield self.link, (name, 0)
            else:
                raise error.GMAError(f'Non-existent name or ID({i})!') 
    
    def _iter_layer_(self):
        for i in range(self.layer_count):
            yield self.get_layer(i)

    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
  
        ve_count, ra_count = self.layer_count, self.dataset_count
        item_count = ve_count + ra_count

        col_name = ['Category', 'ID', 'Type', 'Shape', 'Coordinate Reference System']
        if ve_count != 0:
            col_name += ['Geometry', 'ObjectID']
            
        l_fields = len(col_name)
        table = gdata.GMAHTMLTable(l_fields, 1, False) 
        table.add_head(['Name'] + col_name)

        base_infos = {'GeoDataBase Name':self.name, 'Driver':self.driver.name, 'Sub-items Count': item_count}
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
                cate, iid = ['Dataset', i] if i < ra_count else ['Layer', i - ra_count]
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
        Add Layer to GeoDataBase.
        
        Parameters
        ----------
        GMALayer: Layer.
            Another GMA Layer!
            
        **Optional
        ----------
        new_name = str or None. Default None.
            The new name of the added Layer. Default is the added Layer's name.
            
        OverWrite = bool. Default False.
            Whether to force overwrite the layer with the same name.         

        '''
        if isinstance(layer, Layer) is False:
            raise error.TranslateError(f'{layer} is not a GMA Layer!') 

        if new_name is None:
            new_name = layer.name
        else:
            new_name = str(new_name)

        if new_name in self.layer_names:
            if over_write: # 图层存在，但是覆盖模式，则删除原图层 
                kwargs['access_mode'] = 'overwrite'
            else: # 图层存在，但不是覆盖模式，则报错
                raise error.TranslateError(f'Layer "{new_name}" already exists. '
                                           'Use over_write = True to replace it.')
 
        add_gds = layer
        kwargs['dst_layer'] = new_name

        vector_translate(add_gds, self, optional = {'return_result':False}, **kwargs)

    def create_layer(self, name = None, crs = None, gtype = 'Polygon', options = {}):
        '''
        Create a new layer in GeoDatabase.

        **Optional
        ----------
        name = str or None. Default None.
            The name for the new layer. This should ideally not match any existing layer 
            on the datasource. None for randint.

        crs = int, str or CoordinateReferenceSystem. Default None
            The coordinate system to use for the new layer, or None if
            no coordinate system is available.

        gtype = int. Default 'Polygon'.
            Geometry type for the layer. Use 'Polygon' if there
            are no constraints on the types geometry to be written.
            
        options = dict or list. Default [].
            Driver-specific dict or list of `name=value` options.

        Returns
        -------
        Type: Layer
        
        '''
        if name is None:
            name = randint_name()
        if crs is not None:
            crs = CoordinateReferenceSystem(crs)
        else:
            crs = CoordinateReferenceSystem('')
        
        gtype = dtypes.get_gtype(gtype)

        if not options:
            options = self._options

        base_ly = call_gdal_fun(ggdal.Dataset_CreateLayer, self._geodatabase, name, 
                                crs._crs, gtype.code, self._options)
        layer = Layer({'gdb':self._geodatabase, 'layer':base_ly})
        layer._flush_()
        
        return layer 
    
    @property
    def dataset_count(self):
        '''Number of datasets. -> int'''
        return len(self.dataset_names)
    
    @property
    def dataset_names(self):
        '''Names of datasets. --> list[str]'''
        names = [name for _, (name, _) in self._iter_dataset_names_()]
        return names

    def delete_layer(self, name_or_id):
        '''
        Delete a Layer in GeoDataBase.
        
        Parameters
        ----------
        name_or_id: int or str.
            Layer name or ID in GeoDataBase!

        '''
        if isinstance(name_or_id, str):
            name_or_id = name_or_id.lower()
            for i in range(self.layer_count):
                ly = self.get_layer(i)
                if ly.name.lower() == name_or_id:
                    ggdal.Dataset_DeleteLayer(self._geodatabase, i)
                    return
            raise error.GMAError(f"Layer {name_or_id} not found to delete!")    
        elif isinstance(name_or_id, int):
            ggdal.Dataset_DeleteLayer(self._geodatabase, name_or_id)
        else:
            raise error.GMAError(f"Layer {name_or_id} not found to delete!")
        
    @property
    def driver(self):
        '''Database driver. --> VectorDriver/RasterDriver'''
        dr = ggdal.Dataset_GetDriver(self._geodatabase)
        if dr:
            try:
                return VectorDriver(dr)
            except:
                return RasterDriver(dr)
        else:
            return VectorDriver('memory')

    @property
    def files(self):
        '''GeoDatabase associated files. --> list[str]'''
        return ggdal.Dataset_GetFileList(self._geodatabase)

    def get_dataset(self, name_or_id = 0):
        '''
        Get a Dataset in GeoDataBase.
        
        **Optional
        ----------
        name_or_id = int. Default 0.
            Dataset ID or name in the GeoDataBase to get.
            
        Returns
        ----------
        Type: Dataset.
        
        '''
        flags = [1|2, 0|2]
        path = self._get_dataset_path_(name_or_id)
        bds = open_ex(path, flags)
        return Dataset(bds)

    def get_layer(self, name_or_id = 0):
        '''
        Get a Layer in GeoDatabase.

        **Optional
        ----------
        name_or_id = int or str. Default 0.
            Layer id or name in the GeoDatabase to get.
            
        Returns
        ----------
        Type: Layer.  

        '''

        if isinstance(name_or_id, int):
            layer = ggdal.Dataset_GetLayerByIndex(self._geodatabase, name_or_id)
        else:
            layer = ggdal.Dataset_GetLayerByName(self._geodatabase, name_or_id)
        
        if layer is None:
            raise RuntimeError(f'Cannot get the Layer({name_or_id}).') 
        
        glayer = Layer({'gdb': self._geodatabase, 'layer': layer})

        return glayer
    
    @property
    def info(self):
        '''Source metadata. -> dict'''
        return get_info(self._geodatabase)

    def iteritems(self, category = None, **kwargs):
        '''Iterate vector layers and raster datasets. -> iter'''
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
        '''Number of layers. -> int'''
        return ggdal.Dataset_GetLayerCount(self._geodatabase)
    
    @property
    def layer_names(self):
        '''Name of Layers. --> list[str]'''
        names = [self.get_layer(i).name for i in range(self.layer_count)]
        return names
    
    @property
    def link(self):
        '''GeoDatabase path link. --> str'''
        path = get_link(self._geodatabase)
        return path
 
    @property
    def name(self):
        '''GeoDatabase Name. --> str'''
        des = self.link.replace('"', '')
        return get_name(des)

    def query(self, expr, tran_opts = {}, **kwargs):
        '''
        Query the vector Layer with a SpatiaLite SQL expression.

        Parameters
        ---------- 
        expr: str.
            The sql(ite) query string to evaluate.
            
        **Optional
        ----------
        tran_opts = dict. Default {}.
            Other parameters passed to ._aio.layer.vector_translate.

        **kwargs:
            Other parameters passed to ._aio.vrt.VRTGeoDatabase.add_file.
 
        Returns
        ----------
        Type: Layer.        

        '''
        from .vrt import execute_sql

        glayer = execute_sql(self.link, expr, tran_opts = tran_opts, **kwargs)
        
        return glayer

class VirtualVectorGeoDatabase(GeoDatabase):
    '''
    Virtual vector GeoDatabase object for vector data.
    '''
    def __init__(self, gma_lys, **kwargs):
        '''
        Create a VRT GeoDatabase object!

        Parameters
        ----------
        gma_lys: str, GeoDatabase, Layer or list[str/GeoDatabase/Layer].
            Layers, GeoDatabases or paths.

        **Optional
        ----------
        **kwargs:
            Other parameters passed to _algos.geo.vrt.VRTGeoDatabase.add_layer.
        
        '''

        from .vrt import VRTGeoDatabase
        from .layer import _to_layer_shadow_

        layers = []
        for ly in tools.keep_iterable(gma_lys):
            if isinstance(ly, Layer):
                layers.append(ly)
            else:
                ly_sh = _to_layer_shadow_(ly)
                if ly_sh:
                    ly = Layer(ly_sh)
                    layers.append(ly)
                    continue
                if isinstance(ly, GeoDatabase):
                    gdb = ly
                else:
                    gdb_sh = _to_geodatabase_shadow_(ly)
                    if gdb_sh:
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
