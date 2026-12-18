# -*- coding: utf-8 -*-

from .iplib import sqlite3, GMA_Data
from .gdata import const, GMAHTMLTable

class FormatDB:
    def __init__(self):
        self._conn = sqlite3.connect(f"{GMA_Data}/format.db")
        self._cursor = self._conn.cursor()  

class FormatInfo(FormatDB):
    
    def __init__(self, Format, Type = 'Raster'):
        super().__init__()
        self._cursor.row_factory = sqlite3.Row

        self.Name = str(Format)

        if Type == 'Raster':
            c_type = 'racreationopt', 'rainfo'
            self._type = 'Raster'
        else:
            c_type = 'velycreationopt', 'veinfo'
            self._type = 'Vector'

        c_template = f'SELECT * FROM {c_type[0]} WHERE FORMAT="{Format}"'
        creation_infos = self._cursor.execute(c_template)
        self._columns = [c_info[0] for c_info in creation_infos.description]
        self._creation_infos = list(creation_infos)

        f_template = f'SELECT * FROM {c_type[1]} WHERE "Short Name"="{Format}"'
        format_info = self._cursor.execute(f_template)
        self._format_info = list(format_info)[0]

        self.CreationOptions = self._get_creation_opts_()

    def _get_creation_opts_(self):
        '''根据矢量格式生成创建选项。--> dict'''
        creation_opt = {}
        for c_info in self._creation_infos:
            default = c_info['default']
            if default:
                name = c_info['name']
                creation_opt[name] = default
        return creation_opt 

    def SetCreationOptions(self, **kwargs):
        '''Set create options! For more, see .CreationOptNames!''' 

        OptionsName = self.CreationOptNames
        ErrorKeys = [k for k in kwargs.keys() if k not in OptionsName]

        if ErrorKeys:
            print(f'Format "{self.Name}" does not support {ErrorKeys}, these will be ignored.\nPlease select options from: {OptionsName}.')

        for k, v in kwargs.items():
            self.CreationOptions[k] = v
    
    @property
    def CreationOptNames(self):
        return [row['Name'] for row in self._creation_infos]

    @property
    def Creatable(self):
        '''Detect whether the target drive supports creation.--> str'''
        return self._format_info['Creation'] 
    
    @property
    def Copyable(self):
        '''Detect whether the target drive supports copy.--> str'''  
        return self._format_info['Copy']
    
    @property
    def Transformable(self):
        '''Get transformable raster formats.--> set'''
        return 'Yes' if (self.Creatable == 'Yes') | (self.Copyable == 'Yes') else 'No'

    @property
    def Details(self):
        '''Get details of raster format.--> dict'''
        return {k:v for k,v in dict(self._format_info).items() if v != ''}
    
    @property
    def GeoReferencing(self):
        '''Check whether the raster format supports georeferencing.--> str'''
        return self._format_info['Geo Referencing']
    
    @property
    def LongName(self):
        '''Raster format long name.--> str'''  
        return self._format_info['Long Name']
    
    @property
    def Extension(self):
        '''Raster format extension.--> str'''    
        Extension = self._format_info['Extension'].split()
        if Extension:
            Extension = Extension[0]
        else:
            Extension = ''
        return Extension

    @property
    def Updatable(self):
        '''Detects whether the target driver can be modified/updated.--> str'''
        return self._format_info['Update'] 

    def _repr_html_(self):

        table = GMAHTMLTable(len(self._columns)-2, 1)
        table.add_head(self._columns[1:])

        for r in self._creation_infos:
            table.add_row(r[1:])

        return table._repr_html_()
    
    def __str__(self):
        return f'<{self._type}Format:{self.Name}>'

    def __repr__(self):
        return f'<{self._type}Format:{self.Name}>'  

class RasterFormat(FormatInfo):
    
    def __init__(self, Format):
        super().__init__(Format, Type = 'Raster')

    @property
    def CompressModes(self):
        '''The compression methods supported by the raster format.--> list'''
        return self._format_info['Compress'].split()

    @property
    def CreationDataTypes(self):
        '''Supported data storage types.--> list'''
        SDTNL = self._format_info['Creation Data Types'].split()
        return SDTNL
    
    @property
    def ColorTableDataTypes(self):
        '''Data types of color table.--> list'''
        CTDTNL = self._format_info['Color Table Data Type'].split()
        return CTDTNL

    @property
    def Multiband(self):
        '''Detect whether the target drive supports multi-band or the number of bands!--> str or list'''
        Multiband = self._format_info['Multiband']
        if Multiband not in ['Yes', 'No']:
            try:
                Multiband = [int(i) for i in Multiband.split()]
            except:
                raise RuntimeError('The raster configuration file is abnormal, please reinstall gma!') from None
        return Multiband
    
    @property    
    def RCOptions(self):
       '''Generate create options list!--> list''' 
       return [f"{k}={v}" for k,v in self.CreationOptions.items()]

