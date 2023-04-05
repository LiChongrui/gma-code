# -*- coding: utf-8 -*-

from osgeo import gdal, ogr, osr
import pandas as pd
import numpy as np
from .dtype import *

from ...relation import driver

import os

gdal.UseExceptions()

def Open(InFile, Mode = 0, Methed = 'gma'):
    '''
    Open a raster or vector data file.
    
    Parameters
    ----------
    InFile: str.
        The input file path.

    **Optional
    ----------
    Mode = int. Default 0.
        Read mode. It can be 0 (read-only) or 1 (writable mode). All other settings are considered to be 0.
    
    Methed = str. Default 'gma'.
        Open method. It can be 'gma' or 'osgeo'. All other settings are considered to be 'gma'.
    
    Returns
    ----------
    Multi-dimensional raster: return SubDataSet.
    Other raster: return DataSet.
    Vector: return DataSource.
    
    '''
    if Mode not in [0, 1]:
        Mode = 0
    
    InFile = str(InFile)
    
    # 以 osgeo 的模式打开
    if Methed.lower() == 'osgeo':
        try:
            return gdal.Open(InFile, Mode)
        except:
            return ogr.Open(InFile, Mode)
        
    # 按照 gma 的思路打开
    if os.path.exists(InFile) is False:
        raise RuntimeError(f'Input file {InFile} does not exist!') from None
    
    # 尝试以栅格的方式打开
    try:
        return RasterOpen(InFile, Mode)
  
    except Exception as E:
        if str(E) == 'Read mode error!':
            raise RuntimeError(f'Raster file {InFile} does not support update!') from None
        else:
            pass
    
    # 尝试以矢量的方式打开
    try: 
        return VectorOpen(InFile, Mode)
        
    except Exception as E:
        if str(E) == 'Read mode error!':
            raise RuntimeError(f'Vector file {InFile} does not support update!') from None
        else:
            raise RuntimeError(f'Unable to read {InFile}! Unsupported raster/vector data format!') from None
            
def RasterOpen(InFile, Mode = 0):
    '''
    Open a raster data file.
    
    Parameters
    ----------
    InFile: str.
        The input raster file path.

    **Optional
    ----------
    Mode = int. Default 0.
        Read mode. It can be 0 (read-only) or 1 (writable mode). All other settings are considered to be 0.

    Returns
    ----------
    Multi-dimensional raster: return SubDataSet.
    Other raster: return DataSet.

    '''
    # 尝试以矢量的方式打开
    if Mode == 1:
        UpdateFormat = driver.RasterFormatInfo().UpdatableFormats
        try:
            Driver = gdal.Info(InFile, format = 'json')['driverShortName']
        except:
            raise RuntimeError('Read error!') from None
        if Driver not in UpdateFormat:
            raise RuntimeError('Read mode error!') from None

    try:
        RasterTran = gdal.Open(InFile, Mode)
    except:
        raise RuntimeError('Read error!') from None

    SubDS = RasterTran.GetSubDatasets()
    
    if SubDS == []:
        return DataSet(RasterTran)
    else:
        return SubDataSet(RasterTran)


def VectorOpen(InFile, Mode = 0):
    '''
    Open a vector data file.
    
    Parameters
    ----------
    InFile: str.
        The input vector file path.

    **Optional
    ----------
    Mode = int. Default 0.
        Read mode. It can be 0 (read-only) or 1 (writable mode). All other settings are considered to be 0.

    Returns
    ----------
    Type: DataSource.
    '''

    VectorTran = ogr.Open(InFile, Mode)
    
    if VectorTran is None:
        if Mode == 1: 
            VDS = ogr.Open(InFile)
            if VDS is not None:
                raise RuntimeError('Read mode error!') from None
            else:
                raise RuntimeError('Read error!') from None
        else:
            raise RuntimeError('Read error!') from None    
    else:
        return DataSource(VectorTran)

