# -*- coding: utf-8 -*-

from . import dtype
from .warp import VectorTranslate
from .base import (BaseDataSet, BaseFeature, pd, np, io, cached_property, 
                   lru_cache, check, env, LoadJson)

from .utils import _MEMTempPath, GetResolution

from .spatref import SpatialReference
from . import vrt, sql

class Layer:

    def __init__(self, GMALayer, **kwargs):

        if isinstance(GMALayer, Layer):
            self._dataset = GMALayer._dataset
            self._layer = GMALayer._layer
            
        elif isinstance(GMALayer, BaseDataSet):
            self._dataset = GMALayer
            layer_id_or_name = kwargs.get('layer_id_or_name', 0)
            self._layer = self._dataset.get_layer(layer_id_or_name)
        else:
            raise RuntimeError(f'Does not support {GMALayer} to Layer!')

        self._geom_at_df = None
        if 'encoding' in kwargs:
            self._encoding = kwargs['encoding']
        else:
            self._encoding = 'UTF-8'

    @cached_property
    def AttributeTable(self):
        '''Get layer attribute table. -> DataFrame'''
        def _read_csv_(PathOrStrIO):
            
            from ..core.iplib import read_csv

            AT = read_csv(PathOrStrIO, 
                          keep_default_na = False,
                          usecols = self._field_names,
                          encoding = self._encoding,
                          dtype = 'O')
   
            return AT
        
        if len(self._field_names) == 0:
            return pd.DataFrame(index = range(len(self)), columns = self._field_names)

        # 写入属性表信息到内存（二进制）
        Driver = self._dataset.driver.upper()
        VSI = self._dataset_link.lower().startswith('/vsimem/')

        if Driver == 'CSV' and not VSI:
            VirtualCSVPath = self._dataset_link
            return _read_csv_(VirtualCSVPath)

        elif Driver in ['GPKG', 'SQLITE'] and not VSI:
            import sqlite3#, os, tempfile

            VirtualCSVPath = self._dataset_link
            conn = sqlite3.connect(VirtualCSVPath)
            AT = pd.read_sql_query(f"SELECT {', '.join(self._field_names)} FROM {self.Name}", conn)
            conn.close()
            
            return AT
        else:
            if Driver == 'CSV':
                VirtualCSVPath = self._dataset_link
            else:  
                VirtualCSVPath = _MEMTempPath('.csv')
                ## 将属性表写入虚拟文件
                self._vector_translate_(VirtualCSVPath, 
                                        format = "CSV",
                                        callback = '',
                                        layers = [self.Name])

            # 以读取的方式打开虚拟文件
            from .base import VSIFRead, Unlink
            ATIO = VSIFRead(VirtualCSVPath)
            DataBytes = bytes(ATIO).decode(self._encoding, errors = 'replace')
            
            Unlink(VirtualCSVPath)
            # 使用 Pandas 读取二进制属性表数据
            AT = _read_csv_(io.StringIO(DataBytes))

            return AT

    @cached_property
    def Boundary(self):
        '''The left, bottom, right, and top borders of the layer. -> tuple'''

        try:
            Boundary = self._layer.extent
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


    def CalculateSummaryStatistics(self, Statistics, Case, StatisticsTypes = 'sum'):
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
        StatisticsTypes = str or list of str. Default 'sum'.
            If list of functions passed, the resulting pivot table will have hierarchical
            columns whose top level are the function names (inferred from the function
            objects themselves). 

            Including: 'min', 'max', 'sum', 'avg', 'count', 'total', 'group_concat'... 
            For more, see SQLite grammar.

        Returns
        ----------
        Type: DataFrame.

        '''
        
        if isinstance(Statistics, str):
            Statistics = [Statistics]

        if isinstance(StatisticsTypes, str):
            StatisticsTypes = [StatisticsTypes]
  
        if isinstance(Case, str):
            Case = [Case]
            
        Group = '","'.join(Case)
        
        SelectFun = []
        for st in StatisticsTypes:
            for s in Statistics:
                SelectFun.append(f'{st}("{s}") AS "{s}_{st}"')
        
        SelectFun = ','.join(SelectFun)

        SQLStatement = f'''SELECT "{Group}", {SelectFun} FROM "{self.Name}" GROUP BY "{Group}"'''

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)    
        
        return GMALayer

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

    def Clip(self, MLayer, **kwargs):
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
        
        Ext = MLayer.Extent()
        SpFilter = Ext.GetFeature()
        
        if (len(self) > len(MLayer) > 100):
            UseSQL = kwargs.get('UseSQL', True)
        else:
            UseSQL = kwargs.get('UseSQL', False)
  
        if UseSQL:
            
            SrcRegion = SpFilter.ExportGeom()
            
            vrt_ds = vrt.build_vrt_ds(self, MLayer, SrcRegion = SrcRegion)
            l1, l2 = vrt_ds.get_layer(0), vrt_ds.get_layer(1)
            
            SQLStatement =  f'''
                                SELECT                                     
                                    ST_Intersection(a1.{l1.geom_col}, a2.{l2.geom_col}) AS geom, 
                                    a1.*%s
                                FROM
                                    "layer1" AS a1,
                                    "layer2" AS a2
                                WHERE
                                    ST_Intersects(a1.{l1.geom_col}, a2.{l2.geom_col})
                                '''              
            if l2.feature_count > 1:
                fid = f',a1.{l1.fid_col}'
                field_names = l1.field_names
                SQLStatement = f'''
                                SELECT
                                    ST_Union(geom) AS geom{',"%s"' * len(field_names) % tuple(field_names)}
                                FROM 
                                    ({SQLStatement})                           
                                GROUP BY 
                                    {l1.fid_col}
                                '''
            else:
                fid = ''
                
            SQLStatement = SQLStatement % fid
            
            BaseDataSet = vrt.execute_sql(vrt_ds, SQLStatement)
            
            NewLayer = Layer(BaseDataSet)  
    
            return NewLayer

        self._layer.set_spatial_filter(SpFilter._geom)
        
        NewLayer = self._copy_empty_layer_()
        self._layer.clip(MLayer._layer, NewLayer._layer,
                          options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES'],
                          callback = env.CallBack
                          )
        self._layer.set_spatial_filter(None)
        
        return NewLayer

    def ClosestPoint(self, MLayer):
        '''
        Calculate the closest point on layer to layer2.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!

        Returns
        ----------
        Type: Layer.

        '''
        MLayer = self._norm_mlayer_(MLayer)
        NorSQL = sql.NormalizeSQL(self, MLayer, SQLGeomFun = 'ST_ClosestPoint')
        NewLayer = NorSQL.Execute()    
 
        return NewLayer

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
        
        Parameters
        ----------
        Name: str or None.
            The new name of the copied layer. Default is the original layer name.

        Returns
        ----------
        Type: Layer.

        '''
        Name = self.Name if Name is None else str(Name)
        
        NewLayer = self.SQLQuery(f'SELECT * FROM "{self.Name}"', NewName = Name)

        return NewLayer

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

        MLayer = self._norm_mlayer_(MLayer)
             
        if DMethod is None:

            UseEllipsoid = check.ValueType(UseEllipsoid, 'bool')

            PType = self.SpatRef.Type

            if PType == 'Geographic':
                UE = ', True' if UseEllipsoid else ''
            else:
                UE = ''
                self._geom_col

            DM = f'ST_Distance(a1.{self._geom_col}, a2.{MLayer._geom_col}{UE}) AS Dis'

        elif DMethod in ['Hausdorff', 'Frechet']:

            DensifyFract  = check.ValueType(DensifyFract, 'preal')
            DensifyFract  = DensifyFract if DensifyFract  <= 1 else 0.99999

            DM = f'ST_{DMethod}Distance(a1.{self._geom_col}, a2.{MLayer._geom_col}, {DensifyFract}) AS Dis'

        else:
            raise ValueError(f'''Unsupported methods: {DMethod}]. Please select one from [None, 'Hausdorff', 'Frechet'].''')

        Len1 = len(str(self.FeatureCount))
        Len2 = len(str(MLayer.FeatureCount))

        SQLStatement = f'''
                        SELECT {DM},
                            printf("L1Geom%0{Len1}d", a1.{self._fid_col}) AS A1,
                            printf("L2Geom%0{Len2}d", a2.{MLayer._fid_col}) AS A2
                        FROM
                            "layer1" AS a1,
                            "layer2" AS a2
                        '''

        vrt_file = vrt.build_vrt_ds(self, MLayer)
        BaseDataSet = vrt.execute_sql(vrt_file, SQLStatement)
        
        GMALayer = Layer(BaseDataSet)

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

    def Erase(self, MLayer, **kwargs):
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
        self._layer.erase(MLayer._layer, NewLayer._layer,
                          options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES'],
                          callback = env.CallBack
                          )

        return NewLayer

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

    def InteriorRing(self, N = 1):
        '''
        Returns a of LinearRings representing the inner boundary of each polygon.
        
        **Optional
        ----------
        N = int. Default 1.
            Extracted inner ring index (starting from 1).

        Returns
        ----------
        Type: Layer.

        '''

        SQLStatement = f'''
                SELECT
                    ST_InteriorRingN({self._geom_col}, {N}) AS geom
                FROM "{self.Name}"
                WHERE ST_NumInteriorRing({self._geom_col}) >= {N}
                '''
        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)

        return GMALayer

    @cached_property
    def FeatureCount(self):
        '''The number of feature. -> int'''
        return self._layer.feature_count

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
        SQLStatement = f'''SELECT ST_MakeValid({self._geom_col}) AS geom, * FROM "{self.Name}"'''

        GMALayer = self.SQLQuery(SQLStatement)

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

        GMALayer = self._vector_translate_(SQLStatement = SQLStatement, 
                                           explodeCollections = True)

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

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)
        
        # return GMALayer

        try:
            pd.set_option('future.no_silent_downcasting', True)
        except:
            pass
        GeomTestRe = GMALayer.AttributeTable
        GeomTestRe = GeomTestRe.replace([-1, 0, 1], [False, False, True])

        return GeomTestRe

    @cached_property
    def GeomType(self):
        '''Geometry type. -> str'''
        GeomType = dtype.GetGeomTypeName(self._layer.geom_type)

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
            FT = self._layer.get_feature(FID + self._first_fid)
            return Feature(FT)
        except:
            for i, FT in enumerate(self):
                if i == FID:
                    return FT
                
            raise RuntimeError(f'Unable to read {FID} feature!') from None
            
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

    def Identity(self, MLayer, MPREFIX = 'L1_', **kwargs):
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
        
        self._layer.identity(MLayer._layer, NewLayer._layer,
                             options = ['SKIP_FAILURES=YES',
                                       'PROMOTE_TO_MULTI=YES',
                                       f'METHOD_PREFIX={MPREFIX}'],
                             callback = env.CallBack)
        
        return NewLayer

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

    def Intersection(self, MLayer, MPREFIX = 'L1_', **kwargs):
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
        
        Ext = MLayer.Extent()
        SpFilter = Ext.GetFeature()
        
        UseSQL = kwargs.get('UseSQL', False)
        if UseSQL:
            SrcRegion = SpFilter.ExportGeom()
    
            vrt_ds = vrt.build_vrt_ds(self, MLayer, SrcRegion = SrcRegion)
            l1, l2 = list(vrt_ds)
            
            l2_field_names = l2.field_names
            if l2_field_names:
                new_a2_fields = ','.join([f'a2.{rg} AS {MPREFIX}{rg}'
                                   for rg in l2.field_names])
            else:
                new_a2_fields = 'a2.*'
    
            SQLStatement = f'''
                            SELECT
                                ST_Intersection(a1.{l1.geom_col}, a2.{l2.geom_col}) AS geom, 
                                a1.*,
                                {new_a2_fields}
                            FROM
                                "layer1" AS a1,
                                "layer2" AS a2
                            WHERE
                                ST_Intersects(a1.{l1.geom_col}, a2.{l2.geom_col})
                            '''
            BaseDataSet = vrt.execute_sql(vrt_ds, SQLStatement)
            NewLayer = Layer(BaseDataSet)  
    
            return NewLayer            
            
        
        self._layer.set_spatial_filter(SpFilter._geom)
        
        NewLayer = self._copy_empty_layer_()
        self._layer.intersection(MLayer._layer, NewLayer._layer,
                          options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES',
                                     f'METHOD_PREFIX={MPREFIX}'],
                          callback = env.CallBack
                          )
        self._layer.set_spatial_filter(None)
        
        return NewLayer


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
        
        MLayers = [self._norm_mlayer_(mly) for mly in MLayers]

        vrt_ds = vrt.VRTDataSource()
        vrt_ds.union_layer(self, *MLayers)
        
        BaseDataSet = vrt_ds.open_vrt()
        
        return Layer(BaseDataSet)

    def JoinTable(self, RLayer, LeftOn = None, RightOn = None, Suffixes = ''):
        '''
        Join the attribute table of RLayer into the first Layer.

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
            length of the right Layer. Default(None) using LeftOn feilds.
            
        Suffixes = str. Default ''.
            Extended character used to mark the RightOn column.

        Returns
        ----------
        Type: Layer.

        '''

        if LeftOn is None:
            LeftOn = self._field_names
        if isinstance(LeftOn, (list, tuple)) is False:
            LeftOn = [LeftOn]

        if RightOn is None:
            RightOn = LeftOn
        if isinstance(RightOn, (list, tuple)) is False:
            RightOn = [RightOn]
            
        On = ' and '.join([f'"layer1".{lf} = "layer2".{rg}'
                           for lf, rg in zip(LeftOn, RightOn)])
        Right = ','.join([f'"layer2".{rg} AS {rg}{Suffixes}'
                           for rg in RLayer._field_names])
        
        SQLStatement = f'''
                        SELECT "layer1".*, {Right}
                             FROM "layer1" 
                        LEFT JOIN "layer2" ON {On};
                        '''

        vrt_file = vrt.build_vrt_ds(self, RLayer)
        BaseDataSet = vrt.execute_sql(vrt_file, SQLStatement)

        NewLayer = Layer(BaseDataSet)

        return NewLayer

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
        return self._layer.name
    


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

        PL = MapF.AddLayer(self, OnlyForPreview = True, **kwargs)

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
        elif self.Projection == '':
            return self.Copy()
        else:
            vrt_ds = vrt.VRTDataSource()
            vrt_ds.warp_layer(self, TargetSRS = NewSpat.Export())
            BaseDataSet = vrt_ds.open_vrt()
            return Layer(BaseDataSet)

    def SQLQuery(self, SQLExpr, *args, **kwargs):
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

        vrt_ds = vrt.VRTDataSource()
        vrt_ds.add_layer(self, SrcSQL = SQLExpr, **kwargs)
        
        NewLayer = Layer(vrt_ds.open_vrt())
 
        return NewLayer

    def SaveAs(self, Output, Format = 'ESRI Shapefile', LayerName = None, 
               Mode = None, **kwargs):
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
            
        LayerName = str or None. Default None.
            Output layer name. Default(None) is the self name.
            
        Mode = str or None. Default None.
            Access mode. Default(None) is 'creation'. Other supported mode include:

            'update', 'append', 'upsert' and 'overwrite'.

        '''
        from ..format.get import GetVectorFormat
        VeFormat = GetVectorFormat(Format)

        ### 清理重复参数
        if 'format' in kwargs:
            kwargs.pop('format')

        if 'layerCreationOptions' in kwargs:
            kwargs.pop('layerCreationOptions')

        if 'accessMode' in kwargs:
            kwargs.pop('accessMode')
            
        if 'layers' in kwargs:
            kwargs.pop('layers')

        if 'layerName' in kwargs:
            kwargs.pop('layerName') 
        ###
        
        ## 新图层名
        if LayerName is not None:
            kwargs['layerName'] = LayerName
        
        ## 保存模式
        if Mode is not None:
            kwargs['accessMode'] = Mode      

        VectorTranslate(self._dataset, Output,
                        format = VeFormat.Format,
                        layerCreationOptions = VeFormat.VLCOptions,
                        layers = self.Name,
                        skipFailures = True,        
                        **kwargs
                        )
        
    def Scale(self, Factor = 1):
        '''
        Select the intersecting features.

        Parameters
        ----------
        Factor = float or list. Default 1.
            X, Y scale factors. If a single value is provided, it is assumed that X = Y.

        Returns
        ----------
        Type: Layer.

        '''

        NorSQL = sql.SimpleSQL(self, SQLGeomFun = 'ScaleCoords', SQLGeomFunPars = Factor)
        NewLayer = NorSQL.Execute()
        
        return NewLayer
    
    def Rotate(self, Angle = 90):
        '''
        Select the intersecting features.

        Parameters
        ----------
        Angle = float. Default 90.
            Rotation angle (In Degrees)  With the point [0, 0] as the origin.

        Returns
        ----------
        Type: Layer.

        '''

        NorSQL = sql.SimpleSQL(self, SQLGeomFun = 'RotateCoords', SQLGeomFunPars = Angle)
        NewLayer = NorSQL.Execute()
        
        return NewLayer
    
    def Shift(self, Distance = 1):
        '''
        Select the intersecting features.

        Parameters
        ----------
        Distance = float or list. Default 1.
            X, Y shift distance. If a single value is provided, it is assumed that X = Y.

        Returns
        ----------
        Type: Layer.

        '''

        NorSQL = sql.SimpleSQL(self, SQLGeomFun = 'ShiftCoords', SQLGeomFunPars = Distance)
        NewLayer = NorSQL.Execute()
        
        return NewLayer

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
        
        MLayer = self._norm_mlayer_(MLayer)
        
        NorSQL = sql.NormalizeSQL(self, MLayer, KeepFields = 0)
        NorSQL.set_where_fun(SLQWhereFun = 'ST_Intersects')
        
        NewLayer = NorSQL.Execute()
        
        return NewLayer
    
    def SelectWhere(self, Expr):
        '''
        Using SQL WHERE expressions to filter features by attribute table fields.

        Parameters
        ----------
        Expr: str.
            The SQL query string expressions to evaluate. For example:
                SQLExpr = 'ROWID = 1 OR Name IN ("GMA", "Layer")'
                'ROWID' and 'Name' are the Layer field names.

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
        
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = MDSQL, SQLGeomFunPars = Tolerance)
        SplSQL.set_where(f'{SplSQL.geom_col} IS NOT NULL')

        NewLayer = SplSQL.Execute()
        
        return NewLayer

    def Single(self):
        '''
        Make multi part geometry into their single counterpart.

        Returns
        ----------
        Type: Layer.

        '''
        
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'CastToSingle')
        NewLayer = SplSQL.Execute()
        
        return NewLayer
    
    def SharedPaths(self, MLayer):
        '''
        Calculate the shared paths between two layers.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!

        Returns
        ----------
        Type: Layer.

        '''
        MLayer = self._norm_mlayer_(MLayer)
        
        NorSQL = sql.NormalizeSQL(self, MLayer, SQLGeomFun = 'ST_SharedPaths')
        NewLayer = NorSQL.Execute()

        return NewLayer
    
    def ShortestLine(self, MLayer):
        '''
        Calculate the shortest line between the geometries of layer and layer2.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!

        Returns
        ----------
        Type: Layer.

        '''
        MLayer = self._norm_mlayer_(MLayer)
        
        NorSQL = sql.NormalizeSQL(self, MLayer, SQLGeomFun = 'ST_ShortestLine')
        NewLayer = NorSQL.Execute()        
        
        return NewLayer
    
    def Snap(self, MLayer = None, Tolerance = 0):
        '''
        Snap vertices to the nearest vertices of another geometry.

        **Optional
        ----------
        MLayer = None or Layer. Default None.
            Another GMA Layer! If None, snap to the grid.
            
        Tolerance = float. Default 0.0.
            Tolerance allowed when processing features. If snapped to the grid, 
            this parameter represents the size of the grid. All points and vertices 
            will be aligned to a grid defined by its origin and size.

        Returns
        ----------
        Type: Layer.

        '''

        if MLayer is not None:
            MLayer = self._norm_mlayer_(MLayer)
            NorSQL = sql.NormalizeSQL(self, MLayer, SQLGeomFun = 'ST_Snap', KeepFields = 0, 
                                      SQLGeomFunPars = Tolerance)
        else:
            NorSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_SnapToGrid', KeepFields = True, 
                                   SQLGeomFunPars = Tolerance)
        NewLayer = NorSQL.Execute()

        return NewLayer

    @cached_property
    def SpatRef(self):
        '''Spatial Reference. -> SpatialReference'''
        return SpatialReference(self._layer.spat_ref)

    def SymDifference(self, MLayer, MPREFIX = 'L1_', **kwargs):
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

        self._layer.sym_difference(MLayer._layer, NewLayer._layer,
                                   options = ['SKIP_FAILURES=YES',
                                            'PROMOTE_TO_MULTI=YES',
                                            f'METHOD_PREFIX={MPREFIX}'],
                                   callback = env.CallBack)

        return NewLayer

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
                return self._geom_at_df[[self._geom_col]]

        RAList = []
        if AttributeTable == True:
            RAList.append(self.AttributeTable)

        if WKTGeometry == True:
            RAList.append(self.GetWKTGeometry())

        ResultDataFrame = pd.concat(RAList, axis = 1)

        if AttributeTable == True and WKTGeometry == True:
            self._geom_at_df = ResultDataFrame

        return ResultDataFrame

    def ToDataSet(self, Resolution = 1, Field = None, Boundary = None, NoData = None):
        '''
        Translate Layer to DataSet!

        **Optional
        ----------
        Resolution = float. Default 1.
            Resolution of the DataSet.

        Field = str or None. Default None.
            The field to be translated. By default (None), the DataSet will be generated with 0 and 1.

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

        # 2 构建转换参数
        if Field is None:
            Options = {'burn_values': [1]}
            GMADT = 'Byte'
        else:
            field_defn = self._layer.feature_defn
            Options = {'options': [f'ATTRIBUTE={Field}']}
            GMADT = None
            for fd_info in field_defn.__iter_field_info__():
                if Field in fd_info:
                    OGRFDT = fd_info[Field][0]
                    GMADT = dtype.FieldToRasterDataType(OGRFDT)
                    break
        if GMADT is None: 
            raise TypeError(f'Field name "{Field}" does not exist, '
                            f'please choose one from {self._field_names}!')

        if NoData is None:
            NoData = dtype.GetDefaultNoDataValue(GMADT)
        else:
            NoData = check.ValueType(NoData, 'real')

        # 2.3 创建栅格数据集
        from .utils import CreateRasterEx
        from .base import RasterizeLayer
        NewBaseDataSet = CreateRasterEx(Shape = (1, YLAT, XLON), DataType = GMADT)
        
        NewBaseDataSet.set_spat_ref(self.SpatRef._spat_ref)
        NewBaseDataSet.set_geo_transform(Transform)
        
        BaseBand = NewBaseDataSet.get_band(1)
        BaseBand.set_nodata(NoData)

        RasterizeLayer(NewBaseDataSet, [1], self._layer, **Options)
        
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
        GType = dtype.GetGeomTypeName(NewGeomType)
        GMALayer = self._vector_translate_(makeValid = True, geometryType = GType)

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

        self._layer.union(MLayer._layer, NewLayer._layer,
                         options = ['SKIP_FAILURES=YES',
                                    'PROMOTE_TO_MULTI=YES',
                                    f'METHOD_PREFIX={MPREFIX}'],
                         callback = env.CallBack)

        return NewLayer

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
        
        self._layer.update(MLayer._layer, NewLayer._layer,
                           options = ['SKIP_FAILURES=YES',
                                    'PROMOTE_TO_MULTI=YES',
                                    'METHOD_PREFIX=""'],
                           callback = env.CallBack)

        return NewLayer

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
                                "{self.Name}"
                        '''

        if Proj is None:
            Proj = None if self.Projection == '' else self.Projection
        else:
            Proj = SpatialReference(Proj).Export()

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement, LayerSRS = Proj)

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
        NewLayer = CreateLayer(Proj = self.SpatRef, GeomType = self.GeomType)
        
        return NewLayer

    @cached_property    
    def _geom_col(self):    
        return self._layer.geom_col
    
    @cached_property    
    def _fid_col(self):
        return self._layer.fid_col

    @cached_property
    def _dataset_link(self):
        '''DataSet path link.--> str'''
        return self._dataset.linked_path

    def _dec_multi_geom_(self):
        '''Decompose the multigeom into geoms!'''
        
        from .create import CreateLayer

        FTs = sum([FT._dec_multi_geom_() for FT in self], [])

        GMALayer = CreateLayer(*FTs, Proj = self.SpatRef, GeomType = self.GeomType)

        return GMALayer

    @cached_property
    def _field_names(self):
        '''Field names. -> list'''
        return self._layer.feature_defn.field_names

    @cached_property
    def _first_fid(self):
        return self._layer.first_fid

    def _norm_mlayer_(self, MLayer):
        '''Normalize the MLayer by referencing the self.'''
        
        if isinstance(MLayer, Feature):
            MLayer = MLayer.ToLayer()

        if self.SpatRef != MLayer.SpatRef:
            MLayer = MLayer.Reproject(self.SpatRef)

        return MLayer
        
    @cached_property
    def _repr_df(self):
        ''''''''
        ft_count = len(self)

        max_repr_len = pd.get_option("display.max_rows")
        max_repr_width = pd.get_option("display.max_columns")

        if  ft_count > max_repr_len:
            
            half_max_epr_len = 5
            
            idx0 = range(half_max_epr_len)
            idx1 = ['...']
            idx2 = range(ft_count-half_max_epr_len, ft_count)

            data0 = (self.GetFeature(i)._iter_field_value_() for i in idx0)
            data1 = [['...'] * len(self._field_names)] # * (ft_count - half_max_epr_len * 2)
            data2= (self.GetFeature(i)._iter_field_value_() for i in idx2)

            df0 = pd.DataFrame(data0, columns = self._field_names, index = idx0)
            df1 = pd.DataFrame(data1, columns = self._field_names, index = idx1)
            df2 = pd.DataFrame(data2, columns = self._field_names, index = idx2)
            
            df = pd.concat([df0, df1, df2])

        else:
            df = self.AttributeTable
            
        if (len(self._field_names) > max_repr_width > 2):

            half_max_epr_width = max_repr_width // 2
            sel_fields = (self._field_names[:half_max_epr_width] + 
                          self._field_names[-half_max_epr_width:])
            
            df = df[sel_fields]
            df.insert(half_max_epr_width, '...', '...')
            
        else:
            repr_df = df

        repr_df = df.to_html()
            
        summary = f'<p>{ft_count} %s × {len(self._field_names)} %s</p>'
        if self.GeomType:
            summary = summary % ('Geometries', 'Fields')
        else:
            summary = summary % ('Rows', 'Fields')
            
        repr_html = ("<div>\n<style scoped>\n .dataframe tbody tr th:only-of-type "
                     "{\nvertical-align: middle;\n    }\n\n.dataframe tbody tr th "
                     "{\n vertical-align: top;\n}\n\n .dataframe thead th{\n "
                     "text-align: right;\n}\n</style>\n%s\n%s</p>\n</div>") % (repr_df, summary)

        return repr_html

    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
        return self._repr_df

    @cached_property
    def _source_information(self):
        '''Source information.'''
        MeDict = LoadJson(self._dataset.info)        
        return MeDict
    
    def _get_slice_(self, indice, axis = 'row'):
        if axis == 'row':
            first_fid = self._first_fid
            features = self.FeatureCount
            sel_all = np.arange(first_fid, features + first_fid).astype('<U11')
        else:
            sel_all = self._field_names  
            
        if isinstance(indice, slice):
            sel = sel_all[indice]
        elif isinstance(indice, int):
            sel = sel_all[slice(indice, indice + 1)]    
        elif isinstance(indice, str):
            sel = [indice] if indice in sel_all else []
        elif isinstance(indice, list):
            sel = list(set(sel_all) & set(indice))
        else:
            sel = []

        return sel
        
    def __getitem__(self, indices):
        '''Sclice[index, columns] Layer. -> Layer'''

        sel_cols, sel_rows = self._field_names, []
        if isinstance(indices, (slice, int, list)):
            sel_rows = self._get_slice_(indices, axis = 'row')
        elif isinstance(indices, tuple):
            sel_rows = self._get_slice_(indices[0], axis = 'row')
            if len(indices) > 1:
                sel_cols = self._get_slice_(indices[1], axis = 'col')   

        SelRows = ','.join(sel_rows)
        SelColumns = ',"%s"' * len(sel_cols) % tuple(sel_cols)
        
        SQLStatement = (f'''SELECT {self._geom_col}{SelColumns} FROM "{self.Name}" '''
                        f'''WHERE {self._fid_col} IN ({SelRows})''')
        GMALayer = self.SQLQuery(SQLExpr = SQLStatement) 
        
        return GMALayer

    def __setitem__(self, indices, value):
        '''Update [index, columns] Layer. -> Layer'''

        sel_cols, sel_rows = self._field_names, []
        if isinstance(indices, (slice, int, list)):
            sel_rows = self._get_slice_(indices, axis = 'row')
        elif isinstance(indices, tuple):
            sel_rows = self._get_slice_(indices[0], axis = 'row')
            if len(indices) > 1:
                sel_cols = indices[1]
                if isinstance(sel_cols, str):
                    sel_cols = [sel_cols]
                elif isinstance(sel_cols, (int, slice)):
                    sel_cols = self._get_slice_(sel_cols, axis = 'col')
                    
        ## 1.初始化数据
        value = np.atleast_2d(value)
        if value.ndim != 2:
            raise ValueError('The shape is inconsistent!')
        if value.size == 1:
            value = value.flatten()[0]
        elif value.shape == (len(sel_rows), len(sel_cols)): 
            pass
        elif value.shape == (len(sel_cols), len(sel_rows)):
            value = value.T
        else:
            raise ValueError('The shape is inconsistent!')

        values = pd.DataFrame(value, index = sel_rows, columns = sel_cols)

        ## 2.新增列
        new_fields = set(sel_cols) - set(self._field_names)     
        if new_fields:
            dtypes = values.dtypes
            for n in new_fields:
                ftype = dtype.GetFieldDataTypeCode(dtypes[n])
                self._layer.create_new_field(n, ftype)
        
        ############################################ 开始事务               
        ## 修改并写入字段
        for r, D in values.iterrows():
            feature = self._layer.get_feature(int(r))
            for n, v in D.items():
                feature.set_field(n, v)
            self._layer.set_feature(feature)
        ############################################ 提交事务    
        
        ## 清除缓存
        self._clear_caches_()
        self._layer.re_reading()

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
        for base_ft in self._layer:
            yield Feature(base_ft)
            
    def _unlink_(self):
        self._dataset.un_link()
        
    def _vector_translate_(self, Output = None, **kwargs):
        
        if Output is None:
            Output = _MEMTempPath()
        
        if 'layers' not in kwargs:
            kwargs['layers'] = [self.Name]
              
        if 'skipFailures' not in kwargs:
            kwargs['skipFailures'] = True
            
        if 'SQLDialect' not in kwargs:
            kwargs['SQLDialect'] = 'SQLite'     
            
        if 'makeValid' not in kwargs:
            kwargs['makeValid'] = True

        BaseDataSet = VectorTranslate(self._dataset, Output, **kwargs)
        
        return Layer(BaseDataSet)

    def __enter__(self):
        return self

    def __exit__(self):
        del self