class VectorFormat(FormatInfo):
    
    def __init__(self, Format):
        super().__init__(Format, Type = 'Vector')
        
    @property
    def CreationFieldDataTypes(self):
        '''Supported data storage types of field.--> dict'''
        SDTNL = self._format_info['Creation Field Data Types'].split()
        return SDTNL
    
    @property
    def MultiLayer(self):
        '''Detect whether the target drive supports multi-layer.--> str or list'''
        return self._format_info['Multiple Vector Layers']  

    @property    
    def VLCOptions(self):
       '''Generate create options list!--> list''' 
       return [f"{k}={v}" for k,v in self.CreationOptions.items()]
    
class Summary(FormatDB):
    def __init__(self, Type = 'Raster'):
        super().__init__()
        if Type == 'Raster':
            self._template = 'SELECT "Short Name" FROM rainfo WHERE %s'
            self._type = 'Raster'
        else:
            self._template = 'SELECT "Short Name" FROM veinfo WHERE %s'
            self._type = 'Vector'

    def _execute_where_(self, where):
        query = self._cursor.execute(self._template % where)
        res = set(q[0] for q in query) 
        return res
    
    @property
    def ReadableFormats(self):
        '''Get all readable raster formats.--> set'''
        return self._execute_where_('Open="Yes"')
    
    @property
    def CreatableFormats(self):
        '''Get creatable raster formats.--> set'''
        return self._execute_where_('Creation="Yes"')

    @property
    def CopyableFormats(self):
        '''Get copyable raster formats.--> set'''
        return self._execute_where_('Copy="Yes"')
    
    @property
    def TransformableFormats(self):
        '''Get transformable raster formats.--> set'''
        return self._execute_where_('Copy="Yes" OR Creation="Yes"')
    
    @property
    def UpdatableFormats(self):
        '''Get updatable raster formats.--> set'''
        return self._execute_where_('"Update"="Yes"')
    
    def __str__(self):
        return f'<Summary:{self._type}>'

    def __repr__(self):
        return f'<Summary:{self._type}>'

#########################################栅格
class RasterSummary(Summary):
    '''Raster format summary.'''
    def __init__(self):
        super().__init__()
        
    @property
    def AddableColorTableFormats(self):
        '''Get addablecolortable raster formats.--> set'''
        return self._execute_where_('"Creation Data Types"!=""')

    @property
    def MultibandFormats(self):
        '''Get multi-band raster formats.--> set'''
        return self._execute_where_('Multiband="Yes"')

    @property
    def CompressibleFormats(self):
        '''Get compressible raster formats.--> set'''
        return self._execute_where_('Compress!=""')

#########################################矢量
class VectorSummary(Summary):
    '''Vector format summary.'''
    def __init__(self):
        super().__init__(Type = 'Vector')
        
    @property
    def MultiLayersFormats(self):
        '''Get supported Multi-layer vetor formats.--> set'''
        return self._execute_where_('"Multiple Vector Layers"="Yes"')

def GetRasterFormat(Format = 'GTiff'):
    '''
    Get raster format!
    
    **Optional
    ----------
    Format = str. Default 'GTiff'.
        A raster format.     
        
    Returns
    ----------
    Type: class. A RasterFormat class.
    
    '''
    if isinstance(Format, RasterFormat):
        return Format

    return RasterFormat(Format)

def GetVectorFormat(Format = 'ESRI Shapefile'):
    '''
    Get vector format!
    
    **Optional
    ----------
    Format = str. Default 'ESRI Shapefile'.
        A vector format.   
    
    Returns
    ----------
    Type: class. A VectorFormat class.
    
    '''
    if isinstance(Format, VectorFormat):
        return Format

    return VectorFormat(Format)