class SubDataSet:
    '''Raster subdataset.'''
    def __init__(self, RasterTran):
        if isinstance(RasterTran, gdal.Dataset):
            self._RasterTran = RasterTran
            self._SubInfo = self._RasterTran.GetSubDatasets()
            if self._SubInfo == []:
                raise RuntimeError(f'{RasterTran} dot not have SubDataSet!')
        else:
            raise RuntimeError(f'Does not support {RasterTran} to SubDataSet!')
            
    @property        
    def SubInfo(self):
        '''Sub dataset information.'''
        return self._SubInfo
    
    def GetSubDataSet(self, SUBID = 0):
        '''Read a SubDataSet as gma DataSet!
        
        **Optional
        ----------
        SUBID = int. Default 0.
            The ID of the sub dataset to read.
        
        '''
        
        try:
            DSet = gdal.Open(self._SubInfo[SUBID][0])
        except:
            raise RuntimeError(f'Unable to get {SUBID} SubDataSet!') from None    
        
        return DataSet(DSet)
    
class DataSet:
    '''Raster dataset.'''
    def __init__(self, RasterTran):
        if isinstance(RasterTran, gdal.Dataset):
            self._RasterTran = RasterTran
        else:
            raise RuntimeError(f'Does not support {RasterTran} to DataSet!')

    def GetGDALDataset(self):
        '''To gdal.GDALDataset.'''
        return self._RasterTran
    
    @property
    def Info(self):
        '''Raster information.'''
        return gdal.Info(self._RasterTran.GetDescription(), format = 'json')
    
    @property
    def Metadata(self):
        '''Metadata.'''
        return self._RasterTran.GetMetadata_Dict()

    @property
    def Boundary(self):
        '''Boundary.'''
        
        GEOT = self.GeoTransform
        C = self.Columns
        R = self.Rows
        Boundary = [GEOT[0], GEOT[3] + GEOT[-1] * R,
                    GEOT[0] + GEOT[1] * C, GEOT[3]]
        
        return Boundary

    @property
    def Bands(self):
        '''The number of raster bands.'''
        return self._RasterTran.RasterCount

    @property
    def Rows(self):
        '''Raster rows (Y).'''
        return self._RasterTran.RasterYSize

    @property
    def Columns(self):
        '''Raster columns (X).'''
        return self._RasterTran.RasterXSize

    @property
    def Projection(self):
        '''Raster coordinate system/projection.'''
        return self._RasterTran.GetProjection()

    @property
    def GeoTransform(self):
        '''Affine transformation.'''
        return self._RasterTran.GetGeoTransform()

    def ToArray(self, TopRow = 0, LeftColumn = 0, RowSize = None, ColumnSize = None, BandList = None):
        '''
        Reads the raster dataset as a Numpy array.
        
        **Optional
        ----------
        TopRow = int. Default 0.
            The starting row of the data to be read.
        
        LeftColumn = int. Default 0.
            The starting column of the data to be read.
        
        RowSize = int. Default None.
            The number of rows to read from the start row (the row width of the data window). The default (None) is all rows from the start row.
        
        ColumnSize = int. Default None.
            The number of columns to read from the start column (the column width of the data window). Default (None) All columns from the start column.
        
        BandList = int or list. Default None.
            The band number or list of band numbers to be read. Default (None) All bands (numbering starts from 1).
   
        Returns
        ----------
        Type: array.
        
        '''
        Rows = self.Rows
        Columns = self.Columns

        def TestStart(Start, RC):
            '''初始值测试'''
            try:
                Start = round(Start)
                if Start < 0:
                    raise ValueError(f'The start value {Start} must be a non-negative number!') from None
                else:
                    Start = min([Start, RC])
                    return Start
            except:
                raise ValueError(f'The start value {Start} must be a non-negative number!') from None
                    
        def TestSize(Size, RC):
            '''初始值宽度'''
            try:
                Size = round(Size)
                if Size < 0:
                    raise ValueError(f'Width ({Size}) must be non-negative!') from None
                else:
                    if Size > RC:
                        Size = RC
                    return Size
            except:
                raise ValueError(f'Width ({Size}) must be non-negative!') from None            
                          
        TopRow = TestStart(TopRow, Rows)
        LeftColumn = TestStart(LeftColumn, Columns)
        if RowSize is None:
            RowSize = Rows - TopRow
        else:
            RowSize = TestSize(RowSize, Rows)
        if ColumnSize is None:
            ColumnSize = Columns - LeftColumn
        else:
            ColumnSize = TestSize(ColumnSize, Columns)

        ColumnSize = min([ColumnSize, Columns - LeftColumn])
        RowSize = min([RowSize, Rows - TopRow])        
    
        if BandList is None:
            BandListN = None
        else:
            if isinstance(BandList, list) is False:
                BandList = [BandList]
                
            Bands = self._RasterTran.RasterCount
            BandListN = list(set(range(Bands)) & set(BandList))
            BandListN.sort(key = BandList.index)         
            if BandListN == []:
                raise ValueError(f'All values are not in the allowed frequency band 0~{Bands - 1}!')
            BandListN = [B + 1 for B in BandListN]

        return self._RasterTran.ReadAsArray(xoff = LeftColumn, 
                                            yoff = TopRow, 
                                            xsize = ColumnSize, 
                                            ysize= RowSize, 
                                            band_list = BandListN)

    @property
    def DataType(self):
        '''Raster data type.'''
        DTCode = self._RasterTran.GetRasterBand(1).DataType
        DT = 'Float32'
        for k,v in RasterDataType.items():
            if v == DTCode:
                DT = k
        return DT

    @property
    def NoData(self):
        '''Raster nodata values.'''
        return self._RasterTran.GetRasterBand(1).GetNoDataValue()

    @property
    def Driver(self):
        '''Raster format.'''
        Driver = self._RasterTran.GetDriver().ShortName
        return Driver


