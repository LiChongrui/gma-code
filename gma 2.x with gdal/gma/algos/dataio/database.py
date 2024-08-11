# -*- coding: utf-8 -*-

from .warp import VectorTranslate
from .base import (_gdal, _ogr, BaseDataSet, os, pd, env, cached_property)
from .utils import _MEMTempPath, LoadJson

from .veds import Layer
from .rads import DataSet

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
                
            accessMode = 'append'
            if Name in self.LayerNames:
                if OverWrite:
                    accessMode = 'overwrite'
                else:
                    raise Exception(f'Layer "{Name}" already exists.')

            VectorTranslate(GMALayer._dataset, self._dataset, 
                            accessMode = accessMode, 
                            layers = GMALayer.Name,
                            layerName = Name
                            )
        except Exception as E:
            Info = f'{type(E).__name__}("""{E.args[0]}""")'
            Info = Info.replace('datasource', 'GeoDataBase').replace('layer', 'Layer')
            raise eval(Info) from None
            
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
                if name == LYIDOrName:
                    _gdal.Dataset_DeleteLayer(self._dataset, i)
                    return
            raise ValueError("Layer %s not found to delete" % LYIDOrName)
        elif isinstance(LYIDOrName, int):
            _gdal.Dataset_DeleteLayer(self._dataset, LYIDOrName)
        else:
            raise TypeError("Input %s is not of String or Int type" % type(LYIDOrName))
 
    @property
    def Metadata(self):
        '''DataBase metadata. -> dict'''

        MeDict = self._source_information
        
        return MeDict.get('metadata', {}) 
            
    @property
    def Driver(self):
        '''DataBase format. -> str'''
        Driver = _gdal.Dataset_GetDriver(self._dataset)
        return _gdal.Driver_ShortName_get(Driver)

    @property
    def DataSetCount(self):
        '''The number of layer. -> int'''
        return len(self.DataSetNames)  
    
    @property
    def Info(self):
        '''DataBase info. -> DataFrame'''
        
        LDInfo = pd.DataFrame(index = self.DataSetNames)
        LDInfo['Type'] = 'DataSet'
        LDInfo['ID'] = range(self.DataSetCount)

        VDInfo = pd.DataFrame(index = self.LayerNames)
        VDInfo['Type'] = 'Layer'
        VDInfo['ID'] = range(self.LayerCount)
        
        DBInfo = pd.concat([LDInfo, VDInfo])
        
        DBInfo.columns.name = 'Name'

        return DBInfo
    
    @cached_property
    def Name(self):
        '''Raster Name.--> str'''
        Des = self._dataset_link.replace('"', '')
        return os.path.basename(os.path.splitext(Des)[0])
    
    @property
    def DataSetNames(self):
        '''Names of each DataSet.'''
        
        return list(self._dataset_info)
    
    @property
    def LayerCount(self):
        '''The number of layer.'''
        return _gdal.Dataset_GetLayerCount(self._dataset)
    
    @property
    def LayerNames(self):
        '''Names of each layer.''' 
        
        def _GetName(i):
            
            GDALLayer = _gdal.Dataset_GetLayerByIndex(self._dataset, i)
            
            return _ogr.Layer_GetName(GDALLayer)
            
        LayersName = [_GetName(i) for i in range(self.LayerCount)]
        
        return LayersName
    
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
            if isinstance(DSIDOrName, int):
                if self.DataSetNames:
                    FileInfo = self._dataset_info[self.DataSetNames[DSIDOrName]]
                else:
                    FileInfo = ''
            else:
                FileInfo = self._dataset_info[DSIDOrName]
                
            GMAReslut = _gdal.Open(FileInfo)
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
            ReadLayer = Layer(self._dataset, layer_id_or_name = LYIDOrName) 
            if env.VectorReadMode != 1:
                return ReadLayer
            else:
                # return ReadLayer.SQLQuery(f'SELECT * FROM {ReadLayer.Name}')
                return ReadLayer.Copy()
        except:
            raise RuntimeError(f'Cannot get the Layer({LYIDOrName}) from GeoDataBase.') from None
            
    def RenameLayer(self, LYIDOrName, NewName):
        '''
        Rename the layer' name to the new name.

        Parameters
        ---------- 
        LYIDOrName: int or str.
            Layer ID or name in GeoDataBase.
            
        NewName: tr.
            New Layer name.  
            
        '''        
        ReadLayer = Layer(self._dataset, layer_id_or_name = LYIDOrName) 
        
        _ogr.Layer_Rename(ReadLayer._layer, str(NewName))
        
    def SQLQuery(self, SQLExpr):
        '''
        Query the vector Layer with a SpatiaLite SQL expression.

        Parameters
        ---------- 
        SQLExpr: str.
            The query string to evaluate.
 
        Returns
        ----------
        Type: Layer.        

        '''
        
        try:
            GMAResult = VectorTranslate(self._dataset, _MEMTempPath(), 
                                        SQLDialect = "SQLITE",
                                        SQLStatement = SQLExpr
                                        )
             
        except Exception as E:
            raise eval(f'{type(E).__name__}("""{E.args[0]}""")') from None
        
        return Layer(GMAResult)
    

    @property
    def _dataset_info(self):
        '''Data Info.'''
        SDMeta = self.Metadata.get('SUBDATASETS', {})

        if SDMeta:
            N, D = [], []
            for k, v in SDMeta.items():
                if k.endswith('_NAME'):
                    N.append(v) 
                if k.endswith('_DESC'):
                    D.append(v.split()[1])  
            SDDict = dict(zip(D, N))    
        else: 
            SDDict = {}
            if (_gdal.Dataset_RasterCount_get(self._dataset) != 0):
                Path = _gdal.MajorObject_GetDescription(self._dataset).replace('"', '')
                Name = os.path.basename(Path).split('.')[0]
                SDDict[Name] = Path
    
        return SDDict
    
    @cached_property
    def _dataset_link(self):
        '''DataSet path link.--> str'''
        return _gdal.MajorObject_GetDescription(self._dataset)

    def __str__(self):
        return f'<GeoDataBase:{self.Name}>'

    def __repr__(self):
        return f'<GeoDataBase:{self.Name}>'

    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
        return self.Info._repr_html_()
    
    @cached_property
    def _source_information(self):
        '''Source information.'''
        opt = ['-json', '-mdd', 'all']
        MeStr = _gdal.InfoInternal(self._dataset, _gdal.new_GDALInfoOptions(opt))
        MeDict = LoadJson(MeStr)        
        return MeDict         
