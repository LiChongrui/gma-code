# -*- coding: utf-8 -*-

from ..core.iplib import gdal, os, pd, GDALkwargs
from .veds import Layer
from .rads import DataSet

class GeoDataBase:
    '''GMA DataBase.'''
    def __init__(self, DataBaseTran):
        
        if isinstance(DataBaseTran, gdal.Dataset):
            self._DataBaseTran = DataBaseTran
        else:
            raise RuntimeError(f'Does not support {DataBaseTran} to DataBase!')
        
        self._kwargs = GDALkwargs
        
    def AddLayer(self, GMALayer):
        '''
        Add Layer to GeoDataBase.
        
        Parameters
        ----------
        GMALayer: Layer.
            Another GMA Layer!

        '''
        if isinstance(GMALayer, Layer) is False:
            raise RuntimeError(f'{GMALayer} is not a GMA Layer!') 
        
        try:
            self._DataBaseTran.CopyLayer(GMALayer._GDALDataSet.GetLayer(), GMALayer.Name)
        except Exception as E:
            Info = f'{type(E).__name__}("""{E.args[0]}""")'
            Info = Info.replace('datasource', 'GeoDataBase').replace('layer', 'Layer')
            raise eval(Info) from None
            
    def DeleteLayer(self, LayerName):
        '''
        Delete a Layer in GeoDataBase.
        
        Parameters
        ----------
        LayerName: int or str.
            Layer name or ID in GeoDataBase!

        '''
        try:
            self._DataBaseTran.DeleteLayer(LayerName)
        except Exception as E:
            Info = f'{type(E).__name__}("""{E.args[0]}""")'
            Info = Info.replace('datasource', 'GeoDataBase').replace('layer', 'Layer')
            raise eval(Info) from None
 
    @property
    def Metadata(self):
        '''DataBase metadata.'''
        return self._DataBaseTran.GetMetadata_Dict()
            
    @property
    def Driver(self):
        '''DataBase format.'''
        return self._DataBaseTran.GetDriver().ShortName

    @property
    def DataSetCount(self):
        '''The number of layer.'''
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
    
    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
        return self.Info._repr_html_()

    @property
    def _MDInfo(self):
        '''Data Info.'''
        _MDInfo = self._DataBaseTran.GetSubDatasets()
        
        if _MDInfo == []:
            Path = self._DataBaseTran.GetDescription()
            Name = os.path.splitext(os.path.split(Path)[-1])[0]
            if (self._DataBaseTran.RasterCount == 0):
                MDInfo = {}
            else:
                MDInfo = {Name: Path}
        else:
            MDInfo = {n.split(':')[-1]:n for n, info in _MDInfo}  
        return MDInfo
    
    @property
    def DataSetNames(self):
        '''Names of each DataSet.'''
        
        return list(self._MDInfo)
    
    @property
    def LayerCount(self):
        '''The number of layer.'''
        return self._DataBaseTran.GetLayerCount()
    
    @property
    def LayerNames(self):
        '''Names of each layer.''' 
        LayersName = [self._DataBaseTran.GetLayer(i).GetName() for i in range(self.LayerCount)]
        return LayersName
    
    def GetDataSet(self, DSIDOrName = 0):
        '''
        Get a DataSet in DataBase.
        
        **Optional
        ----------
        DSIDOrName = int. Default 0.
            DataSet ID or name of the DataBase to get.
            
        Returns
        ----------
        Type: DataSet.
        
        '''
   
        try:
            if isinstance(DSIDOrName, int):
                if self.DataSetNames:
                    FileInfo = self._MDInfo[self.DataSetNames[DSIDOrName]]
                else:
                    FileInfo = ''
            else:
                FileInfo = self._MDInfo[DSIDOrName]
                
            DSet = gdal.Open(FileInfo)
        except:
            raise RuntimeError(f'Cannot get the DataSet({DSIDOrName}) from GeoDataBase.') from None    
        
        return DataSet(DSet)
    
    def GetLayer(self, LYIDOrName = 0):
        '''
        Get a Layer in DataBase.

        **Optional
        ----------
        LYIDOrName = int or str. Default 0.
            Layer ID or name of the file to get.
            
        Returns
        ----------
        Type: Layer.  

        '''
        if self.LayerCount == 1 and LYIDOrName == 0:
            LY = self._DataBaseTran
        else:
            try:
                LY = self._DataBaseTran.GetLayer(LYIDOrName)
            except:
                raise RuntimeError(f'Cannot get the Layer({LYIDOrName}) from GeoDataBase.') from None
        
            if LY is None:
                raise RuntimeError(f'Cannot get the Layer({LYIDOrName}) from GeoDataBase.')
            
        GMALayer = Layer(LY) 
        
        return GMALayer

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
            OGRLayer = self._DataBaseTran.ExecuteSQL(SQLExpr, dialect = "SQLITE")
        except Exception as E:
            raise eval(f'{type(E).__name__}("""{E.args[0]}""")') from None
        
        return Layer(OGRLayer)

        