class DataSource:
    
    def __init__(self, VectorTran):
        
        if isinstance(VectorTran, ogr.DataSource):
            self._VectorTran = VectorTran
        else:
            raise RuntimeError(f'Does not support {VectorTran} to DataSource!')
        
    @property
    def Metadata(self):
        '''Vector metadata.'''
        return self._VectorTran.GetMetadata_Dict()
            
    @property
    def Driver(self):
        '''Vector format.'''
        return self._VectorTran.GetDriver().GetName()
    
    @property
    def LayerCount(self):
        '''The number of layer.'''
        return self._VectorTran.GetLayerCount()
    
    @property
    def LayerNames(self):
        '''Names of each layer.''' 
        LayerCount = self._VectorTran.GetLayerCount()
        LayersName = [self._VectorTran.GetLayer(i).GetName() for i in range(LayerCount)]
        return LayersName
    
    def GetLayer(self, ID):
        '''Get a layer.'''
        try:
            LY = self._VectorTran.GetLayer(ID)
        except:
            raise RuntimeError(f'Unable to read {ID} layer!') from None
        
        if LY is None:
            raise RuntimeError(f'Unable to read {ID} layer! Layer is empty!')
        
        return Layer(LY)  
    
    def GetOGRDataSource(self):
        '''To ogr.DataSource.'''
        return self._VectorTran
        
