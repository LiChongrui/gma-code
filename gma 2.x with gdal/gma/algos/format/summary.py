# -*- coding: utf-8 -*-

from .base import pd, ConfigPath

#########################################栅格
class RasterSummary:
    '''Raster format summary.'''
    def __init__(self):

        PARLFile = f'{ConfigPath}/config/rainfo.luo'
        try:
            RAConfig = pd.read_csv(PARLFile, encoding = 'utf-8', keep_default_na = False)
        except:
            raise RuntimeError('The raster configuration file is abnormal, please reinstall gma!') from None
            
        NeedColumns = ['Short Name', 'Creation', 'Copy', 'Geo Referencing', 'Open', 'Raster',
                       'Virtualio', 'Creation Data Types', 'Extension', 'Long Name',
                       'Subdatasets', 'Multidim Raster', 'Vector', 'Feature Styles',
                       'Multiple Vector Layers', 'Coordinate Epoch', 'Connection Prefix',  
                       'Mime Type', 'Creation Field Data Subtypes', 'Creation Field Data Types',
                       'Default Fields', 'Not Null Fields', 'Not Null Geom Fields', 
                       'Unique Fields', 'SQLite Has Column Metadata', 'Libheif Version', 
                       'Create Multi Dimensional', 'Blosc Compress', 'Filters',
                       'Color Table Data Type', 'Update', 'Multiband', 'Compress']
        
        if set(NeedColumns) != set(RAConfig.columns):
            raise RuntimeError('The raster configuration file is abnormal, please reinstall gma!') from None
         
        self._RAConfig = RAConfig.set_index('Short Name')
    
    @property
    def ReadableFormats(self):
        '''Get all readable raster formats.--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Open'] == 'Yes'].index)

    @property
    def CreatableFormats(self):
        '''Get creatable raster formats.--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Creation'] == 'Yes'].index)
    
    @property
    def CopyableFormats(self):
        '''Get copyable raster formats.--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Copy'] == 'Yes'].index)
    
    @property
    def TransformableFormats(self):
        '''Get transformable raster formats.--> set'''
        return set(self._RAConfig.loc[(self._RAConfig['Copy'] == 'Yes') | (self._RAConfig['Creation'] == 'Yes')].index)
    
    @property
    def UpdatableFormats(self):
        '''Get updatable raster formats.--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Update'] == 'Yes'].index)
    
    @property
    def AddableColorTableFormats(self):
        '''Get addablecolortable raster formats.--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Color Table Data Type'].isnull() == False].index)
    
    @property
    def MultibandFormats(self):
        '''Get multi-band raster formats.--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Multiband'] == 'Yes'].index)
    
    @property
    def CompressibleFormats(self):
        '''Get compressible raster formats.--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Compress'].isnull() == False].index)

    def __str__(self):
        return '<RasterSummary>'

    def __repr__(self):
        return '<RasterSummary>'

#########################################矢量
class VectorSummary:
    '''Vector format summary.'''
    def __init__(self):
        
        PARLFile = f'{ConfigPath}/config/veinfo.luo'
        try:
            VEConfig = pd.read_csv(PARLFile, encoding = 'utf-8', keep_default_na = False)
        except:
            raise RuntimeError('The vector configuration file is abnormal, please reinstall gma!') from None
            
        NeedColumns = ['Short Name', 'Coordinate Epoch', 'Creation', 'Copy',
                       'Create Multi Dimensional', 'Default Fields', 'Feature Styles',
                       'Multidim Raster', 'Multiple Vector Layers', 'Non Spatial',
                       'Not Null Fields', 'Not Null Geom Fields', 'Open', 'Raster',
                       'Unique Fields', 'Vector', 'Virtualio', 'Connection Prefix',
                       'Creation Data Types', 'Creation Field Data Subtypes',
                       'Creation Field Data Types', 'Extension', 'Long Name', 'Subdatasets',
                       'OGR Driver', 'SQLite Has Column Metadata', 'Update',
                       'Geo Referencing']
        
        if set(NeedColumns) != set(VEConfig.columns):
            raise RuntimeError('The vector configuration file is abnormal, please reinstall gma!') from None
         
        self._VEConfig = VEConfig.set_index('Short Name')
    
    @property
    def ReadableFormats(self):
        '''Get all readable vector formats.--> set'''
        return set(self._VEConfig.loc[self._VEConfig['Open'] == 'Yes'].index)

    @property
    def CreatableFormats(self):
        '''Get creatable vector formats.--> set'''
        return set(self._VEConfig.loc[self._VEConfig['Creation'] == 'Yes'].index)
    
    @property
    def CopyableFormats(self):
        '''Get copyable vector formats.--> set'''
        return set(self._VEConfig.loc[self._VEConfig['Copy'] == 'Yes'].index)
    
    @property
    def TransformableFormats(self):
        '''Get transformable vector formats.--> set'''
        return set(self._VEConfig.loc[(self._VEConfig['Copy'] == 'Yes') | (self._VEConfig['Creation'] == 'Yes')].index)
    
    @property
    def UpdatableFormats(self):
        '''Get updatable vector formats.--> set'''
        return set(self._VEConfig.loc[self._VEConfig['Update'] == 'Yes'].index)
   
    @property
    def MultiLayersFormats(self):
        '''Get supported Multi-layer vetor formats.--> set'''
        return set(self._VEConfig.loc[self._VEConfig['Multiple Vector Layers'] == 'Yes'].index)
    
    def __str__(self):
        return '<VectorSummary>'

    def __repr__(self):
        return '<VectorSummary>'
    