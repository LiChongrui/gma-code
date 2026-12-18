# -*- coding: utf-8 -*-

from .base import (BaseDataSet, env, gdata, error)
from .utils import get_indices, get_sel
from .vrt import execute_sql

from .veds import Layer, GMAVectorTranslate
from .rads import DataSet

class GeoDataBase:
    '''GMA DataBase.'''
    def __init__(self, gdatabase):
        
        if isinstance(gdatabase, DataSet):
            self._dataset = gdatabase._dataset
        elif isinstance(gdatabase, BaseDataSet):
            self._dataset = gdatabase
        else:
            raise error.GMAError(f'Does not support {gdatabase} to GeoDataBase!')  

    def AddLayer(self, GMALayer, NewName = None, OverWrite = False, **kwargs):
        '''
        Add Layer to GeoDataBase.
        
        Parameters
        ----------
        GMALayer: Layer.
            Another GMA Layer!
            
        **Optional
        ----------
        NewName = str or None. Default None.
            The new name of the added Layer. Default is the added Layer's name.
            
        OverWrite = bool. Default False.
            Whether to force overwrite the layer with the same name.         

        '''
        if isinstance(GMALayer, Layer) is False:
            raise RuntimeError(f'{GMALayer} is not a GMA Layer!') 

        if NewName is None:
            new_name = GMALayer.Name
        else:
            new_name = str(NewName)

        if new_name in self:
            if OverWrite: # 图层存在，但是覆盖模式，则删除原图层 
                self.DeleteLayer(new_name)
            else: # 图层存在，但不是覆盖模式，则报错
                raise error.TranslateError(f'Layer "{new_name}" already exists. '
                                           'Use OverWrite = True to replace it.')
            
        add_gds = GMALayer 
        kwargs['src_layers'] = GMALayer.Name
        kwargs['dst_layer'] = new_name
        if 'skip_failures' not in kwargs:
            kwargs['skip_failures'] = True
                
        GMAVectorTranslate(add_gds, self, **kwargs)
                         
    def DeleteLayer(self, LYIDOrName):
        '''
        Delete a Layer in GeoDataBase.
        
        Parameters
        ----------
        LYIDOrName: int or str.
            Layer name or ID in GeoDataBase!

        '''

        if isinstance(LYIDOrName, str):
            LYIDOrName = LYIDOrName.lower()
        elif not isinstance(LYIDOrName, int):
            raise error.GMAError(f"Input {type(LYIDOrName)} is not of String or Int type!")
            
        for item in enumerate(self.LayerNames):
            if LYIDOrName in item:
                self._dataset.delete_layer(LYIDOrName)
                return    
        raise error.GMAError(f"Layer {LYIDOrName} not found to delete!")

    @property
    def Metadata(self):
        '''DataBase metadata. -> dict'''
        return self._dataset.metadata
            
    @property
    def Driver(self):
        '''DataBase format. -> str'''
        return self._dataset.driver

    @property
    def DataSetCount(self):
        '''The number of layer. -> int'''
        return self._dataset.raster_count
    
    @property
    def DataSetNames(self):
        '''Names of each DataSet.'''
        return self._dataset.raster_names
    
    @property
    def Name(self):
        '''Raster Name.--> str'''
        return self._dataset.name
    @property
    def LayerCount(self):
        '''The number of layer.'''
        return self._dataset.layer_count
    
    @property
    def LayerNames(self):
        '''Names of each layer.''' 
        return self._dataset.layer_names
    
    def GetDataSet(self, DSIDOrName = 0):
        '''
        Get a DataSet in DataBase.
        
        **Optional
        ----------
        DSIDOrName = int. Default 0.
            DataSet ID or name in the GeoDataBase to get.
            
        Returns
        ----------
        Type: DataSet.
        
        '''
   
        try:
            bds = self._dataset.get_sub_dataset(DSIDOrName)
            gdataset = DataSet(bds)
            return gdataset
        except:
            raise error.GMAError(f'Cannot get the DataSet "{DSIDOrName}" from "{self.Name}".') from None   
            
    def GetLayer(self, LYIDOrName = 0):
        '''
        Get a Layer in DataBase.

        **Optional
        ----------
        LYIDOrName = int or str. Default 0.
            Layer ID or name in the GeoDataBase to get.
            
        Returns
        ----------
        Type: Layer.  

        '''
        try:
            glayer = Layer(self._dataset, layer_id_or_name = LYIDOrName) 
            return glayer
        except:
            raise error.GMAError(f'Cannot get the Layer "{LYIDOrName}" from "{self.Name}".') from None
            
    def RenameLayer(self, LYIDOrName, NewName):
        '''
        Rename the layer name.

        Parameters
        ---------- 
        LYIDOrName: int or str.
            Layer ID or name in GeoDataBase.
            
        NewName: str.
            New Layer name.  
            
        '''
        blayer = self._dataset.get_layer(LYIDOrName)
        blayer.rename(str(NewName))
 
    def SQLQuery(self, SQLExpr, tranOpts = {}, **kwargs):
        '''
        Query the vector Layer with a SpatiaLite SQL expression.

        Parameters
        ---------- 
        SQLExpr: str.
            The query string to evaluate.
            
        **Optional
        ----------
        tranOpts = dict. Default {}.
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        **kwargs:
            Other parameters passed to algos.dataio.vrt.VRTDataSource.add_file.
 
        Returns
        ----------
        Type: Layer.        

        '''

        glayer = execute_sql(self._linked_path, SQLExpr, tran_opts = tranOpts, **kwargs)
        
        return glayer
    
    @property
    def _linked_path(self):
        '''DataSet path link.--> str'''
        return self._dataset.linked_path

    def _get_sql_pragma_function_list_(self, **kwargs):
        '''
        Retrieve the complete list of functions supported by SQLite.
        '''
        return self.SQLQuery("SELECT DISTINCT * FROM pragma_function_list ORDER BY name", 
                             tranOpts = kwargs)

    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
  
        ve_count, ra_count = self.LayerCount, self.DataSetCount
        item_count = ve_count + ra_count

        col_name = ['Category', 'ID', 'Type', 'Shape', 'SpatRef']
        if ve_count != 0:
            col_name += ['Geometry', 'ObjectID']
            
        l_fields = len(col_name)
        table = gdata.GMAHTMLTable(l_fields, 1, False) 
        table.add_head(['Name'] + col_name)

        base_infos = {'GeoDataBase Name':self.Name, 'Driver':self.Driver, 'Sub-items Count': item_count}
        table.set_base_info(base_infos)

        text_stats = []
        if ve_count:
            text_stats.append(f'{ve_count} Vector Layers')
        if ra_count:
            text_stats.append(f'{ra_count} Raster DataSets')
        table.add_text(" + ".join(text_stats))

        max_rows, max_cols = env.JupyterShowMaxShape
        sel_item_range, _ = get_sel(item_count, max_rows)

        def set_data(range_f):
            l = l_fields - 2
            for i in range(*range_f):
                cate, iid, sbitem = self._dataset.get_item(i)
                data = [sbitem.name, cate, iid] + sbitem._jupyter_info[:l]
                table.add_row(data)
        
        set_data(sel_item_range[0])
        if sel_item_range[1] != (0, 0):
            data = ['...'] * (l_fields + 1)
            table.add_row(data)
            set_data(sel_item_range[1])

        return table.to_html()
    
    def __contains__(self, item):
        # 支持多种判断方式
        
        if isinstance(item, str):
            kwargs = {}
            name = item.lower()
        elif isinstance(item, Layer):
            kwargs = dict(Category = 'Layer')
            name = item.Name.lower()
        elif isinstance(item, DataSet):
            kwargs = dict(Category = 'DataSet')
            name = item.Name.lower()
        else:
            return False
        for bdl in self.iteritems(**kwargs):  
            if bdl.Name.lower() == name:
                return True
        return False

    def __iter__(self):
        for item in self.iteritems():
            yield item
    
    def __len__(self):
        '''Len of Layer. -> int'''
        return self.LayerCount + self.DataSetCount
            
    def __repr__(self):
        return f'<GeoDataBase:{self.Name}>'
    
    def __str__(self):
        return f'<GeoDataBase:{self.Name}>'
   
    def iteritems(self, Category = None, **kwargs):
        '''Iterate vector layers and raster datasets.'''
        ra_count = self.DataSetCount
        ve_count = self.LayerCount

        if Category:
            if Category == 'Layer':
                for i in range(ve_count):
                    yield self.GetLayer(i)
            elif Category == 'DataSet':
                for i in range(ra_count):
                    yield self.GetDataSet(i)
            else:
                raise RuntimeError(f'Unknown Category type: {Category}!')
        else:
            for i in range(ra_count):
                yield self.GetDataSet(i)
            for i in range(ve_count):
                yield self.GetLayer(i)

    def __getitem__(self, indices):
        '''Sclice[index] GeoDataBase. -> Layer/DataSet.'''

        indices, dtype = get_indices(indices)

        if dtype not in (int, str):
            raise ValueError('GeoDataBase indices must be int or str type!')    
        else:
            ra_count = self.DataSetCount
            ve_count = self.LayerCount

            if len(indices) != 1:
                raise IndexError('GeoDataBase index out of range!')

            ind = indices[0]
            if dtype == int:
                if ind < ra_count:
                    return self.GetDataSet(ind)
                elif ind < ra_count + ve_count:
                    return self.GetLayer(ind - ra_count)
                else:
                    raise IndexError('GeoDataBase index out of range!')
            elif dtype == str:
                try:
                    return self.GetDataSet(ind)
                except:
                    return self.GetLayer(ind)
        
    def __setitem__(self, indices, value):
        '''Update [index] Layer.'''

        if isinstance(value, Layer) is False:
            raise RuntimeError(f'Only support to set Layer to GeoDataBase!')

        indices, dtype = get_indices(indices)
    
        if dtype != str:
            raise ValueError('GeoDataBase indices must be str type!')   
        else:
            if len(indices) != 1:
                raise IndexError('GeoDataBase index out of range!')
            name = indices[0]
            try:
                self.AddLayer(value, NewName = name)
            except Exception as E:
                raise RuntimeError(f'Target layer("{name}") already exists. Please use the GeoDataBase.AddLayer method to force overwrite.') from None

