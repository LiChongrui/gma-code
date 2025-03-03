# -*- coding: utf-8 -*-

from .base import (BaseDataSet, pd, env, cached_property)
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
            
            try:
                SelLayer = Layer(self._dataset, layer_id_or_name = Name)
            except:
                SelLayer = None
                
            if SelLayer:
                if OverWrite: # 图层存在，但是覆盖模式，则删除原图层 
                    self.DeleteLayer(Name)
                else: # 图层存在，但不是覆盖模式，则报错
                    raise ValueError('already exists')
                    
            VectorTranslate(GMALayer._dataset, 
                            self._dataset, layers = [GMALayer.Name], 
                            layerName = Name,
                            skipFailures = True)
                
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
        '''DataBase info. -> DataFrame'''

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
            raise RuntimeError(f'Cannot get the DataSet({DSIDOrName}) from GeoDataBase.') from None   
            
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
            if env.VectorReadMode != 1:
                return NewLayer
            else:
                return NewLayer.Copy()
        except:
            raise RuntimeError(f'Cannot get the Layer({LYIDOrName}) from GeoDataBase.') from None
            
    def RenameLayer(self, LYIDOrName, NewName):
        '''
        Rename the layer name.

        Parameters
        ---------- 
        LYIDOrName: int or str.
            Layer ID or name in GeoDataBase.
            
        NewName: tr.
            New Layer name.  
            
        '''
        ReadLayer = self._dataset.get_layer(LYIDOrName)
        ReadLayer.rename(str(NewName))
 
    def SQLQuery(self, SQLExpr, tranOpts = {}, *args, **kwargs):
        '''
        Query the vector Layer with a SpatiaLite SQL expression.

        Parameters
        ---------- 
        SQLExpr: str.
            The query string to evaluate.
            
        **Optional
        ----------
        tranOpts = dict. Default {}.
            Vector translate options. For more, see algos.dataio.warp.VectorTranslateOptions.
 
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

    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
        fmt = pd.io.formats.format
        
        max_rows = pd.get_option("display.max_rows")
        min_rows = pd.get_option("display.min_rows")
        max_cols = pd.get_option("display.max_columns")

        df = self._sub_items_info
        formatter = fmt.DataFrameFormatter(df,
                                           bold_rows = True,
                                           max_rows=max_rows,
                                           min_rows=min_rows,
                                           max_cols=max_cols,
                                           show_dimensions = False,
                                           )
        repr_html = fmt.DataFrameRenderer(formatter).to_html(notebook=True)
        
        summary = (f'<p>{self.LayerCount} Vector Layers + '
                   f'{self.DataSetCount} Raster DataSets</p>')
        repr_html += summary
   
        return repr_html

    @property
    def _sub_items_info(self):
        '''DataSet path link.--> str'''
        LDInfo = pd.DataFrame(self._dataset.sub_dataset_info).T
        LDInfo.insert(0, 'Category', 'DataSet')
        LDInfo.insert(1, 'ID', range(len(LDInfo)))

        VDInfo = pd.DataFrame(self._dataset.layer_info).T
        VDInfo.insert(0, 'Category', 'Layer')    
        VDInfo.insert(1, 'ID', range(len(VDInfo)))
        
        DBInfo = pd.concat([LDInfo, VDInfo]).fillna('')
        
        ColName = ['Category', 'ID', 'Type', 'Shape', 'SpatRef', 
                   'Geometry', 'ObjectID']
        if DBInfo.empty:
            DBInfo = pd.DataFrame(columns = ColName)
        else:
            DBInfo.columns = ColName[:DBInfo.shape[1]]
            
        DBInfo.columns.name = 'Name'
        return DBInfo
    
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
             
    def iteritems(self, **kwargs):
        '''Iterate vector layers and raster datasets.'''
        df = self._sub_items_info
        if 'Name' in kwargs:
            sel_result = df.loc[df.index == kwargs['Name']]
            kwargs.pop('Name')
        else:
            sel_result = df
            
        if kwargs: 
            sql = ''
            for k, sel_v in kwargs.items():
                if isinstance(sel_v, (int, float, str)):
                    sel_v = [sel_v]
                sql_sel = ''
                for v in sel_v:
                    if isinstance(v, (int, float)):
                        sql_sel += str(v) + ','
                    elif isinstance(v, str):
                        sql_sel += f'"{v}",' 
                sql_sel = f'''`{k}` in ({sql_sel[:-1]})'''   
                sql += (sql_sel + ' & ')
                
            sel_result = sel_result.query(sql[:-3])
        
        for n, D in sel_result.iterrows():
            
            if D['Category'] == 'Layer':
                yield self.GetLayer(n)
            elif D['Category'] == 'DataSet':
                yield self.GetDataSet(n)
