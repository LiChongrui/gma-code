# -*- coding: utf-8 -*-

from .base import (BaseDataSet, pd, cached_property, env)
from .utils import get_indices
from .vrt import execute_sql

from .veds import Layer
from .rads import DataSet
from .warp import VectorTranslate

class GeoDataBase:
    '''GMA DataBase.'''
    def __init__(self, GMADataSet):
        
        if isinstance(GMADataSet, DataSet):
            self._dataset = DataSet._dataset
        elif isinstance(GMADataSet, BaseDataSet):
            self._dataset = GMADataSet
        else:
            raise RuntimeError(f'Does not support {GMADataSet} to DataSet!')  

    def AddLayer(self, GMALayer, NewName = None, OverWrite = False):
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
        try:
            if NewName is None:
                Name = GMALayer.Name
            else:
                Name = str(NewName)

            SelLayer = Name in self.LayerNames

            if SelLayer:
                if OverWrite: # 图层存在，但是覆盖模式，则删除原图层 
                    self.DeleteLayer(Name)
                else: # 图层存在，但不是覆盖模式，则报错
                    raise ValueError('already exists')
                
            ov_kwargs = dict(layers = [GMALayer.Name], 
                            layerName = Name,
                            skipFailures = True)
                    
            VectorTranslate(GMALayer._dataset, self._dataset, **ov_kwargs)
                
        except Exception as E:
            Info = f'{type(E).__name__}("""{E.args[0]}""")'
            Info = Info.replace('datasource', 'GeoDataBase').replace('layer', 'Layer')
            
            if 'already exists' in Info:
                raise Exception(f'Layer "{Name}" already exists. '
                                 'Use OverWrite = True to replace it.') from None
            else:
                raise eval(Info) from None
        
        self._clear_caches_()
            
    def DeleteLayer(self, LYIDOrName):
        '''
        Delete a Layer in GeoDataBase.
        
        Parameters
        ----------
        LYIDOrName: int or str.
            Layer name or ID in GeoDataBase!

        '''
        if isinstance(LYIDOrName, str):
            for i, name in enumerate(self.LayerNames):
                if name.lower() == LYIDOrName.lower():
                    self._dataset.delete_layer(i)
                    return
            raise ValueError("Layer %s not found to delete" % LYIDOrName)
        elif isinstance(LYIDOrName, int):
            self._dataset.delete_layer(LYIDOrName)
        else:
            raise TypeError("Input %s is not of String or Int type" % type(LYIDOrName))
            
        self._clear_caches_()
 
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
    def Info(self):
        '''GeoDataBase info. -> DataFrame'''

        GDBInfo = pd.DataFrame(index = ['Source', 'Driver',
                                        'Vector Layers', 'Raster DataSets',
                                        'Metadata'],
                                 columns = ['Value'], dtype = 'object')

        GDBInfo.columns.name = 'Item'
        
        GDBInfo.iat[0, 0] = self._linked_path
        GDBInfo.iat[1, 0] = self.Driver
        GDBInfo.iat[2, 0] = self.LayerCount
        GDBInfo.iat[3, 0] = self.DataSetCount
        GDBInfo.iat[4, 0] = self.Metadata

        return GDBInfo
    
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
            GMAReslut = self._dataset.get_sub_dataset(DSIDOrName)
        except:
            raise RuntimeError(f'Cannot get the DataSet "{DSIDOrName}" from GeoDataBase "{self.Name}".') from None   
            
        GMADataSet = DataSet(GMAReslut)
        
        return GMADataSet
    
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
            NewLayer = Layer(self._dataset, layer_id_or_name = LYIDOrName) 
            return NewLayer
        except:
            raise RuntimeError(f'Cannot get the Layer "{LYIDOrName}" from GeoDataBase "{self.Name}".') from None
            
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
        ReadLayer = self._dataset.get_layer(LYIDOrName)
        ReadLayer.rename(str(NewName))
 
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

        NewLayer = execute_sql(self._linked_path, SQLExpr, tranOpts = tranOpts, **kwargs)
        
        return NewLayer
    
    def _clear_caches_(self):
        '''Clear cache results.'''
        for attr_name, attr_value in self.__class__.__dict__.items():
            if isinstance(attr_value, cached_property):
                if hasattr(self, attr_name):
                    delattr(self, attr_name)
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

        from .utils import getSel, GMAHTMLTable
        ve_count, ra_count = self.LayerCount, self.DataSetCount
        item_count = ve_count + ra_count

        ColName = ['Category', 'ID', 'Type', 'Shape', 'SpatRef']
        if ve_count != 0:
            ColName += ['Geometry', 'ObjectID']
            
        lFields = len(ColName)
        table = GMAHTMLTable(lFields, 1, False) 
        table.addHead(['Name'] + ColName)

        baseInfos = {'GeoDataBase Name':self.Name, 'Driver':self.Driver, 'Sub-items Count': item_count}
        table.set_base_info(baseInfos)

        textStats = []
        if ve_count:
            textStats.append(f'{ve_count} Vector Layers')
        if ra_count:
            textStats.append(f'{ra_count} Raster DataSets')
        table.addText(" + ".join(textStats))

        max_rows, max_cols = env.JupyterShowMaxShape
        selItemRange, _ = getSel(item_count, max_rows)

        def setData(rangeF):
            l = lFields - 2
            for i in range(*rangeF):
                cate, iid, sbitem = self._dataset.get_item(i)
                data = [sbitem.name, cate, iid] + sbitem._jupyter_info[:l]
                table.addRow(data)
        
        setData(selItemRange[0])
        if selItemRange[1] != (0, 0):
            data = ['...'] * (lFields + 1)
            table.addRow(data)
            setData(selItemRange[1])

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
                    yield self.GetLayer(i)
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
            
