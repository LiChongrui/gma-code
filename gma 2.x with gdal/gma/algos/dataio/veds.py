# -*- coding: utf-8 -*-

from . import dtype
from .warp import VectorTranslate
from .base import (_gdal, _ogr, _osr, BaseDataSet, BaseFeature, BaseFieldDefn, 
                   pd, np, io, Iterable, cached_property, lru_cache, check, env)

from .utils import _MEMTempPath, LoadJson, GetResolution

from .spatref import SpatialReference

class Layer:
    
    def __init__(self, GMALayer, **kwargs):
        
        if isinstance(GMALayer, Layer):
            self._dataset = GMALayer._dataset
            self._layer = GMALayer._layer

        elif isinstance(GMALayer, BaseDataSet): 
            self._dataset = GMALayer
            layer_id_or_name = kwargs.get('layer_id_or_name', 0)
            if isinstance(layer_id_or_name, int):
                self._layer = _gdal.Dataset_GetLayerByIndex(self._dataset, layer_id_or_name)
            else:
                self._layer = _gdal.Dataset_GetLayerByName(self._dataset, layer_id_or_name)    
        else:
            raise RuntimeError(f'Does not support {GMALayer} to Layer!')
 
        self._geom_col = _ogr.Layer_GetGeometryColumn(self._layer)
        if self._geom_col == '':
            self._geom_col = 'geometry'
            
        self._feature_defn = _ogr.Layer_GetLayerDefn(self._layer)
        
        self._fid_col = _ogr.Layer_GetFIDColumn(self._layer)
        if self._fid_col == '':
            self._fid_col = 'ROWID'
            
        self._encoding = 'UTF-8'
        
        self._geom_at_df = None
        
    @cached_property    
    def AttributeTable(self):
        '''Get layer attribute table. -> DataFrame'''
        def _read_csv_(PathOrStrIO):
            try:
                AT = pd.read_csv(PathOrStrIO, low_memory = False,
                                 keep_default_na = False, 
                                 encoding = self._encoding)
                
                if len(self._field_names) == 1:
                    AT = AT.iloc[:, [0]]
            except:
                data = (ft._iter_field_value_() for ft in self)
                
                AT = pd.DataFrame(data, columns = self._field_names)  
            return AT

        # 写入属性表信息到内存（二进制）
        Driver = _gdal.Driver_ShortName_get(_gdal.Dataset_GetDriver(self._dataset)).upper()
        VSI = self._dataset_link.lower().startswith('/vsimem/')

        if Driver == 'CSV' and not VSI:
            VirtualCSVPath = self._dataset_link
            return _read_csv_(VirtualCSVPath)
  
        elif Driver in ['GPKG', 'SQLITE'] and not VSI:
            import sqlite3#, os, tempfile
            
            # fd, VirtualCSVPath = tempfile.mkstemp()
            # _gdal.CopyFile(self._dataset_link, VirtualCSVPath)
            VirtualCSVPath = self._dataset_link
            
            conn = sqlite3.connect(VirtualCSVPath)

            AT = pd.read_sql_query(f"SELECT {', '.join(self._field_names)} FROM {self.Name}", conn)
            
            conn.close()
            # os.close(fd)
            # os.remove(VirtualCSVPath)
            return AT
        else:

            VirtualCSVPath = _MEMTempPath('.csv')

            ## 将属性表写入虚拟文件
            VectorTranslate(self._dataset, VirtualCSVPath, format = "CSV", 
                            layers = [self.Name])

            # 以读取的方式打开虚拟文件
            VirtualCSVFile = _gdal.VSIFOpenL(VirtualCSVPath, 'r')
            _gdal.VSIFSeekL(VirtualCSVFile, 0, 2)  # 将文件指针移动到文件末尾
            FileSize = _gdal.VSIFTellL(VirtualCSVFile)  # 获取当前文件指针位置
            _gdal.VSIFSeekL(VirtualCSVFile, 0, 0)  # 将文件指针移动到文件开头
            
            ATIO = _gdal.VSIFReadL(1, FileSize, VirtualCSVFile)
            DataBytes = bytes(ATIO).decode(self._encoding, errors = 'replace')
            _gdal.VSIFCloseL(VirtualCSVFile)
        
            # 使用 Pandas 读取二进制属性表数据
            AT = _read_csv_(io.StringIO(DataBytes))
    
            _gdal.Unlink(VirtualCSVPath)

            return AT

    @cached_property
    def Boundary(self):
        '''The left, bottom, right, and top borders of the layer. -> tuple'''

        try:
            Boundary = _ogr.Layer_GetExtent(self._layer)
            Boundary = (Boundary[0], Boundary[2], Boundary[1], Boundary[3])
        except:
            Boundary = (0, 0, 1, 1)
              
        return Boundary
    
    def Buffer(self, Distance = 10, LineSide = 'Both', Dissolve = False):
        '''
        Creates buffer polygons around input features to a specified distance.
        
        **Optional
        ----------
        Distance = float. Default 10.
            The distance around the input features that will be buffered. 
            
        LineSide = str. Default 'Both'.
            Specifies the sides of the input features that will be buffered. May be 'Both',
            'Left' or 'Right'. 'Both' is only supported for Polygon.
            
        Dissolve = bool. Default False.
            Whether to dissolve the buffers into one feature.

        Returns
        ----------
        Type: Layer.  
        
        '''        
        
        Distance = check.ValueType(Distance, 'real')
        LineSide = check.ValueType(LineSide, 'str')
        Dissolve = check.ValueType(Dissolve, 'bool')
             
        if 'polygon' in self.GeomType.lower():
            if LineSide != 'Both':
                raise ValueError('Polygon data does not support single-side buffering.')
           
        if LineSide == 'Left':            
            MDSQL = f'ST_SingleSidedBuffer({self._geom_col}, {Distance}, {1})'
        elif LineSide == 'Right':
            MDSQL = f'ST_SingleSidedBuffer({self._geom_col}, {Distance}, {0})'
        else:
            MDSQL = f'ST_Buffer({self._geom_col}, {Distance})'

        if Dissolve == True:
            MDSQL = f'ST_Union({MDSQL})'
            
        SQLStatement = f'SELECT {MDSQL} AS geom,* FROM "{self.Name}"'

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
        return GMALayer 
    
    @lru_cache
    def CalculateGeometry(self, Length = True, Area = True, Circularity = False, NumPoints = True,
                          NumGeometries = True, Centroid = False, GeomCenter = False):
        '''
        Calculate geometry attribute. 

        **Optional
        ----------
        Length = bool. Default True.
            Whether to calculate the length of a line or the perimeter of a polygon.
            GeoGCS: deg; ProjCS:m.
            
        Area = bool. Default True.
            Whether to calculate the area of the polygon. GeoGCS: deg2; ProjCS:m2.
            
        Circularity = bool. Default False.  
            Whether to computes the Circularity Index from the given Geometry.
            
        NumPoints = bool. Default True.
            Whether to count the number of inflection points.

        NumGeometries = bool. Default True.
            Whether to count the number of geometries.
            
        Centroid = bool. Default False.
            Whether to calculate the centroid of geometric.
            
        GeomCenter = bool. Default False.
            Whether to calculate the geometric center.
        
        Returns
        ----------
        Type: DataFrame.
        '''
        
        Select = f'''ST_GeometryType({self._geom_col}) AS GeomType,'''

        if Length is True:
            Select += f'''CASE 
                            WHEN ST_GeometryType({self._geom_col}) LIKE "%POLYGON%" 
                            THEN ST_Perimeter({self._geom_col})
                            ELSE ST_Length({self._geom_col})
                          END AS Length,'''            

        if Area is True:
            Select += f'''ST_Area({self._geom_col}) AS Area,'''  
  
        if Circularity is True:
            Select += f'''Circularity({self._geom_col}) AS Circularity,'''  

        if NumPoints is True:
            Select += f'''ST_NPoints({self._geom_col}) AS NumPoints,'''    

        if NumGeometries is True:
            Select += f'''ST_NumGeometries({self._geom_col}) AS NumGeometries,''' 

        if Centroid is True:
            Select += f'''ST_X(ST_Centroid({self._geom_col})) AS CentroidX,
                         ST_Y(ST_Centroid({self._geom_col})) AS CentroidY,''' 

        if GeomCenter is True:
            Select += f'''ST_X(ST_PointOnSurface({self._geom_col})) AS GeomCenterX,
                         ST_Y(ST_PointOnSurface({self._geom_col})) AS GeomCenterY,''' 

                         
        SQLStatement = f'''SELECT *,{Select[:-1]} FROM "{self.Name}"'''    

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        return GMALayer

    
    def CalculateSummaryStatistics(self, Statistics, Case, StatisticsTypes = 'mean'):
        '''
        Calculates summary statistics for fields in a table.
        
        Parameters
        ----------
        Statistics: str or list.
            Specifies the numeric field or fields containing the attribute values 
            that will be used to calculate the specified statistic. Multiple statistic 
            and field combinations can be specified. 
            
        Case: str or list.
            The field or fields in the input that will be used to calculate statistics 
            separately for each unique attribute value (or combination of attribute values
            when multiple fields are specified).
            
        **Optional
        ----------    
        StatisticsTypes = def, list of def, dict or str. Default 'mean'(numpy.mean).
            If list of functions passed, the resulting pivot table will have hierarchical
            columns whose top level are the function names (inferred from the function
            objects themselves). If dict is passed, the key is column to aggregate and value
            is function or list of functions. 
            
            Including: 'first', 'last', 'min', 'max', 'sum', 'mean', 'median', 
            function, string function name, list of functions and/or function names, 
            dict of axis labels -> functions, function names or list of such.
            
        Returns
        ----------
        Type: DataFrame.

        '''
        try:
            SummaryStatistics = pd.pivot_table(self.AttributeTable, values = Statistics, 
                                               index = Case, aggfunc = StatisticsTypes)
        except Exception as E:
            raise eval(f'{type(E).__name__}("""{E.args[0]}""")') from None
            
        if isinstance(SummaryStatistics.columns, pd.MultiIndex):
            SummaryStatistics.columns = SummaryStatistics.columns.map('_'.join)
        
        SummaryStatistics.reset_index(inplace = True) 
        
        return SummaryStatistics    
    
    def Centroid(self):
        '''
        The points representing the centroid of each geometry.

        Returns
        ----------
        Type: Layer.

        '''
        SQLStatement = (f'SELECT ST_Centroid({self._geom_col}) AS geom,*'
                        f'FROM "{self.Name}"')

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
        return GMALayer
    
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

        MLayer = self._norm_mlayer_(MLayer)
        
        NewLayer = self._copy_empty_layer_()
        
        _ogr.Layer_Clip(self._layer, MLayer._layer, NewLayer._layer,
                        options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES'],
                        callback = env.CallBack
                        )
        
        return Layer(NewLayer)    
    
    
    def Collect(self, FieldName = None):
        '''
        Collect features based on field values.

        **Optional
        ----------    
        FieldName = str, list or None. Default None.
            The field name(s) used to merge Features! If it's None, then dissolve all features.
  
        Returns
        ----------
        Type: Layer.

        '''
        
        if FieldName is None:
            Group = ''
        else:
            ATNames = set(self._field_names)
            FieldName = set([FieldName]) if isinstance(FieldName, str) else set(FieldName)
            if FieldName.issubset(ATNames) is False:
                raise ValueError(f'{list(FieldName - ATNames)} are not attribute table field names.')
    
            SQLField =  '","'.join(FieldName)
            Group = f'GROUP BY "{SQLField}"'
        
        MDSQL = f'ST_Collect({self._geom_col})'
        SQLStatement = f'''SELECT {MDSQL} AS geom,* FROM "{self.Name}" {Group}'''
        
        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
        return GMALayer
    
    def ConcaveHull(self):
        '''
        The concave hull of a geometry is the smallest concave Polygon containing 
        all the points in each geometry.

        Returns
        ----------
        Type: Layer.

        '''
        
        MDSQL = f'ST_ConcaveHull({self._geom_col})'
        SQLStatement = f'''SELECT {MDSQL} AS geom FROM "{self.Name}"'''
        
        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
        return GMALayer

    def ConvexHull(self):
        '''
        The convex hull of a geometry is the smallest convex Polygon containing all 
        the points in each geometry.

        Returns
        ----------
        Type: Layer.

        '''
        
        MDSQL = f'ST_ConvexHull({self._geom_col})'
        SQLStatement = f'''SELECT {MDSQL} AS geom FROM "{self.Name}"'''

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
        return GMALayer
    
    def Copy(self, Name = None):
        '''
        Copy Layer self.
        
        Returns
        ----------
        Type: Layer.         
        
        '''   
        Name = None if Name is None else str(Name)
        GMADataSet = VectorTranslate(self._dataset,
                                     _MEMTempPath(), 
                                     layers = [self.Name],
                                     layerName = Name)
        
        return Layer(GMADataSet)

    def DelaunayTriangulation(self, Tolerance = 0):
        '''
        Return a Delaunay triangulation of the vertices of the geometry.
        
        **Optional
        ----------
        Tolerance = float. Default 0.0.
            Snapping tolerance to use for improved robustness.
   
        Returns
        ----------
        Type: Layer.

        '''
    
        Tolerance = check.ValueType(Tolerance, 'ureal')
        
        MDSQL = f'ST_DelaunayTriangulation(ST_Collect({self._geom_col}), {Tolerance})'
        SQLStatement = f'SELECT {MDSQL} AS geom FROM "{self.Name}"' 
 
        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        GMALayer = GMALayer._dec_multi_geom_()
        
        return GMALayer

    def Dissolve(self, FieldName = None):
        '''
        Dissolve features based on field values.

        **Optional
        ----------    
        FieldName = str, list or None. Default None.
            The field name(s) used to merge Features! If it's None, then dissolve all features.
 
        Returns
        ----------
        Type: Layer.

        '''

        if FieldName is None:
            Group = ''
        else:
            FieldName = set([FieldName]) if isinstance(FieldName, str) else set(FieldName)
            ATNames = set(self._field_names)
            
            if FieldName.issubset(ATNames) is False: 
                raise ValueError(f'{list(FieldName - ATNames)} are not attribute table field names.')
    
            SQLField =  '","'.join(FieldName)
            Group = f'GROUP BY "{SQLField}"'
            
        MDSQL = f'ST_Union({self._geom_col})'
            
        SQLStatement = f'''SELECT {MDSQL} AS geom,* FROM "{self.Name}" {Group}'''

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
        return GMALayer

    def Distance(self, MLayer, DMethod = None, UseEllipsoid = False, DensifyFract = 0.1):
        '''
        Calculates the distance between all geometric shapes within two Layers. 
        
        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!
            
        **Optional
        ----------
        DMethod = str or None. Default None.
            Calculate method. May be None(normal distance), 'Hausdorff' or 'Frechet'.

        UseEllipsoid = bool. Default False.
            Only for DMethod = None. Whether to use ellipsoids to calculate distances. 
            This parameter is only valid for geographic coordinate systems.
            
        DensifyFract = float. Default 0.1.
            A value between 0 and 1, that splits each subsegment of a line string
            into equal length segments, making the approximation less coarse.
            A densify value of 0.5 will add a point halfway between each pair of
            points. A densify value of 0.25 will add a point every quarter of the way
            between each pair of points.
  
        Returns
        ----------
        Type: DataFrame(len(Layer) × len(MLayer)).
        
        '''
        
        MergeDataSet = self._merge_layers_to_one_dataset_(MLayer)
        
        # GeomCol1 = self._geom_col
        
        _layer1 = _gdal.Dataset_GetLayerByIndex(MergeDataSet._dataset, 0)
        GeomCol1 = _ogr.Layer_GetGeometryColumn(_layer1)
        
        _layer2 = _gdal.Dataset_GetLayerByIndex(MergeDataSet._dataset, 1)
        GeomCol2 = _ogr.Layer_GetGeometryColumn(_layer2)
        
        if DMethod is None:

            UseEllipsoid = check.ValueType(UseEllipsoid, 'bool')
            
            PType = self.SpatRef.Type
            
            if PType == 'Geographic':
                UE = ', True' if UseEllipsoid else ''
            else:
                UE = ''
                
            DM = f'ST_Distance(a1.{GeomCol1}, a2.{GeomCol2}{UE}) AS Dis'
            
        elif DMethod in ['Hausdorff', 'Frechet']:
            
            DensifyFract  = check.ValueType(DensifyFract, 'preal')
            DensifyFract  = DensifyFract if DensifyFract  <= 1 else 0.99999
            
            DM = f'ST_{DMethod}Distance(a1.{GeomCol1}, a2.{GeomCol2}, {DensifyFract}) AS Dis'
            
        else:
            raise ValueError(f'''Unsupported methods: {DMethod}]. Please select one from [None, 'Hausdorff', 'Frechet'].''')

        Len1 = len(str(self.FeatureCount))
        Len2 = len(str(MLayer.FeatureCount))

        SQLStatement = f'''
                            SELECT 
                                {DM},
                                printf("L1Geom%0{Len1}d", a1.RowID) AS A1,
                                printf("L2Geom%0{Len2}d", a2.RowID) AS A2
                            FROM 
                                "L1" AS a1,
                                "L2" AS a2
                        '''
                        
        GMALayer = MergeDataSet.SQLQuery(SQLExpr = SQLStatement)
        
        GMALayer = GMALayer
        
        Out = pd.pivot_table(GMALayer.AttributeTable, values = 'Dis', index = 'A1', columns = 'A2')
        Out.index.name = None
        Out.columns.name = None
        
        return Out

    def Envelope(self, Union = False):
        '''
        The envelope of a geometry is the bounding rectangle. 

        **Optional
        ----------    
        Union = bool. Default True.
            Whether to first integrate all elements before calculating.
  
        Returns
        ----------
        Type: Layer.

        '''

        if check.ValueType(Union, 'bool') == True:
            MDSQL = f'ST_Union(ST_Envelope({self._geom_col}))'
        else:
            MDSQL = f'ST_Envelope({self._geom_col})'

        SQLStatement = f'''SELECT {MDSQL} AS geom,* FROM "{self.Name}"'''

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
        return GMALayer  
    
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
        MLayer = self._norm_mlayer_(MLayer)
        
        NewLayer = self._copy_empty_layer_()
        
        _ogr.Layer_Erase(self._layer, MLayer._layer, NewLayer._layer,
                        options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES'],
                        callback = env.CallBack
                        )
        
        return Layer(NewLayer)    
    
    def Explode(self):
        '''
        Separate a selected multipart feature into its individual.
        
        Returns
        ----------
        Type: Layer.

        '''

        GMALayer = self._dec_multi_geom_()
        
        return GMALayer    

    def Extent(self):
        '''
        The extent of a geometry is the bounding rectangle. 

        Returns
        ----------
        Type: Layer.

        '''

        SQLStatement = f'''SELECT Extent({self._geom_col}) AS geom FROM "{self.Name}"'''

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
        return GMALayer

    def ExteriorRing(self):
        '''
        Returns a of LinearRings representing the outer boundary of each polygon.

        Returns
        ----------
        Type: Layer.

        '''
        
        MDSQL = f'ST_ExteriorRing({self._geom_col})'
 
        SQLStatement = f'''SELECT {MDSQL} AS geom FROM "{self.Name}"'''
        
        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
        return GMALayer
    
    # def InteriorRing(self, N = 1):
    #     '''
    #     Returns a of LinearRings representing the inner boundary of each polygon.

    #     Returns
    #     ----------
    #     Type: Layer.

    #     '''

    #     SQLStatement = f'''
    #             SELECT
    #                 ST_InteriorRingN({self._geom_col}, {N}) AS geom
    #             FROM "{self.Name}"
    #             WHERE ST_NumInteriorRings({self._geom_col}) >= 1
    #             '''
    #     GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
    #     return GMALayer   
    
    @cached_property
    def FeatureCount(self):
        '''The number of feature. -> int'''
        return _ogr.Layer_GetFeatureCount(self._layer)
    
    @cached_property
    def FieldsInfo(self):
        '''The name, data type, precision, and width of each field. -> DataFrame'''
        
        FT = self.GetFeature(0)
       
        FieldsInfo = FT.FieldsInfo
        FieldsInfo = FieldsInfo.drop('Values', axis = 1)
        
        return FieldsInfo    
    
    def FixGeometry(self):
        '''
        Fix invalid geometric features in Layer.
        
        Returns
        ----------
        Type: Layer.
        
        '''
        
        GMALayer = self.SQLQuery(None, skipFailures = True,
                                  makeValid = True)
                
        return GMALayer
    
    def GenGrid(self, GridType = 'Square', Size = 1):
        '''
        Gen a grid of cells (having the edge length of size) precisely covering the 
        input Layer.
        
        **Optional
        ----------
        GridType = str. Default 'Square'.
            Grid type.Can be 'Square', 'Triangular', 'Hexagonal'.
        
        Returns
        ----------
        Type: Layer.
        
        '''
        
        Size = check.ValueType(Size, 'preal')

        if GridType == 'Square':
            MDSQL = f'ST_SquareGrid(ST_Union({self._geom_col}), {Size})'
        elif GridType == 'Triangular':
            MDSQL = f'ST_TriangularGrid(ST_Union({self._geom_col}), {Size})'    
        elif GridType == 'Hexagonal':
            MDSQL = f'ST_HexagonalGrid(ST_Union({self._geom_col}), {Size})'    
        else:
            raise ValueError("Please select one GridType from ['Square', 'Triangular', 'Hexagonal'].")
        
        SQLStatement = f'''SELECT {MDSQL} AS geom FROM "{self.Name}"'''
        
        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        GMALayer = GMALayer._dec_multi_geom_()
        
        return GMALayer
    
    @lru_cache
    def GeomSelfTest(self):
        '''
        Geometry self-test. Include: Empty, Simple, Valid, 3D, Measured, Valid Reason,
        Polygon Clockwise Rule(Counter-Clockwise Rule).        
        
        Returns
        ----------
        Type: DataFrame.
        '''
        SQLStatement = f'''SELECT 
                                ST_IsEmpty({self._geom_col}) AS IsEmpty,
                                ST_IsSimple({self._geom_col}) AS IsSimple,
                                ST_IsValid({self._geom_col}) AS IsValid,
                                ST_IsValidReason({self._geom_col}) AS IsValidReason,
                                ST_IsRing({self._geom_col}) AS IsRing,
                                ST_Is3D({self._geom_col}) AS Is3D,
                                ST_IsMeasured({self._geom_col}) AS IsMeasured,
                                ST_IsPolygonCW({self._geom_col}) AS IsPolygonCW,
                                ST_IsPolygonCCW({self._geom_col}) AS IsPolygonCCW
                           FROM 
                               "{self.Name}"'''

        GDALResult = self.SQLQuery(SQLExpr = SQLStatement)
        
        try:
            pd.set_option('future.no_silent_downcasting', True)
        except:
            pass
        GeomTestRe = Layer(GDALResult).AttributeTable
        GeomTestRe = GeomTestRe.replace([-1, 0, 1], [False, False, True])
        
        return GeomTestRe     
    
    @cached_property
    def GeomType(self):
        '''Geometry type. -> str''' 
        try:
            GeomType = dtype.OGRToGMADT(_ogr.Layer_GetGeomType(self._layer))
        except:
            GeomType = 'Unknown'
        
        return GeomType
    
    def GetFeature(self, FID = 0):
        '''
        Get a feature.
        
        **Optional
        ----------
        FID = int. Default 0.
            Feature ID. Default first feature.
            
        Returns
        ----------
        Type: Feature.  

        '''
 
        try:
            FT = _ogr.Layer_GetFeature(self._layer, FID + self._first_fid)
        except:
            raise RuntimeError(f'Unable to read {FID} feature!') from None            
    
        return Feature(FT)   

    @lru_cache
    def GetWKTGeometry(self):
        '''Convert geometric objects to WKT (Well-Known Text) format. -> DataFrame'''
        try:
            SQLStatement = f'SELECT ST_AsText({self._geom_col}) AS WKT FROM "{self.Name}"'
            WKTResult = self.SQLQuery(SQLExpr = SQLStatement)
            WKTGeometryDF = WKTResult.AttributeTable[['WKT']]
        except:
            
            WKTGeometryDF = pd.DataFrame(index = range(self.FeatureCount))  

        return WKTGeometryDF

    def Identity(self, MLayer, MPREFIX = 'L1_'):
        '''
        Identify the features of this layer with the ones from the identity layer.
        
        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!
            
        **Optional
        ----------
        MPREFIX = str. Default 'L1_'.
            Set a prefix for the field names that will be created from the
            fields of the method layer.
  
        Returns
        ----------
        Type: Layer.
        
        '''

        MLayer = self._norm_mlayer_(MLayer)
        
        NewLayer = self._copy_empty_layer_()
        
        _ogr.Layer_Identity(self._layer, MLayer._layer, NewLayer._layer,
                            options = ['SKIP_FAILURES=YES', 
                                       'PROMOTE_TO_MULTI=YES',
                                       f'METHOD_PREFIX={MPREFIX}'],
                            callback = env.CallBack)
             
        return Layer(NewLayer)

    @cached_property
    def Info(self):
        '''Layer info. -> DataFrame'''

        LayerInfo = pd.DataFrame(index = ['Name', 'Geom Type',
                                          'Feature Count', 'Metadata', 
                                          'Boundary', 'Spatial Reference'],
                                 columns = ['Value'], dtype = 'object')
        
        LayerInfo.columns.name = 'Item'
        
        LayerInfo.iat[0, 0] = self.Name

        LayerInfo.iat[1, 0] = self.GeomType

        LayerInfo.iat[2, 0] = self.FeatureCount

        LayerInfo.iat[3, 0] = self.Metadata
               
        LayerInfo.iat[4, 0] = self.Boundary
            
        LayerInfo.iat[5, 0] = self.SpatRef.Name
            
        return LayerInfo

    def Intersection(self, MLayer, MPREFIX = 'L1_'):
        '''
        Intersection of two layers.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!
            
        **Optional
        ----------
        MPREFIX = str. Default 'L1_'.
            Set a prefix for the field names that will be created from the
            fields of the method layer.
  
        Returns
        ----------
        Type: Layer.
        
        '''
        MLayer = self._norm_mlayer_(MLayer)
        
        NewLayer = self._copy_empty_layer_()
        
        _ogr.Layer_Intersection(self._layer, MLayer._layer, NewLayer._layer,
                                options = ['SKIP_FAILURES=YES', 
                                           'PROMOTE_TO_MULTI=YES',
                                           f'METHOD_PREFIX={MPREFIX}'],
                                callback = env.CallBack)
             
        return Layer(NewLayer)
    
    def Merge(self, *MLayers):
        '''
        Merge all layers.

        Parameters
        ----------
        *MLayers: Layer or list of Layer.
            Other GMA Layers!

        Returns
        ----------
        Type: Layer.
        
        '''
        from .create import ReadDataFrameAsLayer
        
        MLayers = [self._norm_mlayer_(MLayer) for MLayer in MLayers]

        MLayersData = [MLayer.ToDataFrame(WKTGeometry = True) for MLayer in MLayers]

        LayerData = self.ToDataFrame(WKTGeometry = True)
        
        Data = pd.concat([LayerData] + MLayersData)
        
        MergedLayer = ReadDataFrameAsLayer(Data, self.Projection)
             
        return MergedLayer

    def MergeTable(self, RLayer, LeftOn = None, RightOn = None):
        '''
        Merge the attribute table of RLayer into the first Layer.
        
        Parameters
        ----------
        RLayer: Layer.
            Another GMA Layer!
            
        **Optional
        ----------           
        LeftOn = str, list or None. Default None.
            Feild names to join on in the left Layer. Can also be a list of the 
            length of the left Layer. Default(None) using all feilds.
            
        RightOn = str, list or None. Default None.
            Feild names to join on in the right Layer. Can also be a list of the 
            length of the right Layer. Default(None) using all feilds.
            
        Returns
        ----------
        Type: Layer.

        '''
        
        if isinstance(RLayer, Layer) is False:
            raise ValueError(f'Right Layer {RLayer} is not a gma Layer!')
            
        LeftTable = self.AttributeTable
        RightTable = RLayer.AttributeTable
        
        if LeftOn is None:
            LeftOn = LeftTable.columns
        if isinstance(LeftOn, (list, tuple)) is False:
            LeftOn = [LeftOn]
            
        if RightOn is None:
            RightOn = RightTable.columns
        if isinstance(RightOn, (list, tuple)) is False:
            RightOn = [RightOn]       
            
        try:
            MergeTable = pd.merge(LeftTable, RightTable, 
                                  left_on = LeftOn, right_on = RightOn, 
                                  suffixes = ('', '_R'),
                                  how = 'left')
            
            NeedUpdateNames = [n for n in MergeTable.columns if n not in LeftTable.columns]
            
            MergeTable = MergeTable[NeedUpdateNames]
            
        except Exception as E:
            raise eval(f'{type(E).__name__}("""{E.args[0]}""")') from None
    
        GMALayer = self.Copy()
        
        GMALayer[:, MergeTable.columns] = MergeTable.values
        
        return GMALayer

    @cached_property
    def Metadata(self):
        '''Layer metadata. -> dict'''
        MeDict = self._source_information
        
        return MeDict.get('metadata', {}) 

    def Multi(self):
        '''
        Make single part geometry into their multi counterpart.
        
        Returns
        ----------
        Type: Layer.

        '''
 
        SQLStatement = (f'SELECT ST_Multi({self._geom_col}) AS geom,* '
                        f'FROM "{self.Name}"')

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
        return GMALayer

    @cached_property
    def Name(self):
        '''Layer name. -> str'''
        return _ogr.Layer_GetName(self._layer)

    def PointOnSurface(self):
        '''
        Computes a point guaranteed to lie in a polygon, or on a geometry. 

        Returns
        ----------
        Type: Layer.

        '''
 
        SQLStatement = f'''SELECT ST_PointOnSurface({self._geom_col}) AS geom,* FROM "{self.Name}"'''

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
        return GMALayer

    def Preview(self, **kwargs):
        '''
        Preview Layer.
        
        **Optional
        ----------    
        **kwargs:
            Optional parameter inherited from gma.map.plot.MapFrame.AddLayer.
        
        Returns
        ----------
        Type: <gma.map.layer.PlotLayer>.         
        
        '''
        
        from ...map import plot

        MapF = plot.MapFrame(BaseMapProj = self.SpatRef)

        PL = MapF.AddLayer(self, **kwargs)
        
        return PL

    @cached_property
    def Projection(self):
        '''Feature projection. -> str'''
        return self.SpatRef.Export()

    def RemoveRepeatedPoints(self):
        '''
        Remove all duplicate points.
        
        Returns
        ----------
        Type: Layer.
        
        '''        
        
        SQLStatement = f'''SELECT RemoveRepeatedPoints({self._geom_col}) AS geom,* FROM "{self.Name}"'''

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)

        return GMALayer 

    def Reproject(self, NewProj = 'WGS84'):
        '''
        Reproject to another coordinate system.
        
        **Optional
        ----------
        NewProj = str, int or class. Default 'WGS84'.
            The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters.

        Returns
        ----------
        Type: Layer.
        
        '''
        NewSpat = SpatialReference(NewProj)
        
        if NewSpat == self.SpatRef:
            return self.Copy()
        
        GMALayer = self.SQLQuery(SQLExpr = None, makeValid = True,
                                  dstSRS = NewSpat.Export())

        return GMALayer

    def SQLQuery(self, SQLExpr, **kwargs):
        '''
        Query the data with a SpatiaLite SQL expression.

        Parameters
        ---------- 
        SQLExpr: str.
            The query string to evaluate.
 
        Returns
        ----------
        Type: Layer.        

        '''
        if 'SQLDialect' in kwargs:
            kwargs.pop('SQLDialect')
            
        if 'SQLStatement' in kwargs:
            kwargs.pop('SQLStatement') 

        if 'layers' not in kwargs:
            kwargs['layers'] = [self.Name]
            
        if 'skipFailures' not in kwargs:
            kwargs['skipFailures'] = True
        
        OutPath = _MEMTempPath()

        BaseDataSet = VectorTranslate(self._dataset, OutPath,
                                      SQLDialect = "SQLITE",
                                      SQLStatement = SQLExpr,
                                      **kwargs 
                                      )
        return Layer(BaseDataSet)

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

        '''
        from ..format.get import GetVectorFormat
        VeFormat = GetVectorFormat(Format)
        # Output = check.ParentPath(Output, VeFormat.Format)
        
        VectorTranslate(self._dataset, Output,
                        format = VeFormat.Format,
                        layers = self.Name,
                        skipFailures = True,
                        layerCreationOptions = VeFormat.VLCOptions
                        )

    def SelectIntersect(self, MLayer):
        '''
        Select the intersecting features.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!
  
        Returns
        ----------
        Type: Layer.

        '''
        from .create import CreateLayer
        
        MLayer = Layer(MLayer)
        
        SelFTs = []
        for FT0 in self:
            for FT1 in MLayer:
                if FT0.IsIntersection(FT1):
                    SelFTs.append(FT0)
                    break
        
        BaseResult = CreateLayer(*SelFTs, Name = self.Name, 
                                 Proj = self.SpatRef, 
                                 GeomType = self.GeomType)
        
        return Layer(BaseResult)
    
    def SelectWhere(self, Expr):
        '''
        Using SQL WHERE expressions to filter features by attribute table fields.
        
        Parameters
        ----------
        Expr: str.
            The SQL query string expressions to evaluate. For example: 
                SQLExpr = 'FID=1 OR Name IN ("GMA", "Layer")'
                'FID' and 'Name' are the Layer field names. 
                
            Supported Rules:

            Comparison Operators: =, !=, <>, <, >, <=, >=
            
            Logical Operators: AND, OR, NOT
            
            Wildcard Search Symbols: LIKE
            
            Range Condition: BETWEEN, IN, NOT IN
            
            Null-Value Check Operators: IS NULL, IS NOT NULL
            
            Regular expression matching: REGEXP
            
        Returns
        ----------
        Type: Layer.

        '''
        
        SQLStatement = f'''SELECT * FROM "{self.Name}" WHERE {Expr}'''

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
        return GMALayer  

    def Simplify(self, Tolerance = 0, PreserveTopology = False):
        '''
        Simplify geometries in the Layer.

        **Optional
        ----------
        Tolerance = float. Default 0.0.
            Tolerance allowed when simplifying geometric features.
            
        PreserveTopology = bool. Default False.            
            Simplify the geometry while preserving topology.    

        Returns
        ----------
        Type: Layer.
        
        '''
        Tolerance = check.ValueType(Tolerance, 'ureal')
        PreserveTopology = check.ValueType(PreserveTopology, 'bool')
        
        if PreserveTopology:
            MDSQL = 'ST_SimplifyPreserveTopology'
        else:
            MDSQL = 'ST_Simplify'
         
        SQLStatement = (f'SELECT {MDSQL}({self._geom_col}, {Tolerance}) AS geom, * '
                        f'FROM "{self.Name}" WHERE {self._geom_col} IS NOT NULL')        
        
        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
        return GMALayer

    def Single(self):
        '''
        Make multi part geometry into their single counterpart.
        
        Returns
        ----------
        Type: Layer.

        '''
        
        SQLStatement = f'''SELECT CastToSingle({self._geom_col}) AS geom,* FROM "{self.Name}"'''
        
        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
        return GMALayer

    @cached_property
    def SpatRef(self):
        '''Spatial Reference. -> SpatialReference'''
        return SpatialReference(_ogr.Layer_GetSpatialRef(self._layer))

    def SymDifference(self, MLayer, MPREFIX = 'L1_'):
        '''
        Symmetrical difference of two layers.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!
            
        **Optional
        ----------
        MPREFIX = str. Default 'L1_'.
            Set a prefix for the field names that will be created from the
            fields of the method layer.
  
        Returns
        ----------
        Type: Layer.

        '''
        
        MLayer = self._norm_mlayer_(MLayer)
        
        NewLayer = self._copy_empty_layer_()
        
        _ogr.Layer_SymDifference(self._layer, MLayer._layer, NewLayer._layer,
                                 options = ['SKIP_FAILURES=YES', 
                                            'PROMOTE_TO_MULTI=YES',
                                            f'METHOD_PREFIX={MPREFIX}'],
                                 callback = env.CallBack)
             
        return Layer(NewLayer)

    @lru_cache
    def ToDataFrame(self, AttributeTable = True, WKTGeometry = False): 
        '''
        Read vector information into a DataFrame.

        **Optional
        ----------
        AttributeTable = bool. Default True.
            Whether to export the attribute table!
            
        WKTGeometry = bool. Default True.
            Whether to export the geometry in WKT format!
  
        Returns
        ----------
        Type: DataFrame.

        '''
        
        if self._geom_at_df is not None:
            if AttributeTable == True and WKTGeometry == True:
                return self._geom_at_df
            elif AttributeTable == True:
                return self._geom_at_df[self._field_names]
            else:
                return self._geom_at_df[self._geom_col]
        
        RAList = [pd.DataFrame()]
        if AttributeTable == True:
            RAList.append(self.AttributeTable)
            
        if WKTGeometry == True:
            RAList.append(self.GetWKTGeometry())
            
        ResultDataFrame = pd.concat(RAList, axis = 1)
        
        if AttributeTable == True and WKTGeometry == True:
            self._geom_at_df = ResultDataFrame
        
        return ResultDataFrame    

    def ToDataSet(self, Resolution = 1, Attribute = None, Boundary = None, NoData = None):
        '''
        Translate Layer to DataSet!
        
        **Optional
        ----------
        Resolution = float. Default 1.
            Resolution of the DataSet.
            
        Attribute = str or None. Default None.
            The attribute table to be translated. By default (None), the DataSet will be generated with 0 and 1.
            
        Boundary = tuple. Default None.
            The four boundaries of the interpolation result are the minimum longitude (left), 
            the minimum latitude (bottom), the maximum longitude (right), and the maximum 
            latitude (top). The default (None) is the boundary of the input Layer.
            
        NoData = float or None. Default None.
            The output DataSet nodata value. By default (None), the nodata value is automatically calculated.
  
        Returns
        ----------
        Type: DataSet.  
        
        '''
        from .rads import DataSet

        ResolutionX, ResolutionY = GetResolution(Resolution)

        # 1 计算 X, Y 分辨率，并配置仿射变换
        if Boundary is None:
            XMin, YMin, XMax, Ymax = self.Boundary
        else:
            XMin, YMin, XMax, Ymax = check.INITBoundary(Boundary)
        
        if env.PixOffset == 1:
            HRX = ResolutionX * 0.5
            HRY = ResolutionY * 0.5
        else:
            HRX = HRY = 0
        
        XMin, YMin, XMax, Ymax = XMin - HRX, YMin + HRY, XMax - HRX, Ymax + HRY
            
        Transform = (XMin, ResolutionX, 0, Ymax, 0, -ResolutionY)

        XLON = int(np.ceil((XMax - XMin) / ResolutionX))
        YLAT = int(np.ceil((Ymax - YMin) / ResolutionY))
        
        FieldsInfo = self.FieldsInfo
        # 2 构建转换参数
        if Attribute is None:
            Options = {'burn_values': [1]}
            GMADT = 'Byte'
            GDALDTCode = 1        
        elif Attribute in self._field_names:
            OGRFDT = FieldsInfo.loc[FieldsInfo['Field Name'] == Attribute, 
                                    'Data Type'].to_list()[0]
            GDALDTCode = dtype.OGRFieldDTToGDALCode(OGRFDT)
            
            GMADT = dtype.GDALCodeToGMA(GDALDTCode)
            Options = {'options': [f'ATTRIBUTE={Attribute}']}  
        else:
            raise TypeError(f'Attribute name "{Attribute}" does not exist, '
                            f'please choose one from {list(FieldsInfo["Field Name"])}!') 
            
        if NoData is None:   
            NoData = dtype.GetDefaultNoDataValue(GMADT)
        else:
            NoData = check.ValueType(NoData, 'real')
        
        # 2.3 创建栅格数据集
        Driver = _gdal.GetDriverByName('GTiff')
        NewBaseDataSet = _gdal.Driver_Create(Driver, _MEMTempPath(), XLON, YLAT, 1, GDALDTCode)
        
        _gdal.Dataset_SetSpatialRef(NewBaseDataSet, self.SpatRef._spat_ref)
        _gdal.Dataset_SetGeoTransform(NewBaseDataSet, Transform) 
        
        BaseBand = _gdal.Dataset_GetRasterBand(NewBaseDataSet, 1)
        _gdal.Band_SetNoDataValue(BaseBand, NoData)

        # 3. 转换
        _gdal.RasterizeLayer(NewBaseDataSet, [1], self._layer, **Options) 
        
        return DataSet(NewBaseDataSet)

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
        
        GMALayer = self.SQLQuery(None, makeValid = True, geometryType = GType)

        return GMALayer

    def Union(self, MLayer, MPREFIX = 'L1_'):
        '''
        Union of two layers.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!
            
        **Optional
        ----------
        MPREFIX = str. Default 'L1_'.
            Set a prefix for the field names that will be created from the
            fields of the method layer.
  
        Returns
        ----------
        Type: Layer.
        
        '''
        MLayer = self._norm_mlayer_(MLayer)
        
        NewLayer = self._copy_empty_layer_()
        
        _ogr.Layer_Union(self._layer, MLayer._layer, NewLayer._layer,
                         options = ['SKIP_FAILURES=YES', 
                                    'PROMOTE_TO_MULTI=YES',
                                    f'METHOD_PREFIX={MPREFIX}'],
                         callback = env.CallBack)
             
        return Layer(NewLayer)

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
        MLayer = self._norm_mlayer_(MLayer)
        
        NewLayer = self._copy_empty_layer_()
        
        _ogr.Layer_Update(self._layer, MLayer._layer, NewLayer._layer,
                         options = ['SKIP_FAILURES=YES', 
                                    'PROMOTE_TO_MULTI=YES',
                                    'METHOD_PREFIX=""'],
                         callback = env.CallBack)
             
        return Layer(NewLayer)
    
    def VerticesToPoints(self):
        '''
        Creates points generated from specified vertices or locations.
        
        Returns
        ----------
        Type: Layer.

        '''        
        
        SQLStatement = f'''SELECT ST_DissolvePoints({self._geom_col}) AS geom, * FROM "{self.Name}"'''

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
        return GMALayer 

    def VoronojDiagram(self, ExtraFrameSize = 5):
        '''
        Return a geometric object representing the Voronoj Diagram corresponding
        to the input Geometry.
        
        **Optional
        ----------    
        ExtraFrameSize = float. Default 5.
            Allows to arbitrarily set the percent extension of the bounding frame.
        
        Returns
        ----------
        Type: Layer.

        '''
        ExtraFrameSize = check.ValueType(ExtraFrameSize, 'real')

        MDSQL = f'ST_VoronojDiagram(ST_Collect({self._geom_col}), FALSE, {ExtraFrameSize})'
 
        SQLStatement = f'''SELECT {MDSQL} AS geom FROM "{self.Name}"'''

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
        GMALayer = GMALayer._dec_multi_geom_()

        return GMALayer
    
    def XYTableToPoint(self, XField, YField, Proj = None):
        '''
        Creates a point Layer based on X-, Y-coordinates from a table.
        
        Parameters
        ----------
        XField: str.
            The field in the input table that contains the x-coordinates (or longitude).
  
        YField: str.
            The field in the input table that contains the y-coordinates (or latitude).
            
        **Optional
        ----------
        Proj = str, int, class or None. Default None.
            The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters. Default(None) using Layer Projection.
            
        Returns
        ----------
        Type: Layer.

        '''
        
        if XField in self._field_names and YField in self._field_names:
            pass
        else:
            raise ValueError(f'Please select X, Y feild from {self._field_names}.')        
        
        SQLStatement = f'''
                            SELECT 
                                ST_GeomFromText(printf("POINT (%f %f)", "{XField}", "{YField}")) AS geom, *
                            FROM 
                                {self.Name}
                        '''
                        
        if Proj is None:
            Proj = None if self.Projection == '' else self.Projection
        else:
            Proj = SpatialReference(Proj).Export()    

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement, srcSRS = Proj)
        
        return GMALayer

    def _clear_caches_(self):
        '''Clear cache results.'''
        
        for attr_name, attr_value in self.__class__.__dict__.items():
            if isinstance(attr_value, cached_property):
                if hasattr(self, attr_name):
                    delattr(self, attr_name)

    def _copy_empty_layer_(self):
        '''Copy an empty layer. -> layer'''
        from .create import CreateLayer
  
        BaseResult = CreateLayer(Name = self.Name, Proj = self.SpatRef, 
                                 GeomType = self.GeomType)

        return Layer(BaseResult)
    
    @cached_property
    def _dataset_link(self):
        '''DataSet path link.--> str'''
        return _gdal.MajorObject_GetDescription(self._dataset)
 
    def _dec_multi_geom_(self):
        '''Decompose the multigeom into geoms!'''
        from .create import CreateLayer
        
        FTs = sum([FT._dec_multi_geom_() for FT in self], [])

        BaseResult = CreateLayer(*FTs, Proj = self.SpatRef, GeomType = self.GeomType)
        
        return Layer(BaseResult)
    
    @cached_property
    def _field_names(self):
        '''Field names. -> list'''
        
        FieldCount = _ogr.FeatureDefn_GetFieldCount(self._feature_defn)
        Fields = []
        for i in range(FieldCount):
            FDR = _ogr.FeatureDefn_GetFieldDefn( self._feature_defn, i)
            Fields.append(_ogr.FieldDefn_GetName(FDR))
        return Fields  
    
    @cached_property
    def _first_fid(self):
        _ogr.Layer_ResetReading(self._layer)
        ft = _ogr.Layer_GetNextFeature(self._layer)
        return _ogr.Feature_GetFID(ft)

    
    def _get_slice_(self, Ind, SelList):
        '''Get values from slice and value list. -> list'''
        
        if isinstance(Ind, slice):
            Sels = SelList[Ind]
        elif isinstance(Ind, int):
            Sels = [SelList[Ind]]    
        else:
            if isinstance(Ind, str):
                Sels = [Ind]
            elif isinstance(Ind, Iterable):
                Sels = Ind
            else:
                Sels = [Ind]
            Sels = [s for s in Sels if s in SelList]

        if Sels == []:
            raise TypeError('The output is empty!')
        return Sels
    
    def _iter_field_defns_(self):
        ''''''
        FieldCount = _ogr.FeatureDefn_GetFieldCount(self._feature_defn)
        for i in range(FieldCount):
            FDR = _ogr.FeatureDefn_GetFieldDefn(self._feature_defn, i)
            yield i, FDR
            
    def _merge_layers_to_one_dataset_(self, *MLayer):
        '''合并所有 Layer 到同一个 gdal DataSet！方便后续执行 SQL 语句。'''

        for LY in MLayer:
            if isinstance(LY, Layer) is False:
                raise RuntimeError(f'{LY} is not a GMA Layer!')
                
        NewLayer = self.Copy(Name = 'L1')
        for i, LY in enumerate(MLayer):  
            _gdal.Dataset_CopyLayer(NewLayer._dataset, LY._layer, f'L{i + 2}')

        return NewLayer
    
    def _norm_mlayer_(self, MLayer):
        '''Normalize the MLayer by referencing the self.'''
        MLayer = Layer(MLayer)

        if self.SpatRef != MLayer.SpatRef:
            MLayer = MLayer.Reproject(self.SpatRef)
        return MLayer    
    
    @lru_cache
    def _repr_df_(self):
        ''''''''
        ft_count = len(self)
        
        max_repr_len = pd.get_option("display.max_rows")
        # half_max_epr_len = max_repr_len // 2
        half_max_epr_len = 5
                    
        if  ft_count > max_repr_len:
            
            idx0 = range(half_max_epr_len)
            idx1 = ['...']
            # idx1 = range(half_max_epr_len, ft_count-half_max_epr_len)
            idx2 = range(ft_count-half_max_epr_len, ft_count)
            
            data0 = (self.GetFeature(i)._iter_field_value_() for i in idx0)
            data1 = [['...'] * len(self._field_names)] # * (ft_count - half_max_epr_len * 2)
            data2= (self.GetFeature(i)._iter_field_value_() for i in idx2)
            
            df0 = pd.DataFrame(data0, columns = self._field_names, index = idx0)  
            df1 = pd.DataFrame(data1, columns = self._field_names, index = idx1) 
            df2 = pd.DataFrame(data2, columns = self._field_names, index = idx2)  
            
            repr_df = pd.concat([df0, df1, df2]).to_html()

        else:
            repr_df = self.AttributeTable.to_html()
               
        repr_html = """<div>\n<style scoped>\n .dataframe tbody tr th:only-of-type {\nvertical-align: middle;\n    }\n\n
        .dataframe tbody tr th {\n vertical-align: top;\n}\n\n .dataframe thead th 
        {\n text-align: right;\n}\n</style>\n%s\n%s</p>\n</div>""" % (repr_df, 
        f'<p>{ft_count} Features × {len(self._field_names)} Fields</p>')
        
        return repr_html            
    
    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''           
        return self._repr_df_()

    @cached_property
    def _source_information(self):
        '''Source information.'''
        opt = ['-json', '-mdd', 'all']
        MeStr = _gdal.InfoInternal(self._dataset, _gdal.new_GDALInfoOptions(opt))
        MeDict = LoadJson(MeStr)
        return MeDict    

    def __getitem__(self, Indices):
        '''Sclice[index, columns] Layer. -> Layer'''
        
        if isinstance(Indices, str):
            raise TypeError('Row slice can not be str!')
            
        Rows = range(self.FeatureCount)
        Columns = self._field_names
        
        if isinstance(Indices, tuple):
            SelRows = self._get_slice_(Indices[0], Rows)
            if len(Indices) == 1:
                SelColumns = Columns
            else:
                SelColumns = self._get_slice_(Indices[1], Columns) 
        else:
            SelRows = self._get_slice_(Indices, Rows)
            SelColumns = Columns
            
        SelRows = [r + self._first_fid for r in SelRows]    
        SelRows = str(tuple(SelRows)).replace(',)',')') 
        SelColumns = '","'.join(SelColumns)
        
        SQLStatement = (f'''SELECT {self._geom_col},"{SelColumns}" FROM "{self.Name}" '''
                        f'''WHERE {self._fid_col} IN {SelRows}''')

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement) 
        
        return GMALayer

    def __setitem__(self, Indices, Value):
        '''Update [index, columns] Layer. -> Layer'''
        
        if isinstance(Indices, str):
            raise TypeError('Row slice can not be str!')
            
        Rows = [r + self._first_fid for r in range(self.FeatureCount)]
        Columns = self._field_names
        
        ## 0.初始化切片
        if isinstance(Indices, Iterable):
            SelRows = self._get_slice_(Indices[0], Rows)
            if len(Indices) == 1:
                SelColumns = Columns
                NewColumns = []
            else:
                Ind = Indices[1]
                if isinstance(Ind, str):
                    SelColumns = [Ind]
                elif isinstance(Ind, Iterable):
                    SelColumns = list(Ind)
                else:
                    SelColumns = [str(Ind)]
                ### 新增的列
                NewColumns = [n for n in SelColumns if n not in Columns]   
        else:
            SelRows = self._get_slice_(Indices, Rows)
            SelColumns = Columns         
            NewColumns = []
        
        ## 1.初始化数据
        Value = np.atleast_2d(np.array(Value, dtype = 'O'))
        if Value.size == 1:
            Value = Value[0, 0]
        elif Value.ndim > 2:
            raise ValueError('The shape is inconsistent!') 
        elif Value.shape[0] == 1 and Value.shape[1] == len(SelColumns):
            Value = np.repeat(Value, len(SelRows), 0)
        elif Value.shape[0] == 1 and Value.shape[1] == len(SelRows):
            Value = np.repeat(Value.T, len(SelColumns), 1)
        elif Value.shape != (len(SelRows), len(SelColumns)):
            raise ValueError('The shape is inconsistent!')   

        Values = pd.DataFrame(Value, index = SelRows, columns = SelColumns)
        ## 清除缓存
        self._clear_caches_()
        
        ## 2.新增列 
        if NewColumns:
            Dtypes = Values.dtypes
            for n in NewColumns:
                ftype = dtype.PandasToFieldDTCode(Dtypes[n])
                FieldD = BaseFieldDefn(n, ftype) 
                _ogr.Layer_CreateField(self._layer, FieldD)  
                
        ## 修改并写入字段   
        for r, D in Values.iterrows():
            feature = _ogr.Layer_GetFeature(self._layer, r)
            for n, v in D.items():
                _ogr.Feature_SetField(feature, n, v)
            _ogr.Layer_SetFeature(self._layer, feature)
         
        _ogr.Layer_ResetReading(self._layer)
     
    def __len__(self):
        '''Len of Layer. -> int'''
        return self.FeatureCount
    
    def __add__(self, MLayer):
        '''Layer + MLayer. -> Layer'''
        return self.Union(MLayer)
    
    def __sub__(self, MLayer):
        '''Layer - MLayer. -> Layer'''
        return self.Erase(MLayer)    
    
    def __and__(self, MLayer):
        '''Layer & MLayer. -> Layer'''
        return self.Intersection(MLayer)
    
    def __or__(self, MLayer):
        '''Layer | MLayer. -> Layer'''
        return self.Update(MLayer)
    
    def __str__(self):
        return f'<Layer:{self.Name}>'

    def __repr__(self):
        return f'<Layer:{self.Name}>'
        
    def __iter__(self):
        _ogr.Layer_ResetReading(self._layer)
        while True:
            ft = _ogr.Layer_GetNextFeature(self._layer)
            if not ft:
                break
            yield Feature(ft)
            
    def _iter_feature_data_(self):
        for ft in self:
            ft_str = list(ft._iter_field_value_())
            ft_str.append(ft.ExportGeom())
            yield ft_str
            
    # def __del__(self):
    #     '''del dataset.'''

        # del self._layer.this
        # pass
        # del self._layer
        # del self._dataset
        # try:
        #     _gdal.Unlink(self._dataset_link)
        # except:
        #     pass
        # 

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        del self
     
class Feature:
    
    def __init__(self, GMAFeature):
        
        if isinstance(GMAFeature, Feature):
            self._feature = GMAFeature._feature
        elif isinstance(GMAFeature, BaseFeature): 
            self._feature = GMAFeature
        else:
            raise RuntimeError(f'Does not support {GMAFeature} to Feature!')  
            
        self._geom = _ogr.Feature_GetGeometryRef(self._feature)
        self._feature_defn = _ogr.Feature_GetDefnRef(self._feature)
   
    @cached_property
    def Area(self):
        '''The area of the feature (current coordinate system unit). -> float'''
        return _ogr.Geometry_Area(self._geom)

    @cached_property
    def Boundary(self):
        '''The left, bottom, right, and top borders of the Feature. -> tuple'''
        Left, Right, Bottom, Top = _ogr.Geometry_GetEnvelope(self._geom)
        return Left, Bottom, Right, Top
    
    def Difference(self, MFeature):
        '''
        Generates a new geometry which is the region of this geometry with the
        region of the other geometry removed.

        Parameters
        ----------
        MFeature: Feature.
            Another GMA Feature!
  
        Returns
        ----------
        Type: Feature.
        
        '''
        
        MFeature = self._norm_mfeature_(MFeature)
        GeomResult = _ogr.Geometry_Difference(self._geom, MFeature._geom)

        NewFeature = self._reset_geom_(GeomResult)

        return NewFeature

    def Distance(self, MFeature):
        '''
        Compute distance between two features.

        Parameters
        ----------
        MFeature: Feature.
            Another GMA Feature!
  
        Returns
        ----------
        Type: float.
        
        '''
        
        MFeature = self._norm_mfeature_(MFeature)
        
        Dis = _ogr.Geometry_Distance(self._geom, MFeature._geom)
    
        return Dis  
    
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
            raise ValueError(f'Please select the type from {MM}!')
        Geom = eval(f'_ogr.Geometry_ExportTo{Type}(self._geom)')

        return Geom    
    
    @cached_property
    def FID(self):
        '''Feature ID. -> int'''
        return max([0, _ogr.Feature_GetFID(self._feature)])    
    
    @cached_property
    def Fields(self):
        '''Feature attribute table fields. -> dict'''
        return dict(zip(*self.FieldsInfo.iloc[:,:2].T.values))
    
    @cached_property
    def FieldsInfo(self):
        '''Feature attribute table fields info. -> DataFrame'''

        ColumnsDT = ['Field Name', 'Values', 'Data Type', 'Data Type Code',
                      'Precision', 'Width']
        
        FInfo = pd.DataFrame(columns = ColumnsDT, dtype = 'object')

        for i, FDR in self._iter_field_defns_():
         
            Name = _ogr.FieldDefn_GetName(FDR)
            
            TypeName = _ogr.FieldDefn_GetTypeName(FDR)
            TypeCode = _ogr.FieldDefn_GetType(FDR)
            Precision = _ogr.FieldDefn_GetPrecision(FDR)
            Width =  _ogr.FieldDefn_GetWidth(FDR) 
            
            FieldValue = self._get_field_names_value_(i, TypeCode)
            
            FInfo.loc[i, :] = [Name, FieldValue,
                               TypeName,
                               TypeCode,
                               Precision,
                               Width]
        return FInfo
 
    @cached_property
    def GeomPoints(self):
        '''Geometric points. -> list'''
        
        def Get(Geom):
            if _ogr.Geometry_IsEmpty(Geom):
                return []

            NumGeom = _ogr.Geometry_GetGeometryCount(Geom)
            if NumGeom >= 1:
                Points = [Get(_ogr.Geometry_GetGeometryRef(Geom, i))
                          for i in range(NumGeom)]
            else:
                Points = _ogr.Geometry_GetPoints(Geom, 2)
            return Points
        
        return Get(self._geom)  
    
    @cached_property
    def GeomType(self):
        '''Geometry type name. -> str'''    
        return dtype.OGRToGMADT(_ogr.Geometry_GetGeometryName(self._geom))    
    
    @cached_property
    def GeometricCenter(self):
        '''Geometric center of the Feature. -> list'''
        GC = list(np.mean(self.Points2D, axis = 0))
        return GC    
    
    @cached_property
    def GeometryCount(self):
        '''The number of geometry. -> int'''
        return _ogr.Geometry_GetGeometryCount(self._geom)
    
    def Intersection(self, MFeature):
        '''
        Generates a new Feature which is the region of intersection of the 
        two geometries operated on.
        
        Parameters
        ----------
        MFeature: Feature.
            Another GMA Feature!
  
        Returns
        ----------
        Type: Feature.

        '''
        MFeature = self._norm_mfeature_(MFeature)
        GeomResult = _ogr.Geometry_Intersection(self._geom, MFeature._geom)

        NewFeature = self._reset_geom_(GeomResult)

        return NewFeature 
    
    def IsContains(self, MFeature):
        '''
        Test if the feature contains the other geometry.

        Parameters
        ----------
        MFeature: Feature.
            Another GMA Feature!
  
        Returns
        ----------
        Type: bool.
        
        '''
        
        MFeature = self._norm_mfeature_(MFeature)

        return _ogr.Geometry_Contains(self._geom, MFeature._geom)
    
    
    def IsIntersection(self, MFeature):
        '''
        Test if the feature intersects with another feature.

        Parameters
        ----------
        MFeature: Feature.
            Another GMA Feature!
  
        Returns
        ----------
        Type: bool.
        
        '''
        
        MFeature = self._norm_mfeature_(MFeature)

        return _ogr.Geometry_Intersect(self._geom, MFeature._geom)

    def IsOverlaps(self, MFeature):
        '''
        Test if the feature and the other feature overlap, that is their
        intersection has a non-zero area.

        Parameters
        ----------
        MFeature: Feature.
            Another GMA Feature!

        Returns
        ----------
        Type: bool.
        
        '''
        MFeature = self._norm_mfeature_(MFeature)

        return _ogr.Geometry_Overlaps(self._geom, MFeature._geom)
    
    
    def IsRing(self):
        '''
        Test if the feature is a ring.

        Returns
        ----------
        Type: bool.
        
        '''

        return _ogr.Geometry_IsRing(self._geom)
    
    def IsTouches(self, MFeature):
        '''
        Test if the feature and the other geometry are touching.

        Parameters
        ----------
        MFeature: Feature.
            Another GMA Feature!
  
        Returns
        ----------
        Type: bool.
        
        '''
        
        MFeature = self._norm_mfeature_(MFeature)

        return _ogr.Geometry_Touches(self._geom, MFeature._geom)
        

    def IsValid(self):
        '''
        Test if the feature is valid.

        Returns
        ----------
        Type: bool.
        
        '''
        return _ogr.Geometry_IsValid(self._geom)
       
    @cached_property
    def Length(self):
        '''The length of the feature (current coordinate system unit). -> float'''
        return _ogr.Geometry_Length(self._geom)  
    
    @cached_property
    def Points2D(self):
        '''2-dimensional folding point. -> list'''
        GeomsP = self._ele_geom_points
        P2D = sum(GeomsP, [])
        return P2D    
    
    def Preview(self, **kwargs):
        '''
        Preview Feature.
        
        **Optional
        ----------    
        **kwargs:
            Optional parameter inherited from gma.map.plot.MapFrame.AddFeature.
        
        Returns
        ----------
        Type: <gma.map.layer.PlotFeature>.         
        
        '''
        
        from ...map import plot

        MapF = plot.MapFrame(BaseMapProj = self.SpatRef)

        PF = MapF.AddFeature(self, **kwargs)
        
        return PF
    
    @property
    def Projection(self):
        '''Feature projection. -> str'''
        return self.SpatRef.Export()
    
    def Reproject(self, NewProj = 'WGS84'):
        '''
        Reproject to another coordinate system.
        
        **Optional
        ----------
        NewProj = str or int.
            The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters.

        Returns
        ----------
        Type: Feature.
        
        '''

        NewSpat = SpatialReference(NewProj)
        
        if NewSpat == self.SpatRef:
            NFeature = _ogr.Feature_Clone(self._feature)
            return Feature(NFeature)

        try: # 存在转换异常的情况
            OutSpat = NewSpat._spat_ref
            FEATSpat = self.SpatRef._spat_ref
            GeomResult = _ogr.Geometry_Clone(self._geom)
        
            # 坐标转换
            _osr.SpatialReference_SetAxisMappingStrategy(OutSpat, 0)
            _osr.SpatialReference_SetAxisMappingStrategy(FEATSpat, 0)

            Tran = _osr.CreateCoordinateTransformation(FEATSpat, OutSpat)
            Info = _ogr.Geometry_Transform(GeomResult, Tran)

            if Info != 0:
                FTLayer = self.ToLayer()
                NewFeature = FTLayer.Reproject(NewSpat).GetFeature(0)
            else:
                NewFeature = self._reset_geom_(GeomResult) 
        except:
            FTLayer = self.ToLayer()
            NewFeature = FTLayer.Reproject(NewSpat).GetFeature(0)
            
        return NewFeature  
    
    def Simplify(self, Tolerance = 0):
        '''
        Compute a simplified geometry.

        **Optional
        ----------
        Tolerance = float. Default 0.0.
            Tolerance allowed when simplifying geometric features.

        Returns
        ----------
        Type: Feature.
        
        '''
        Tolerance = check.ValueType(Tolerance, 'ureal')

        GeomResult = _ogr.Geometry_Simplify(self._geom, Tolerance)

        NewFeature = self._reset_geom_(GeomResult)
        
        return NewFeature

    @cached_property
    def SpatRef(self):
        '''Spatial Reference. -> SpatialReference'''
        
        return SpatialReference(_ogr.Geometry_GetSpatialReference(self._geom))    
    
    def SymDifference(self, MFeature):
        '''
        Generates a new Feature which is the symmetric difference of this
        geometry and the other geometry.

        Parameters
        ----------
        MFeature: Feature.
            Another GMA Feature!
  
        Returns
        ----------
        Type: Feature.
        
        '''
        MFeature = self._norm_mfeature_(MFeature)
        GeomResult = _ogr.Geometry_SymDifference(self._geom, MFeature._geom)

        NewFeature = self._reset_geom_(GeomResult)
        
        return NewFeature
           
    def ToLayer(self, Name = 'GMALayer'):
        '''
        To GMA Layer!
        
        **Optional
        ----------
        Name = str. Default 'GMALayer'.
            Layer name.
            
        Returns
        ----------
        Type: Layer.          
        
        '''    
        from .create import CreateLayer
        NewLayer = CreateLayer(self, Name = Name, Proj = self.SpatRef,
                               GeomType = self.GeomType)
        return NewLayer

    def Union(self, MFeature):
        '''
        Generates a new Feature which is the region of union of the two 
        geometries operated on.

        Parameters
        ----------
        MFeature: Feature.
            Another GMA Feature!
  
        Returns
        ----------
        Type: Feature.
        
        '''
        MFeature = self._norm_mfeature_(MFeature)
        GeomResult = _ogr.Geometry_Union(self._geom, MFeature._geom)

        NewFeature = self._reset_geom_(GeomResult)
        
        return NewFeature
    
    def _clear_cached_(self):
        
        for attr_name, attr_value in self.__class__.__dict__.items():
            if isinstance(attr_value, cached_property):
                if hasattr(self, attr_name):
                    delattr(self, attr_name)
                             
    def _dec_multi_geom_(self):
        '''Decompose the multi geom to geoms list!'''
  
        Features = []
        for i, geom in self._iter_geoms_():
            
            OGRFeature = BaseFeature(_ogr.Feature_GetDefnRef(self._feature))
            _ogr.Feature_SetGeometry(OGRFeature, geom)

            ## 添加字段
            for fi, FieldD in self._iter_field_defns_():
                Name = _ogr.FieldDefn_GetName(FieldD)
                TypeCode = _ogr.FieldDefn_GetType(FieldD)
                FieldValue = self._get_field_names_value_(fi, TypeCode)
                _ogr.Feature_SetField(OGRFeature, Name, FieldValue)
                
            Features.append(Feature(OGRFeature))   
            
        return Features
        

    @cached_property
    def _ele_geom_points(self):
        GeomsP = []
        def Get(Geom):
            if _ogr.Geometry_IsEmpty(Geom):
                return
            NumGeom = _ogr.Geometry_GetGeometryCount(Geom)
            if NumGeom >= 1:
                for i in range(NumGeom):
                    Get(_ogr.Geometry_GetGeometryRef(Geom, i))
            else:
                Points = _ogr.Geometry_GetPoints(Geom, 2)
                GeomsP.append(Points)
        Get(self._geom)                   
        return GeomsP
    
    @cached_property
    def _field_names(self):
        '''Field names. -> list'''
        FieldCount = _ogr.FeatureDefn_GetFieldCount(self._feature_defn)
        FieldNames = []
        
        for i in range(FieldCount):
            FDR = _ogr.FeatureDefn_GetFieldDefn(self._feature_defn, i)
            FieldNames.append(_ogr.FieldDefn_GetName(FDR))
            
        return FieldNames
    
    def _get_field_id_(self, field_name):
        '''Get the field id by the name. -> int'''
        field_id = 0
        for n in self._field_names:
            if n != field_name:
                field_id += 1
            else:
                return field_id
        return -1
    
    def _get_field_names_value_(self, field_id, fld_type = 4):
        
        if fld_type == 12:
            return _ogr.Feature_GetFieldAsInteger64(self._feature, field_id)
        elif fld_type == 2:
            return _ogr.Feature_GetFieldAsDouble(self._feature, field_id)
        elif fld_type == 5:
            return _ogr.Feature_GetFieldAsStringLis(self._feature, field_id)
        elif fld_type == [1, 13]:
            return _ogr.Feature_GetFieldAsInteger64List(self._feature, field_id)
        elif fld_type == 3:
            return _ogr.Feature_GetFieldAsDoubleList(self._feature, field_id)
        try:
            return _ogr.Feature_GetFieldAsString(self._feature, field_id)
        except:
            return _ogr.Feature_GetFieldAsBinary(self._feature, field_id)

    def _iter_field_(self):
        ''''''

        for i, FDR in self._iter_field_defns_():
            Name = _ogr.FieldDefn_GetName(FDR)
            TypeCode = _ogr.FieldDefn_GetType(FDR)
            FieldValue = self._get_field_names_value_(i, TypeCode)
            yield Name, FieldValue

    def _iter_field_value_(self):
        ''''''
        for i, FDR in self._iter_field_defns_():
            TypeCode = _ogr.FieldDefn_GetType(FDR)
            FieldValue = self._get_field_names_value_(i, TypeCode)
            yield FieldValue
            
    def _iter_field_name_(self):
        ''''''
        for _, FDR in self._iter_field_defns_():
            Name = _ogr.FieldDefn_GetName(FDR)
            yield Name
        
    def _iter_field_defns_(self):
        ''''''
        FieldCount = _ogr.FeatureDefn_GetFieldCount(self._feature_defn)
        for i in range(FieldCount):
            FDR = _ogr.FeatureDefn_GetFieldDefn(self._feature_defn, i)
            yield i, FDR
        
    def _iter_geoms_(self):
        ''''''
        NumGeom = _ogr.Geometry_GetGeometryCount(self._geom) 
        if NumGeom >= 1:
            for i in range(NumGeom):
                geom = _ogr.Geometry_GetGeometryRef(self._geom, i)
                yield i, geom 
        else:
            yield 0, self._geom

    def _norm_mfeature_(self, MFeature):

        MFeature = Feature(MFeature)

        if self.SpatRef != MFeature.SpatRef:
            MFeature = MFeature.Reproject(self.SpatRef)
            
        return MFeature  
    
    def __str__(self):
        return f'<Feature:{self.GeomType}>'

    def __repr__(self):
        return f'<Feature:{self.GeomType}>'
    
    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
        return self.FieldsInfo._repr_html_()
 
    def _reset_geom_(self, new_geom):
        '''Reset geometry. -> Feature'''

        FTNew = _ogr.Feature_Clone(self._feature)
        
        _ogr.Feature_SetGeometry(FTNew, new_geom)
        
        NewFeature = Feature(FTNew)

        return NewFeature
    
    def __setitem__(self, field_name_or_id, value):
        
        if isinstance(value, int):
            fun = _ogr.Feature_SetFieldInteger64

        elif isinstance(value, (bytes, bytearray, memoryview)):    
            fun = _ogr.Feature_SetFieldBinary

        else:
            if value is None:
                value = ''
            else:
                value = str(value)

            fun = _ogr.Feature_SetFieldString
            
        if isinstance(field_name_or_id, int):
            field_id = field_name_or_id    
        else:
            field_id = self._get_field_id_(field_name_or_id)  
            if field_id == -1:  
                raise ValueError("Trying to modify a field that doesn't exist!")

        fun(self._feature, field_id, value)
        

            

         
        
  
    ###########################          