class Layer:
    
    def __init__(self, GMALayer):
        
        if isinstance(GMALayer, ogr.Layer) is False:
            raise RuntimeError(f'Does not support {GMALayer} to Layer!')
            
        self._LayeriNFO = {}
        
        self._LayeriNFO['Metadata'] = GMALayer.GetMetadata_Dict()
        self._LayeriNFO['GeomType'] = ogr.GeometryTypeToName(GMALayer.GetGeomType())
        self._LayeriNFO['FeatureCount'] = GMALayer.GetFeatureCount()
        
        SpatRef = GMALayer.GetSpatialRef()
        if SpatRef is None:
            Projection = ''
        else:
            Projection = SpatRef.ExportToWkt()
        self._LayeriNFO['Projection'] = Projection
        
        Boundary = GMALayer.GetExtent()
        self._LayeriNFO['Boundary'] = (Boundary[0], Boundary[2], Boundary[1], Boundary[3])
        
        i = n = 0
        Features = []
        while n < self._LayeriNFO['FeatureCount']:
            FU = GMALayer.GetFeature(i)
            if FU is not None:
                Features.append(FU)
                n += 1
            i += 1    
            
        self._LayeriNFO['Features'] = Features
        
        self._Layer = GMALayer
                  
    @property
    def Metadata(self):
        '''Layer metadata.'''
        return self._LayeriNFO['Metadata']
    
    @property
    def GeomType(self):
        '''Geometry type.'''
        return self._LayeriNFO['GeomType']
        
    @property
    def FeatureCount(self):
        '''The number of feature.'''
        return self._LayeriNFO['FeatureCount']
    
    @property
    def Projection(self):
        '''Layer coordinate system/projection.'''
        return self._LayeriNFO['Projection']
    
    @property
    def Boundary(self):
        '''The left, bottom, right, and top borders of the layer.'''
        return self._LayeriNFO['Boundary']

    @property
    def FieldsInfo(self):
        '''The name, data type, precision, and width of each field.'''
        
        FT = self.GetFeature(0)
       
        FieldsInfo = FT.FieldsInfo
        FieldsInfo = FieldsInfo.drop('Values', axis = 1)
        
        return FieldsInfo
    
    def GetAttributeTable(self):
        '''Layer attribute table.'''

        AT = pd.DataFrame()
        
        FT = self.GetFeature(0)
        Fields = FT.Fields
        AT.loc[0, Fields.keys()] = list(Fields.values())
        
        FieldsInfo = FT.FieldsInfo
        FieldsTypes = dict(zip(FieldsInfo['Field Name'], 
                               [OGRFieldToPandasDT(v) for v in FieldsInfo['Data Type Code'].values]))

        for i in range(1, self._LayeriNFO['FeatureCount']):
            
            FT = self._LayeriNFO['Features'][i]
            if isinstance(FT, Feature):
                Fields = FT.Fields
            else:  
                Fields = FT.items()

            AT.loc[i, Fields.keys()] = list(Fields.values())
        
        AT = AT.astype(FieldsTypes)
        return AT
    
    def GetFeature(self, FID = 0):
        '''Get a feature.'''

        try:
            FT = self._LayeriNFO['Features'][FID]
        except:
            raise RuntimeError(f'Unable to read {FID} feature!') from None            
    
        if FT is None:
            raise RuntimeError(f'Unable to read {FID} feature!')
            
        if isinstance(FT, Feature):
            return FT
        else:  
            return Feature(FT) 
    
