# -*- coding: utf-8 -*-

from .info import RasterFormatInfo, VectorFormatInfo
from .base import const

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

class RasterFormat(RasterFormatInfo):

    def __init__(self, Format = 'GTiff'):
        super().__init__(Format)
        self.CreationOptions = self._get_creation_opts_()
        
    def SetCreationOptions(self, **kwargs):
        '''Set create options! For more, see .CreationOptionInfo['name']!''' 
        OptionsName = list(self.CreationOptionsInfo['name'])
        SetKeys = list(set(OptionsName) & set(kwargs.keys())) 

        ErrorKeys = list(set(kwargs.keys()) - set(SetKeys))
        if ErrorKeys:
            print(f'Format "{self.Name}" does not support {ErrorKeys}, these will be ignored.\nPlease select options from: {OptionsName}.')

        for k in SetKeys:
            self.CreationOptions[k] = kwargs[k]

    @property    
    def RCOptions(self):
       '''Generate create options list!--> list''' 
       return [f"{k}={v}" for k,v in self.CreationOptions.items()]

    def _get_creation_opts_(self):
        '''根据栅格格式生成创建选项。--> list''' 
        CreationOptionsInfo = self.CreationOptionsInfo
        
        if len(CreationOptionsInfo) == 0:
            CreationOptions = {}
        else:
            CreationOptionsInfo = CreationOptionsInfo.query("default != ''")
            
            CreationOptions = dict(zip(CreationOptionsInfo['name'], CreationOptionsInfo['default']))
            
        return CreationOptions
    
    # def Create(self, Shape = (1, 512, 512), Output = None, DataType = 'Float32'):
    #     '''
    #     Create a raster dataset based on this driver.
        
    #     **Optional
    #     ----------
    #     Shape = list or tuple. Default (1, 512, 512).
    #         Raster dataset shape (bands, rows, columns).

    #     Output = str or None. Default None.
    #         The output raster file path. If it is None, save it in memory!
            
    #     DataType = str or int. Default 'Float32'.
    #         Raster dataset data type.
            
    #     Returns
    #     ----------
    #     Type: DataSet.
    #     '''
        
    #     from ..dataio.utils import CreateRasterEx
    #     from ..dataio.rads import DataSet
          
    #     BaseDS = CreateRasterEx(Shape = Shape, Output = Output, Format = self, 
    #                             DataType = DataType)
        
    #     return DataSet(BaseDS)
        
class VectorFormat(VectorFormatInfo):

    def __init__(self, Format = 'ESRI Shapefile'):

        super().__init__(Format)
        
        self.CreationOptions = self._get_creation_opts_()
        
    def SetCreationOptions(self, **kwargs):
        '''Set create options!''' 
        OptionsName = list(self.CreationOptionsInfo['name'])
        SetKeys = list(set(OptionsName) & set(kwargs.keys()))   
        
        ErrorKeys = list(set(kwargs.keys()) - set(SetKeys))
        
        if ErrorKeys:
            print(f'Format "{self.Name}" does not support {ErrorKeys}, '
                  f'these will be ignored.\nPlease select options from: {OptionsName}.')

        for k in SetKeys:
            self.CreationOptions[k] = kwargs[k]

    @property    
    def VLCOptions(self):
       '''Generate create options list!--> list''' 
       return [f"{k}={v}" for k,v in self.CreationOptions.items()]

    def _get_creation_opts_(self):
        '''根据矢量格式生成创建选项。--> list''' 
        CreationOptionsInfo = self.CreationOptionsInfo
        
        if len(CreationOptionsInfo) == 0:
            CreationOptions = {}
        else:
            CreationOptionsInfo = CreationOptionsInfo.query("default != ''")
            
            CreationOptions = dict(zip(CreationOptionsInfo['name'], CreationOptionsInfo['default']))
            
        return CreationOptions  
    
    # def Create(self, Output = None):
    #     '''
    #     Create a vector Layer based on this driver.

    #     **Optional
    #     ----------
    #     Output = str or None. Default None.
    #         The output raster file path. If it is None, save it in memory!
            
    #     Returns
    #     ----------
    #     Type: Layer.
    #     '''
        
    #     from ..dataio.utils import CreateVectorEx
    #     from ..dataio.veds import Layer 
    #     BaseDS = CreateVectorEx(Output = None, Format = self) 
    #     return Layer(BaseDS)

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
