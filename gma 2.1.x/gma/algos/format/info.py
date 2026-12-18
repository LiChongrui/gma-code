# -*- coding: utf-8 -*-

from .base import pd
from .summary import RasterSummary, VectorSummary, ConfigPath

class RasterFormatInfo:
    
    def __init__(self, Format):
        RAConfig = RasterSummary()._RAConfig
        self.Name = str(Format)
        
        SUPFormats = list(RAConfig.index)
        if self.Name not in SUPFormats:
            raise TypeError(f'Unsupported driver formats: {Format}! Please select one from: {SUPFormats}.') from None
        self._details = RAConfig.loc[self.Name, :].to_dict()
        self._details['Short Name'] = self.Name

    def __str__(self):
        return f'<RasterFormatInfo:{self.Name}>'

    def __repr__(self):
        return f'<RasterFormatInfo:{self.Name}>'  
      
    @property
    def CreationOptionsInfo(self):
        '''Gets creation information supported by a raster driver.--> DataFrame'''   
        return self._get_creation_opts_info_()

    @property
    def Creatable(self):
        '''Detect whether the target drive supports creation.--> str'''
        return self._details['Creation'] 
    
    @property
    def Copyable(self):
        '''Detect whether the target drive supports copy.--> str'''   
        return self._details['Copy']
    
    @property
    def Transformable(self):
        '''Get transformable raster formats.--> set'''
        return 'Yes' if (self.Creatable == 'Yes') | (self.Copyable == 'Yes') else 'No'

    @property
    def Details(self):
        '''Get details of raster format.--> dict'''
        return {k:v for k,v in self._details.items() if v != ''}
     
    @property
    def CompressModes(self):
        '''The compression methods supported by the raster format.--> list'''
        return self._details['Compress'].split()
    
    @property
    def GeoReferencing(self):
        '''Check whether the raster format supports georeferencing.--> str'''
        return self._details['Geo Referencing']
    
    @property
    def LongName(self):
        '''Raster format long name.--> str'''  
        return self._details['Long Name']
    
    @property
    def Extension(self):
        '''Raster format extension.--> str'''    
        Extension = self._details['Extension'].split()
        if Extension:
            Extension = Extension[0]
        else:
            Extension = ''
        return Extension
    
    @property
    def CreationDataTypes(self):
        '''Supported data storage types.--> list'''
        SDTNL = self._details['Creation Data Types'].split()
        return SDTNL
    
    @property
    def ColorTableDataTypes(self):
        '''Data types of color table.--> list'''
        CTDTNL = self._details['Color Table Data Type'].split()
        return CTDTNL
    
    @property
    def Updatable(self):
        '''Detects whether the target driver can be modified/updated.--> str'''
        return self._details['Update'] 
    
    @property
    def Multiband(self):
        '''Detect whether the target drive supports multi-band or the number of bands!--> str or list'''
        Multiband = self._details['Multiband']
        if Multiband not in ['Yes', 'No']:
            try:
                Multiband = [int(i) for i in Multiband.split()]
            except:
                raise RuntimeError('The raster configuration file is abnormal, please reinstall gma!') from None
        return Multiband
    
    def _get_creation_opts_info_(self):
        '''Gets creation information supported by a raster driver.--> DataFrame'''
        
        PARLFile = f'{ConfigPath}/config/racreationopt.luo'
        
        try:
            RACOption = pd.read_csv(PARLFile, encoding = 'utf-8', keep_default_na = False)
        except:
            raise RuntimeError('The raster configuration file is abnormal, please reinstall gma!') from None
            
        NeedColumns = ['name', 'type', 'description', 'default', 'Value', 'min', 
                       'max', 'alias', 'maxsize', 'FORMAT']
        
        if set(NeedColumns) != set(RACOption.columns):
            raise RuntimeError('The raster configuration file is abnormal, please reinstall gma!') from None
            
        RACOption = RACOption.set_index('FORMAT') 
            
        DEL = []
        try:
            CData = RACOption.loc[self.Name]
            
            for c in CData.columns:
                if c in ['name','default']:
                    continue
                if CData[c].isna().all() == True:
                    DEL.append(c) 
            CData = CData.drop(columns = DEL).reset_index(drop=True) 
            CData[CData.columns] = CData[CData.columns].astype('object')
        except:
            CData = pd.DataFrame(columns = ['name', 'default'])
        
        return CData