########################################################################
@const
class Vectors:
   KML = property(lambda self: GetVectorFormat("KML"))
   ODS = property(lambda self: GetVectorFormat("ODS"))
   S57 = property(lambda self: GetVectorFormat("S57"))
   FileGDB = property(lambda self: GetVectorFormat("FileGDB"))
   TIGER = property(lambda self: GetVectorFormat("TIGER"))
   GPKG = property(lambda self: GetVectorFormat("GPKG"))
   LIBKML = property(lambda self: GetVectorFormat("LIBKML"))
   HANA = property(lambda self: GetVectorFormat("HANA"))
   MySQL = property(lambda self: GetVectorFormat("MySQL"))
   PDF = property(lambda self: GetVectorFormat("PDF"))
   INTERLIS1 = property(lambda self: GetVectorFormat("INTERLIS 1"))
   MITAB = property(lambda self: GetVectorFormat("MITAB"))
   AmigoCloud = property(lambda self: GetVectorFormat("AmigoCloud"))
   PostgreSQL = property(lambda self: GetVectorFormat("PostgreSQL"))
   GPX = property(lambda self: GetVectorFormat("GPX"))
   GeoJSON = property(lambda self: GetVectorFormat("GeoJSON"))
   ESRIShapefile = property(lambda self: GetVectorFormat("ESRI Shapefile"))
   Memory = property(lambda self: GetVectorFormat("Memory"))
   Geoconcept = property(lambda self: GetVectorFormat("Geoconcept"))
   CSV = property(lambda self: GetVectorFormat("CSV"))
   CARTO = property(lambda self: GetVectorFormat("CARTO"))
   GMT = property(lambda self: GetVectorFormat("GMT"))
   MSSQLSpatial = property(lambda self: GetVectorFormat("MSSQLSpatial"))
   VDV = property(lambda self: GetVectorFormat("VDV"))
   MapML = property(lambda self: GetVectorFormat("MapML"))
   GeoJSONSeq = property(lambda self: GetVectorFormat("GeoJSONSeq"))
   GML = property(lambda self: GetVectorFormat("GML"))
   DXF = property(lambda self: GetVectorFormat("DXF"))
   PGDump = property(lambda self: GetVectorFormat("PGDump"))
   Elasticsearch = property(lambda self: GetVectorFormat("Elasticsearch"))
   JML = property(lambda self: GetVectorFormat("JML"))
   WAsP = property(lambda self: GetVectorFormat("WAsP"))
   DGN = property(lambda self: GetVectorFormat("DGN"))
   INTERLIS2 = property(lambda self: GetVectorFormat("INTERLIS 2"))
   IDB = property(lambda self: GetVectorFormat("IDB"))
   Selafin = property(lambda self: GetVectorFormat("Selafin"))
   MongoDBv3 = property(lambda self: GetVectorFormat("MongoDBv3"))
   OCI = property(lambda self: GetVectorFormat("OCI"))
   SQLite = property(lambda self: GetVectorFormat("SQLite"))
   GeoRSS = property(lambda self: GetVectorFormat("GeoRSS"))
   XLSX = property(lambda self: GetVectorFormat("XLSX"))
   netCDF = property(lambda self: GetVectorFormat("netCDF"))
   FlatGeobuf = property(lambda self: GetVectorFormat("FlatGeobuf"))
   NGW = property(lambda self: GetVectorFormat("NGW"))
   DGNv8 = property(lambda self: GetVectorFormat("DGNv8"))
   GPSBabel = property(lambda self: GetVectorFormat("GPSBabel"))
   MVT = property(lambda self: GetVectorFormat("MVT"))

   __str__ = lambda self: '<Vector>'
   __repr__ = lambda self: '<Vector>'