class Feature:

    def __init__(self, GMAFeature):

        if isinstance(GMAFeature, Feature):
            self._feature = GMAFeature._feature
        elif isinstance(GMAFeature, BaseFeature):
            self._feature = GMAFeature
        else:
            raise RuntimeError(f'Does not support {GMAFeature} to Feature!')

        self._geom = self._feature.geom
        self._feature_defn = self._feature.feature_defn

    @cached_property
    def Area(self):
        '''The area of the feature (current coordinate system unit). -> float'''
        return self._geom.area

    @cached_property
    def Boundary(self):
        '''The left, bottom, right, and top borders of the Feature. -> tuple'''
        Left, Right, Bottom, Top = self._geom.extent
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
        GeomResult = self._geom.goverlay(MFeature._geom, method = 'Difference')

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
        Dis = self._geom.goverlay(MFeature._geom, method = 'Distance')
        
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
        Geom = self._geom.export(Type)

        return Geom

    @cached_property
    def FID(self):
        '''Feature ID. -> int'''
        return self._feature.fid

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

        for i, fdn in self._iter_fdn_():

            Name = fdn.name

            TypeName = fdn.data_type_name
            TypeCode = fdn.data_type
            Precision = fdn.precision
            Width = fdn.width

            FieldValue = self._feature._get_field_value_(fdn, i)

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

            if Geom.geom_count >= 1:
                Points = [Get(sg) for sg in Geom]
            else:  
                Points = Geom.get_points()
                
            return Points

        return Get(self._geom)

    @cached_property
    def GeomType(self):
        '''Geometry type name. -> str'''
        return dtype.GetGeomTypeName(self._geom.geom_type)

    @cached_property
    def GeometricCenter(self):
        '''Geometric center of the Feature. -> list'''
        GC = list(np.mean(self.Points2D, axis = 0))
        return GC

    @cached_property
    def GeometryCount(self):
        '''The number of geometry. -> int'''
        return self._geom.geom_count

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
        GeomResult = self._geom.goverlay(MFeature._geom, method = 'Intersection')

        NewFeature = self._reset_geom_(GeomResult)

        return NewFeature
    
    def IsEmpty(self):
        
        if self._geom is None:
            return True
        return self._geom.is_empty()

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

        return self._geom.geom_test(MFeature._geom, 'Contains')


    def IsIntersects(self, MFeature):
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
        
        return self._geom.geom_test(MFeature._geom, 'Intersect')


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
        
        return self._geom.geom_test(MFeature._geom, 'Overlaps')


    def IsRing(self):
        '''
        Test if the feature is a ring.

        Returns
        ----------
        Type: bool.

        '''
        return self._geom.geom_test(method = 'IsRing')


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

        return self._geom.geom_test(MFeature._geom, 'Touches')


    def IsValid(self):
        '''
        Test if the feature is valid.

        Returns
        ----------
        Type: bool.

        '''
        return self._geom.geom_test(method = 'IsValid')

    @cached_property
    def Length(self):
        '''The length of the feature (current coordinate system unit). -> float'''
        return self._geom.length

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
        # 坐标转换
        GeomResult = self._geom.copy()
        try:
            from .spatref import CoordinateTransformation
            Tran = CoordinateTransformation(self.SpatRef, NewProj)
            
            Info = Tran.GeometryTransform(GeomResult)
    
            if Info != 0:
                FTLayer = self.ToLayer()
                NewFeature = FTLayer.Reproject(NewProj).GetFeature(0)
                FTLayer._unlink_()
            else:
                NewFeature = self._reset_geom_(GeomResult)
        except:
            NewFeature = self._reset_geom_(GeomResult)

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
        GeomResult = self._geom.self_tran(Tolerance, method = 'Simplify')

        NewFeature = self._reset_geom_(GeomResult)

        return NewFeature

    @cached_property
    def SpatRef(self):
        '''Spatial Reference. -> SpatialReference'''

        return SpatialReference(self._geom.spat_ref)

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
        GeomResult = self._geom.goverlay(MFeature._geom, method = 'SymDifference')

        NewFeature = self._reset_geom_(GeomResult)

        return NewFeature

    def ToLayer(self, Name = None):
        '''
        To GMA Layer!

        **Optional
        ----------
        Name = str or None. Default None.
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
        GeomResult = self._geom.goverlay(MFeature._geom, method = 'Union')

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
        
        values = [self._feature._get_field_value_(fdn, i) 
                  for i, fdn in self._iter_fdn_()]
        f_names = self._field_names
        
        for sub_geom in self._geom:

            OGRFeature = BaseFeature(self._feature_defn)
 
            OGRFeature.set_geom(sub_geom)
            
            ## 添加字段
            for n, v in zip(f_names, values):
                OGRFeature.set_field(n, v)
            
            Features.append(Feature(OGRFeature))

        return Features

    @cached_property
    def _ele_geom_points(self):
    
        GeomsP = []
        def Get(Geom):
            for sub_geom in Geom:
                if sub_geom.geom_count >= 1:
                    Get(sub_geom)
                else:  
                    GeomsP.append(sub_geom.get_points())
        Get(self._geom)

        return GeomsP

    @cached_property
    def _field_names(self):
        '''Field names. -> list''' 
        return self._feature_defn.field_names

    def _iter_field_value_(self):

        for i, fdn in self._iter_fdn_():
            yield self._feature._get_field_value_(fdn, i)

    def _iter_geom_(self):
        ''''''
        for i, geom in enumerate(self._geom):
            yield i, geom
       
    def _iter_fdn_(self):
        ''''''
        for i, fdn in enumerate(self._feature_defn):
            yield i, fdn        
        
    def _norm_mfeature_(self, MFeature):

        if not isinstance(MFeature, Feature):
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

        FTNew = self._feature.copy()
        
        if new_geom.spat_ref is None:
            new_geom.set_spat_ref(self.SpatRef._spat_ref)
        
        FTNew.set_geom(new_geom)
  
        NewFeature = Feature(FTNew)

        return NewFeature

    def __setitem__(self, field_name_or_id, value):

        self._feature.set_field(field_name_or_id, value)

        self._clear_cached_()

    ###########################