class Feature:
    
    def __init__(self, GMAFeature):
        
        if isinstance(GMAFeature, ogr.Feature):
            try:  
                self.Projection = GMAFeature.GetGeometryRef().GetSpatialReference().ExportToWkt()
            except:
                self.Projection = 'WGS84'
            self._GeomJson = GMAFeature.ExportToJson(as_object = True)

        else:
            raise RuntimeError(f'Does not support {GMAFeature} to Feature!')

        try:
            self._GeomDict = self._GeomJson['geometry']
            self.GeomType = OGRToGMADT(self._GeomDict['type'])
            if 'Collection' in self.GeomType:
                TPD = self._GeomJson['geometries']
                self.Points = []
                for D in TPD:
                    self.Points.append(D['coordinates'])
            else:
                self.Points = self._GeomDict['coordinates']
                           
        except:
            raise RuntimeError('Feature is empty!') from None
            
        self._GeomDict['crs']  = {'type':'name', "properties":{ "name": self.Projection} }   
        self._Geometry = ogr.CreateGeometryFromJson(str(self._GeomDict))
        
        if self._Geometry is not None:
            
            if self._Geometry.IsValid() is False: 
    
                if 'polygon' in self.GeomType.lower():
                    self._Geometry.CloseRings()
                ValidGeom = self._Geometry.MakeValid()
                if isinstance(ValidGeom, ogr.Geometry):
                    self._Geometry = ValidGeom       
            
        PK = self._GeomJson.keys()
        
        self.Fields = {}
        self.FID = 0
        for k in PK:
            if 'properties' == k:
                self.Fields = self._GeomJson['properties']
            if 'id' == k:
                self.FID = self._GeomJson['id']  

        ColumnsName = ['Field Name', 'Values', 'Data Type', 'Data Type Code', 'Precision', 'Width']
        self.FieldsInfo = pd.DataFrame(columns = ColumnsName)
        ColumnsDT = ['object', 'object','object', 'int64', 'int64', 'int64']
        for f in range(GMAFeature.GetFieldCount()):
            FDR = GMAFeature.GetFieldDefnRef(f)
            self.FieldsInfo.loc[f, ColumnsName] = [FDR.GetName(),
                                                   GMAFeature.GetField(f),
                                                   FDR.GetTypeName(), 
                                                   FDR.GetType(), 
                                                   FDR.GetPrecision(), 
                                                   FDR.GetWidth()]

        self.FieldsInfo = self.FieldsInfo.astype(dict(zip(ColumnsName, ColumnsDT)))
            
    ###########################   新增
    def _ELEGeometry(self):
        '''Unpacking geometry points. Styles are as follows:
            [[[X1, Y1],
              [X2, Y2],
              ...], 
             [[X3, Y3],
              [X4, Y4],
              ...]
             ...]
        '''
        GeomsP = self.Points

        if GeomsP in [[], [[]]]:
            return [[[]]]
        elif isinstance(GeomsP[0], list) is False:
            return [[GeomsP]]
        elif isinstance(GeomsP[0][0], list) is False:
            return [GeomsP]
 
        while isinstance(GeomsP[0], list):
            if isinstance(GeomsP[0][0], list):
                if isinstance(GeomsP[0][0][0], list) is False:
                    break
            GeomsP = sum(GeomsP, [])

        
        return GeomsP
    
    @property
    def Points2D(self):
        '''2-dimensional folding point.'''
        GeomsP = self._ELEGeometry()
        P2D = sum(GeomsP, [])
        return P2D

    @property
    def Boundary(self):
        '''The left, bottom, right, and top borders of the Feature.'''
        Points2D = self.Points2D
        Left, Bottom = np.min(Points2D, axis = 0)[:2]
        Right, Top = np.max(Points2D, axis = 0)[:2]
        return Left, Bottom, Right, Top
        
    @property
    def GeometricCenter(self):
        '''Geometric center of the Feature.'''
        P2D = pd.DataFrame(self.Points2D)
        GC = P2D.mean().to_list()
        return GC
    
    def Reproject(self, OutProjection = 'WGS84'):
        '''Project Feature to another projection.'''
        
        InProj = osr.GetUserInputAsWKT(self.Projection)
        OutProjection = osr.GetUserInputAsWKT(OutProjection)
        
        if OutProjection in [5, 6]:
            raise ValueError(f'Unsupported target coordinate system!')

        OutSpat = osr.SpatialReference(OutProjection)
        FEATSpat = osr.SpatialReference(InProj)
        OutSpat.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER) 
        FEATSpat.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        
        Tran = osr.CreateCoordinateTransformation(FEATSpat, OutSpat)
        
        if self._Geometry is None:
            return self
        elif OutSpat.IsSame(FEATSpat) == 1:
            return self
        
        NewGeometry = self._Geometry.Clone()     

        Info = NewGeometry.Transform(Tran)
        
        def TryCreateFeature(PointNew):
            for i in range(3):
                PointNew = [PointNew]
                JSONP["coordinates"] = PointNew
                NewGeometry= ogr.CreateGeometryFromJson(str(JSONP))
                
                if NewGeometry.IsEmpty() is False:
                    break
                
            return NewGeometry  
        
        
        if Info != 0: 
            PointNew = []
            for ELE in self._ELEGeometry():
                
                Ps = np.array(Tran.TransformPoints(ELE))
                
                LOC = np.isfinite(Ps).any(axis = 1)
                
                Ps = Ps[LOC].tolist()
                if Ps in [[], [[]]]:
                    continue                  
                PointNew.append(Ps)
            
            # 创建一个几何体
            JSONP = {"type":self.GeomType, "coordinates": PointNew}
            JSONP['crs']  = {'type':'name', "properties":{ "name": self.Projection} }  
            NewGeometry = ogr.CreateGeometryFromJson(str(JSONP))
            
            if NewGeometry is None:
                NewGeometry = TryCreateFeature(PointNew)
                
            elif NewGeometry.IsEmpty():
                
                NewGeometry = TryCreateFeature(PointNew)

            if NewGeometry is None:
                raise RuntimeError('Unable to create input points as Feature!')         
 
        # 创建一个几何体
        # FeatureDefn = ogr.FeatureDefn()
        # FeatureDefn.SetGeomType(ogr.wkbUnknown)
        FU = ogr.Feature(ogr.FeatureDefn())
               
        FU.SetGeometry(NewGeometry)
        
        NFeature = Feature(FU)

        NFeature.Fields = self.Fields
        NFeature.FID = self.FID
        
        return NFeature
    
    def Intersection(self, MFeature):
        '''Generates a new feature which is the region of intersection of the two features.'''

        MFeature = MFeature.Reproject(self.Projection)
        
        MFGeom = MFeature._Geometry.Clone()
        FGeom = self._Geometry.Clone()

        if FGeom.Intersects(MFGeom) is False:
            # GEOM = MFGeom.Clone()  
            # GEOM.Empty()
            return None
            # raise RuntimeError('The intersection is empty!') from None

        if FGeom.Contains(MFGeom):
            GEOM = MFGeom
        elif MFGeom.Contains(FGeom):
            GEOM = FGeom
        else:
            GEOM = FGeom.Intersection(MFGeom)
 
        FT = ogr.Feature(ogr.FeatureDefn()) 
        FT.SetGeometry(GEOM)

        NFeature = Feature(FT)

        NFeature.Fields = self.Fields
        NFeature.FID = self.FID
        
        return NFeature

    ###########################          

    @property
    def GeometryCount(self):
        '''The number of geometry.'''
        return self._Geometry.GetGeometryCount()
                  
    @property
    def Area(self):
        '''The area of the feature (current coordinate system unit).'''
        if self.GeometryCount == 0:
            A = self._Geometry.Area()
        elif self.GeometryCount == 1:
            A = self._Geometry.Boundary().Area()
        else: 
            A = sum([self._Geometry.GetGeometryRef(i).Area()
                     for i in range(self.GeometryCount)])       
        return A
    
    @property
    def Length(self):
        '''The length of the feature (current coordinate system unit).'''
        if self.GeometryCount == 0:
            L = self._Geometry.Length()
        elif self.GeometryCount == 1:
            L = self._Geometry.Boundary().Length()
        else:
            L = sum([self._Geometry.GetGeometryRef(i).Boundary().Length()
                     for i in range(self.GeometryCount)])      
        return L
    
    def ExportGeom(self, Type = 'IsoWkt'):
        '''
        Export geometry.
        
        **Optional
        ----------
        Type = str. Default 'IsoWkt'.
            The Format of the exported geometry. Supported types include: 
                
                'GML', 'IsoWkb', 'IsoWkt', 'Json', 'KML', 'Wkb', 'Wkt'
  
        Returns
        ----------
        Type: str.
        
        '''
        
        MM = ['GML', 'IsoWkb', 'IsoWkt', 'Json', 'KML', 'Wkb', 'Wkt']
        if Type not in MM:
            raise ValueError(f'Please select the type from {", ".join(MM)}!')
        Geom = eval(f'self._Geometry.ExportTo{Type}()')

        return Geom
        