@const
class Rasters:
   Terragen = property(lambda self: GetRasterFormat("Terragen"))
   DDS = property(lambda self: GetRasterFormat("DDS"))
   GS7BG = property(lambda self: GetRasterFormat("GS7BG"))
   PNG = property(lambda self: GetRasterFormat("PNG"))
   VICAR = property(lambda self: GetRasterFormat("VICAR"))
   COG = property(lambda self: GetRasterFormat("COG"))
   BLX = property(lambda self: GetRasterFormat("BLX"))
   HDF4Image = property(lambda self: GetRasterFormat("HDF4Image"))
   HF2 = property(lambda self: GetRasterFormat("HF2"))
   RST = property(lambda self: GetRasterFormat("RST"))
   LCP = property(lambda self: GetRasterFormat("LCP"))
   DTED = property(lambda self: GetRasterFormat("DTED"))
   ERS = property(lambda self: GetRasterFormat("ERS"))
   PDS4 = property(lambda self: GetRasterFormat("PDS4"))
   PostGISRaster = property(lambda self: GetRasterFormat("PostGISRaster"))
   ISIS3 = property(lambda self: GetRasterFormat("ISIS3"))
   GPKG = property(lambda self: GetRasterFormat("GPKG"))
   RMF = property(lambda self: GetRasterFormat("RMF"))
   FIT = property(lambda self: GetRasterFormat("FIT"))
   Rasterlite = property(lambda self: GetRasterFormat("Rasterlite"))
   HFA = property(lambda self: GetRasterFormat("HFA"))
   BMP = property(lambda self: GetRasterFormat("BMP"))
   FITS = property(lambda self: GetRasterFormat("FITS"))
   MFF2 = property(lambda self: GetRasterFormat("MFF2"))
   CTable2 = property(lambda self: GetRasterFormat("CTable2"))
   ARG = property(lambda self: GetRasterFormat("ARG"))
   PDF = property(lambda self: GetRasterFormat("PDF"))
   EHdr = property(lambda self: GetRasterFormat("EHdr"))
   Zarr = property(lambda self: GetRasterFormat("Zarr"))
   AAIGrid = property(lambda self: GetRasterFormat("AAIGrid"))
   JP2OpenJPEG = property(lambda self: GetRasterFormat("JP2OpenJPEG"))
   USGSDEM = property(lambda self: GetRasterFormat("USGSDEM"))
   XPM = property(lambda self: GetRasterFormat("XPM"))
   VRT = property(lambda self: GetRasterFormat("VRT"))
   CEOS = property(lambda self: GetRasterFormat("CEOS"))
   KRO = property(lambda self: GetRasterFormat("KRO"))
   NWT_GRD = property(lambda self: GetRasterFormat("NWT_GRD"))
   ISCE = property(lambda self: GetRasterFormat("ISCE"))
   SIGDEM = property(lambda self: GetRasterFormat("SIGDEM"))
   WEBP = property(lambda self: GetRasterFormat("WEBP"))
   NTv2 = property(lambda self: GetRasterFormat("NTv2"))
   BYN = property(lambda self: GetRasterFormat("BYN"))
   ADRG = property(lambda self: GetRasterFormat("ADRG"))
   ISIS2 = property(lambda self: GetRasterFormat("ISIS2"))
   RRASTER = property(lambda self: GetRasterFormat("RRASTER"))
   ZMAP = property(lambda self: GetRasterFormat("ZMAP"))
   GTiff = property(lambda self: GetRasterFormat("GTiff"))
   MRF = property(lambda self: GetRasterFormat("MRF"))
   NITF = property(lambda self: GetRasterFormat("NITF"))
   MEM = property(lambda self: GetRasterFormat("MEM"))
   JPEG = property(lambda self: GetRasterFormat("JPEG"))
   SAGA = property(lambda self: GetRasterFormat("SAGA"))
   CALS = property(lambda self: GetRasterFormat("CALS"))
   Leveller = property(lambda self: GetRasterFormat("Leveller"))
   WMS = property(lambda self: GetRasterFormat("WMS"))
   PCRaster = property(lambda self: GetRasterFormat("PCRaster"))
   EXR = property(lambda self: GetRasterFormat("EXR"))
   KMLSuperoverlay = property(lambda self: GetRasterFormat("KMLSuperoverlay"))
   XYZ = property(lambda self: GetRasterFormat("XYZ"))
   ENVI = property(lambda self: GetRasterFormat("ENVI"))
   ROI_PAC = property(lambda self: GetRasterFormat("ROI_PAC"))
   GSBG = property(lambda self: GetRasterFormat("GSBG"))
   R = property(lambda self: GetRasterFormat("R"))
   ELAS = property(lambda self: GetRasterFormat("ELAS"))
   ILWIS = property(lambda self: GetRasterFormat("ILWIS"))
   BAG = property(lambda self: GetRasterFormat("BAG"))
   MFF = property(lambda self: GetRasterFormat("MFF"))
   SQLite = property(lambda self: GetRasterFormat("SQLite"))
   SGI = property(lambda self: GetRasterFormat("SGI"))
   GIF = property(lambda self: GetRasterFormat("GIF"))
   netCDF = property(lambda self: GetRasterFormat("netCDF"))
   PCIDSK = property(lambda self: GetRasterFormat("PCIDSK"))
   PAux = property(lambda self: GetRasterFormat("PAux"))
   BT = property(lambda self: GetRasterFormat("BT"))
   MBTiles = property(lambda self: GetRasterFormat("MBTiles"))
   PNM = property(lambda self: GetRasterFormat("PNM"))
   __str__ = lambda self: '<Raster>'
   __repr__ = lambda self: '<Raster>'
