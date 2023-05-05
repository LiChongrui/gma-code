# -*- coding: utf-8 -*-

from ..core.iplib import ogr, osr, gdal, pd, np
from ..core import dtype, check
from ..core.spat import SpatialReference
from ..core.format import VEFORProcessing

class DataSource:
    '''Multi dimensional vectior layers.'''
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
            
        GMALayer = Layer(LY) 
        
        return GMALayer
    
    def _ToOGRDataSource(self):
        '''To ogr.DataSource.'''
        return self._VectorTran
    
    def _ToGDALDataSet(self):
        '''To gdal.DataSource.'''
        return gdal.OpenEx(self._VectorTran.GetDescription())
        
class Layer:
    
    def __init__(self, GMALayer):

        if isinstance(GMALayer, ogr.Layer) is False:
            raise RuntimeError(f'Does not support {GMALayer} to Layer!')
            
        self._LayeriNFO = {}
        
        self._LayeriNFO['Metadata'] = GMALayer.GetMetadata_Dict()
        self._LayeriNFO['GeomType'] = dtype.OGRToGMADT(GMALayer.GetGeomType())
        self._LayeriNFO['FeatureCount'] = GMALayer.GetFeatureCount()
        self._LayeriNFO['Name'] = GMALayer.GetName()
        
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
        
        self._OGRDataSource = ogr.GetDriverByName('Memory').CreateDataSource('')
        self._OGRDataSource.CopyLayer(GMALayer, self.Name)
        
    def ToDataSource(self):
        '''To GMA DataSource.'''
        return DataSource(self._OGRDataSource)
               
    def _ToGDALDataSet(self):
        '''To GDAL DataSet.'''
        Driver = gdal.GetDriverByName('Memory')
        GDALDataSet = Driver.Create('', 0, 0, 0, 0)
        GDALDataSet.CopyLayer(self._OGRDataSource.GetLayer(0), self.Name)
        
        return GDALDataSet

    @property
    def Name(self):
        '''Layer name.'''
        return self._LayeriNFO['Name']
                  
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
                               [dtype.OGRFieldToPandasDT(v) for v in FieldsInfo['Data Type Code'].values]))

        for i in range(1, self._LayeriNFO['FeatureCount']):
            
            FT = self._LayeriNFO['Features'][i]
            if isinstance(FT, Feature):
                Fields = FT.Fields
            else:  
                Fields = FT.items()

            AT.loc[i, Fields.keys()] = list(Fields.values())
        
        AT = AT.astype(FieldsTypes)
        return AT

    def _CreatLayer(self):
        '''创建图层'''
        Proj = SpatialReference(self.Projection)._Spat
        self._oDS = ogr.GetDriverByName('Memory').CreateDataSource('')
        OGTD = dtype.GMAToOGRCode(self.GeomType)
        self._oLayer = self._oDS.CreateLayer(self.Name, srs = Proj,
                                             geom_type = OGTD)

    def _CheckGMALayer(self, MLayer):
        '''转到 GMA Layer'''
        if isinstance(MLayer, Layer) is False:
            raise RuntimeError(f'{MLayer} is not a GMA Layer!')
        else:
            return MLayer

    def Clip(self, MLayer):
        '''
        Clip off areas that are not covered by the method layer.
        
        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!
  
        Returns
        ----------
        Type: Layer.
        
        '''
        
        MLayer = self._CheckGMALayer(MLayer)._OGRDataSource.GetLayer(0)
        L0 = self._OGRDataSource.GetLayer(0)
        self._CreatLayer()
        
        L0.Clip(MLayer, self._oLayer,
                options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES']
                )

        return Layer(self._oLayer)
    
    def Erase(self, MLayer):
        '''
        Remove areas that are covered by the method layer.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!
  
        Returns
        ----------
        Type: Layer.

        '''
        MLayer = self._CheckGMALayer(MLayer)._OGRDataSource.GetLayer(0)
        L0 = self._OGRDataSource.GetLayer(0)
        self._CreatLayer()
        
        L0.Erase(MLayer, self._oLayer,
                options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES']
                )

        return Layer(self._oLayer)

    def Intersection(self, MLayer):
        '''
        Intersection of two layers.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!
  
        Returns
        ----------
        Type: Layer.
        
        '''
        MLayer = self._CheckGMALayer(MLayer)._OGRDataSource.GetLayer(0)
        L0 = self._OGRDataSource.GetLayer(0)
        self._CreatLayer()
        
        L0.Intersection(MLayer, self._oLayer,
                        options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES']
                        )

        return Layer(self._oLayer)

    def Union(self, MLayer):
        '''
        Union of two layers.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!
  
        Returns
        ----------
        Type: Layer.
        
        '''
        MLayer = self._CheckGMALayer(MLayer)._OGRDataSource.GetLayer(0)
        L0 = self._OGRDataSource.GetLayer(0)
        self._CreatLayer()
        
        L0.Union(MLayer, self._oLayer,
                 options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES']
                 )

        return Layer(self._oLayer)

    def Update(self, MLayer):
        '''
        Update this layer with features from the update layer.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!
  
        Returns
        ----------
        Type: Layer.
        
        '''
        MLayer = self._CheckGMALayer(MLayer)._OGRDataSource.GetLayer(0)
        L0 = self._OGRDataSource.GetLayer(0)
        self._CreatLayer()
        
        L0.Update(MLayer, self._oLayer,
                 options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES']
                 )

        return Layer(self._oLayer)

    def SymDifference(self, MLayer):
        '''
        Symmetrical difference of two layers.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!
  
        Returns
        ----------
        Type: Layer.

        '''
        MLayer = self._CheckGMALayer(MLayer)._OGRDataSource.GetLayer(0)
        L0 = self._OGRDataSource.GetLayer(0)
        self._CreatLayer()
        
        L0.SymDifference(MLayer, self._oLayer,
                         options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES']
                         )

        return Layer(self._oLayer)  
    
    def SaveAs(self, Output, Format = 'ESRI Shapefile'):
        '''
        Save Layer as a vector file.

        Parameters
        ----------
        Output: str.
            The output vector file path.
            
        **Optional
        ----------
        Format = str. Default 'ESRI Shapefile'.
            Output file format. For other formats, see vesp.ToOtherFormat.    

        Returns
        ----------
        Type: Layer.

        '''
        VePro = VEFORProcessing(Format)
        Output = check.ParentPath(Output, VePro.Format)

        oDS = ogr.GetDriverByName(VePro.Format).CreateDataSource(Output)        
        oDS.CopyLayer(self._OGRDataSource.GetLayer(0), self.Name)
        
        del oDS
        
    def ToDataSet(self, Resolution = 1, Attribute = None, Boundary = None):
        '''
        Translate Layer to DataSet!
        
        **Optional
        ----------
        Resolution = float. Default '1'.
            Resolution of the DataSet.
            
        Attribute = str or None. Default None.
            The attribute table to be translated. By default (None), the DataSet will be generated with 0 and 1.
            
        Boundary = tuple. Default None.
            The four boundaries of the interpolation result are the minimum longitude (left), 
            the minimum latitude (bottom), the maximum longitude (right), and the maximum 
            latitude (top). The default (None) is the boundary of the input Layer.
            
        Returns
        ----------
        Type: DataSet.  
        
        '''
        from .rads import DataSet

        Resolution = check.ValueType(Resolution, 'preal') 
        Projection = self.Projection
  
        # 1. ogr.Layer
        OGRLayer = self._OGRDataSource.GetLayer(0)

        # 2. 创建数据集
        # 2.1 计算 X, Y 分辨率
        if Boundary is None:
            XMin, YMin, XMax, Ymax = self.Boundary
        else:
            XMin, YMin, XMax, Ymax = check.INITBoundary(Boundary)
            
        SH = Resolution * 0.5
        XLON = int(np.ceil((XMax - XMin + SH) / Resolution))
        YLAT = int(np.ceil((Ymax -SH - YMin) / Resolution))
        
        # 2.2 构建仿射变化
        Transform = (XMin, Resolution, 0, Ymax, 0, -Resolution)
        
        FieldsInfo = self.FieldsInfo
        
        # 2.3 构建转换参数
        if Attribute is None:
            Options = {'burn_values': [1]}
            GDALDTCode = 1        
        elif Attribute in self.FieldsInfo['Field Name'].values:
            OGRFDT = FieldsInfo.loc[FieldsInfo['Field Name'] == Attribute, 'Data Type'].to_list()[0]
            GDALDTCode = dtype.OGRFieldDTToGDALCode(OGRFDT)
            GMADT = dtype.GDALCodeToGMA(GDALDTCode)
            if GMADT == 0:
                raise TypeError(f'Unsupported attribute data type {OGRFDT}!') 
            # NoData = dtype.GetDefaultNoDataValue(GMADT)
            Options = {'options': [f'ATTRIBUTE={Attribute}']}  
        else:
            raise TypeError(f'Attribute name "{Attribute}" does not exist, please choose one from {list(FieldsInfo["Field Name"])}!') 
    
        # 2.4 创建栅格数据集
        GDALDataSet = gdal.GetDriverByName('MEM').Create('', XLON, YLAT, 1, GDALDTCode)
        GDALDataSet.SetProjection(Projection)
        GDALDataSet.SetGeoTransform(Transform) 
        GDALDataSet.GetRasterBand(1).SetNoDataValue(0)
        
        # 3. 转换
        gdal.RasterizeLayer(GDALDataSet, [1], OGRLayer, **Options) 
        
        return DataSet(GDALDataSet)
    
    def Reproject(self, NewProj):
        '''
        Reproject to another coordinate system.
        
        Parameters
        ----------
        NewProj: str or int.
            The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters.

        Returns
        ----------
        Type: Layer.
        
        '''
        OutProj = SpatialReference(NewProj).Export()    
        Options = gdal.VectorTranslateOptions(format = 'Memory',
                                              skipFailures = True,
                                              makeValid = True, 
                                              dstSRS = OutProj)
 
        GDALResult = gdal.VectorTranslate("", self._ToGDALDataSet(), options = Options)
        
        return Layer(GDALResult.GetLayer(0))

    def FixGeometry(self):
        '''
        Fix invalid geometric features in Layer.
        
        Returns
        ----------
        Type: Layer.
        
        '''        

        Options = gdal.VectorTranslateOptions(format = 'Memory',
                                              accessMode = 'overwrite',
                                              skipFailures = True,
                                              makeValid = True)

        GDALResult = gdal.VectorTranslate("", self._ToGDALDataSet(), options = Options)
        
        return Layer(GDALResult.GetLayer(0))       
        
        
    def ToOtherGeomType(self, NewGeomType = 'MultiPolygon'):        
        '''
        Change the geometric type of Layer.
    
        **Optional
        ----------
        NewGeomType = str. Default 'MultiPolygon'.
            Output geometry type. Supported geometry type include:
    
                'Point', 'MultiPoint', 'Line', 'MultiLine', 'Polygon', 'MultiPolygon'.
                
        Returns
        ----------
        Type: Layer.
    
        '''                                             
        GType = dtype.GMAToOGRDT(NewGeomType)
        
        Options = gdal.VectorTranslateOptions(format = 'Memory',
                                              skipFailures = True,
                                              makeValid = True, 
                                              geometryType = GType)
    
        GDALResult = gdal.VectorTranslate("", self._ToGDALDataSet(), options = Options)
        
        return Layer(GDALResult.GetLayer(0))    
    
    def Simplify(self, Tolerance = 0):
        '''
        Simplify geometries in the Layer.

        **Optional
        ----------
        Tolerance = float. Default 0.0.
            Tolerance allowed when simplifying geometric features.

        Returns
        ----------
        Type: Layer.
        
        '''
        Tolerance = check.ValueType(Tolerance, 'ureal')
        
        Drive = ogr.GetDriverByName('Memory')
        DS = Drive.CopyDataSource(self._OGRDataSource, '') 
        
        SLayer = DS.GetLayer(0)
        
        for F in range(SLayer.GetFeatureCount(), -1, -1):
            
            FT = SLayer.GetFeature(F)
            if FT is None:
                continue
            NN = FT.GetGeometryRef()
            # 删除空面
            if NN is None:
                SLayer.DeleteFeature(F)  
                continue
             
            NNValid = NN.Simplify(Tolerance)
            
            FT.SetGeometry(NNValid)
            SLayer.SetFeature(FT)      
        
        return Layer(SLayer)
    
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
            self.GeomType = dtype.OGRToGMADT(self._GeomDict['type'])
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
    def GeomPoints(self):
        '''Geometric points.'''
        return self.Points
    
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
        OutSpat = SpatialReference(OutProjection)._Spat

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
            BOU = self._Geometry.Boundary()
            if BOU is None:
                L = 0
            else:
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
        