class VectorFormatInfo:
    
    def __init__(self, Format):
        VEConfig = VectorSummary()._VEConfig
        self.Name = str(Format)
        
        SUPFormats = list(VEConfig.index)
        if self.Name not in SUPFormats:
            raise TypeError(f'Unsupported driver formats: {Format}! Please select one from: {SUPFormats}.') from None

        self._details = VEConfig.loc[self.Name, :].to_dict()
        self._details['Short Name'] = self.Name
        
    def __str__(self):
        return f'<VectorFormatInfo:{self.Name}>'

    def __repr__(self):
        return f'<VectorFormatInfo:{self.Name}>'   
        
    @property
    def CreationOptionsInfo(self):
        '''Gets creation information supported by a raster driver.--> DataFrame'''   
        return self._get_creation_opts_info_()
     
    @property
    def Details(self):
        '''Get details of vector format.--> dict'''
        return {k:v for k,v in self._details.items() if v != ''}
    
    @property
    def GeoReferencing(self):
        '''Check whether the vector format supports georeferencing.--> str'''
        return self._details['Geo Referencing']
    
    @property
    def LongName(self):
        '''Vector format long name.--> str'''  
        return self._details['Long Name']
    
    @property
    def Extension(self):
        '''Vector format extension.--> str'''    
        Extension = self._details['Extension'].split()
        if Extension:
            Extension = Extension[0]
        else:
            Extension = ''
        return Extension
    
    @property
    def CreationFieldDataTypes(self):
        '''Supported data storage types of field.--> dict'''
        SDTNL = self._details['Creation Field Data Types'].split()
        return SDTNL
    
    @property
    def Updatable(self):
        '''Detects whether the target driver can be modified/updated.--> str'''
        return self._details['Update'] 
    
    @property
    def MultiLayer(self):
        '''Detect whether the target drive supports multi-layer.--> str or list'''
        return self._details['Multiple Vector Layers']  

    @property
    def Creatable(self):
        '''Detect whether the target drive supports Creation.--> str'''
        return self._details['Creation']  
    
    @property
    def Copyable(self):
        '''Detect whether the target drive supports copy.--> str'''   
        return self._details['Copy']

    @property
    def Transformable(self):
        '''Get transformable raster formats.--> set'''
        return 'Yes' if (self.Creatable == 'Yes') | (self.Copyable == 'Yes') else 'No'
    
    def _get_creation_opts_info_(self):
        '''Gets creation information supported by a vector driver.--> DataFrame'''
        
        PARLFile = f'{ConfigPath}/config/velycreationopt.luo'
        try:
            RACOption = pd.read_csv(PARLFile, encoding = 'utf-8', keep_default_na = False)
        except:
            raise RuntimeError('The vector configuration file is abnormal, please reinstall gma!') from None
            
        NeedColumns = ['FORMAT', 'name', 'type', 'description', 'default', 'alias', 'Value',
                       'deprecated_alias', 'min', 'max']
        
        if set(NeedColumns) != set(RACOption.columns):
            raise RuntimeError('The vector configuration file is abnormal, please reinstall gma!') from None
            
        RACOption = RACOption.set_index('FORMAT') 
            
        DEL = []
        try:
            CData = RACOption.loc[self.Name]
            
            for c in CData.columns:
                if c in ['name','default']:
                    continue
                if CData[c].isna().all() == True:
                    DEL.append(c) 
            CData = CData.drop(columns = DEL).reset_index(drop=True) 
            CData[CData.columns] = CData[CData.columns].astype('object')
        except:
            CData = pd.DataFrame(columns = ['name', 'default'])
        
        return CData
