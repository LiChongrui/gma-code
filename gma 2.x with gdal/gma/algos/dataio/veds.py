# -*- coding: utf-8 -*-

from . import dtype
from .warp import VectorTranslate
from .base import (BaseDataSet, BaseFeature, pd, np, io, cached_property,
                   lru_cache, check, env, LoadJson, tools)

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
        return self._to_pandas_()
    
    @property
    def Boundary(self):
        '''The left, bottom, right, and top borders of the layer. -> tuple'''
        try:
            Boundary = self._layer.extent
            Boundary = (Boundary[0], Boundary[2], Boundary[1], Boundary[3])
        except:
            Boundary = (0, 0, 1, 1)

        return Boundary

    def Buffer(self, Distance = 10, LineSide = 'Both', Dissolve = False, **kwargs):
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
        
        if LineSide == 'Left':
            MDSQL = 'ST_SingleSidedBuffer'
            pars = [Distance, 1]
        elif LineSide == 'Right':
            MDSQL = 'ST_SingleSidedBuffer'
            pars = [Distance, 1]
        else:
            MDSQL = 'ST_Buffer'
            pars = [Distance]

        if Dissolve == True:
            GeomFun = 'ST_Union'
        else:
            GeomFun = None

        SplSQL = sql.SimpleSQL(self, SQLGeomFun = GeomFun)
        SplSQL.set_geom_fun(MDSQL, *pars)

        NewLayer = SplSQL.Execute(GeometryType = 'wkbMultiPolygon', tranOpts = kwargs)
        return NewLayer

    def CalculateGeometry(self, GeomType = False, Length = True, EllipsoidLength = False, 
                          Area = True, EllipsoidArea = False, 
                          Circularity = False, NumPoints = False, NumGeometries = False, 
                          Centroid = False, GeomCenter = False, **kwargs):
        '''
        Calculate geometry attribute.

        **Optional
        ----------
        GeomType = bool. Default False.
            Whether to get the type of the geometry.
            
        Length = bool. Default True.
            Whether to calculate the length of a line or the perimeter of the polygon.
            GeoGCS: deg; ProjCS:m.

        EllipsoidLength = bool. Default False.
            Whether to calculate the length of a line or the perimeter of the polygon 
            using crs's ellipsoid. Unit: m.

        Area = bool. Default True.
            Whether to calculate the area of the polygon. GeoGCS: deg2; ProjCS:m2.

        EllipsoidArea = bool. Default False.
            Whether to calculate the area of the polygon using crs's ellipsoid. Unit: m2.

        Circularity = bool. Default False.
            Whether to computes the Circularity Index from the given Geometry.

        NumPoints = bool. Default False.
            Whether to count the number of inflection points.

        NumGeometries = bool. Default False.
            Whether to count the number of geometries.

        Centroid = bool. Default False.
            Whether to calculate the centroid of geometric.

        GeomCenter = bool. Default False.
            Whether to calculate the geometric center.

        Returns
        ----------
        Type: Layer.
        '''
        Select = ''
        if GeomType is True:
            Select += f'''ST_GeometryType({self._geom_col}) AS GeomType,'''
            
        if Length is True:
            Select += f'''CASE
                            WHEN ST_GeometryType({self._geom_col}) LIKE "%POLYGON%"
                                THEN ST_Perimeter({self._geom_col})
                            ELSE ST_Length({self._geom_col})
                          END AS Length,'''
                          
        if EllipsoidLength is True:
            Select += f'''CASE
                            WHEN ST_GeometryType({self._geom_col}) LIKE "%POLYGON%"
                                THEN ST_Perimeter({self._geom_col}, True)
                            ELSE ST_Length({self._geom_col}, True)
                          END AS EllipsoidLength,'''

        if Area is True:
            Select += f'''CASE
                            WHEN ST_GeometryType({self._geom_col}) LIKE "%POLYGON%"
                                THEN ST_Area({self._geom_col})
                            ELSE 0
                          END AS Area,'''

        if EllipsoidArea is True:
            Select += f'''CASE
                            WHEN ST_GeometryType({self._geom_col}) LIKE "%POLYGON%"
                                THEN ST_Area({self._geom_col}, True) 
                            ELSE 0
                           END AS EllipsoidArea,'''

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
        
        SQLStatement = f'''SELECT *, {Select[:-1]} FROM "{self.Name}"'''

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement, tranOpts = kwargs)
        
        return GMALayer

    def CalculateSummaryStatistics(self, Statistics, Case = None, StatisticsTypes = 'sum'):
        '''
        Calculates summary statistics for fields in a table.

        Parameters
        ----------
        Statistics: str or list.
            Specifies the numeric field or fields containing the attribute values
            that will be used to calculate the specified statistic. Multiple statistic
            and field combinations can be specified.

        **Optional
        ----------
        Case = str, list or None. Default None.
            The field or fields in the input that will be used to calculate statistics
            separately for each unique attribute value (or combination of attribute values
            when multiple fields are specified).
            
        StatisticsTypes = str or list of str. Default 'sum'.
            If list of functions passed, the resulting pivot table will have hierarchical
            columns whose top level are the function names (inferred from the function
            objects themselves). 

            Including: 'min', 'max', 'sum', 'avg', 'count', 'total', 'group_concat'... 
            For more, see SQLite grammar.

        Returns
        ----------
        Type: Layer.

        '''
        
        if isinstance(Statistics, str):
            Statistics = [Statistics]

        if isinstance(StatisticsTypes, str):
            StatisticsTypes = [StatisticsTypes]
            
        if isinstance(Case, str):
            Case = [Case]
            Group =  '","'.join(Case)
            GroupBy = f'GROUP BY "{Group}"'
            Group = f'"{Group}",'
        else:
            Group = ''
            GroupBy = ''
            
        SelectFun = []
        for st in StatisticsTypes:
            for s in Statistics:
                SelectFun.append(f'{st}("{s}") AS "{s}_{st}"')  
        SelectFun = ','.join(SelectFun)

        SQLStatement = f'''SELECT {Group}{SelectFun} FROM "{self.Name}" {GroupBy}'''
        GMALayer = self.SQLQuery(SQLExpr = SQLStatement)    
        
        return GMALayer

    def Centroid(self, **kwargs):
        '''
        The points representing the centroid of each geometry.

        Returns
        ----------
        Type: Layer.

        '''
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_Centroid')
        NewLayer = SplSQL.Execute(GeometryType = 'wkbMultiPoint', tranOpts = kwargs)
        return NewLayer
        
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

        if (len(self) > len(MLayer) > 100):
            UseSQL = kwargs.get('UseSQL', True)
        else:
            UseSQL = kwargs.get('UseSQL', False)
  
        if UseSQL:
            
            if len(Ext) == 0:
                SrcRegion = None
            else:
                SpFilter = Ext.GetFeature()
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
            BaseDataSet = vrt.execute_sql(vrt_ds, SQLStatement, tranOpts = kwargs)
            
            NewLayer = Layer(BaseDataSet)  
    
            return NewLayer

        if len(Ext) > 0:
            SpFilter = Ext.GetFeature()
            self._layer.set_spatial_filter(SpFilter._geom)
        
        NewLayer = self._copy_empty_layer_(**kwargs)
        self._layer.clip(MLayer._layer, NewLayer._layer,
                          options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES'],
                          callback = env.CallBack
                          )
        self._layer.set_spatial_filter(None)
        
        return NewLayer

    def ClosestPoint(self, MLayer, **kwargs):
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
        NewLayer = NorSQL.Execute(GeometryType = 'wkbMultiPoint', tranOpts = kwargs)
 
        return NewLayer

    def Collect(self, FieldName = None, **kwargs):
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
            Group = None
            # KeepFields = False
        else:
            FieldName = tools.keep_iterable(FieldName)
            for fn in FieldName:
                if fn not in self.FieldNames:
                    raise ValueError(f'{fn} is not attribute table field names.')
            Group = FieldName
        
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_Collect', KeepFields = True, 
                               GroupBy = Group)
        NewLayer = SplSQL.Execute(tranOpts = kwargs)
        
        return NewLayer

    def ConcaveHull(self, **kwargs):
        '''
        The concave hull of a geometry is the smallest concave Polygon containing
        all the points in each geometry.

        Returns
        ----------
        Type: Layer.

        '''
        
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_ConcaveHull', KeepFields = False)
        NewLayer = SplSQL.Execute(GeometryType = 'wkbMultiPolygon', tranOpts = kwargs)
        
        return NewLayer

    def ConvexHull(self, **kwargs):
        '''
        The convex hull of a geometry is the smallest convex Polygon containing all
        the points in each geometry.

        Returns
        ----------
        Type: Layer.

        '''
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_ConvexHull', KeepFields = False)
        NewLayer = SplSQL.Execute(GeometryType = 'wkbMultiPolygon', tranOpts = kwargs)
        
        return NewLayer


    def Copy(self, Name = None, **kwargs):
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
        NewLayer = self.SQLQuery(f'SELECT * FROM "{self.Name}"', NewName = Name, 
                                 tranOpts = kwargs)

        return NewLayer

    def DelaunayTriangulation(self, Tolerance = 0, **kwargs):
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

        NorSQL = sql.NormalizeSQL(self, SQLGeomFun = 'ST_Collect')
        NorSQL.set_geom_fun('ST_DelaunayTriangulation', Tolerance)
        kwargs.update(dict(explodeCollections = True))
        NewLayer = NorSQL.Execute(GeometryType = 'wkbMultiPolygon',
                                  tranOpts = kwargs)

        return NewLayer

    def Dissolve(self, FieldName = None, **kwargs):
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
            Group = None
            # KeepFields = False
        else:
            FieldName = tools.keep_iterable(FieldName)
            for fn in FieldName:
                if fn not in self.FieldNames:
                    raise ValueError(f'{fn} is not attribute table field names.')
            Group = FieldName
        
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_Union', KeepFields = True, 
                               GroupBy = Group)
        NewLayer = SplSQL.Execute(tranOpts = kwargs)
        
        return NewLayer

    def Distance(self, MLayer, DMethod = None, UseEllipsoid = False, DensifyFract = 0.1, **kwargs):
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

        BaseDataSet = vrt.execute_sql(vrt_file, SQLStatement, tranOpts = kwargs)

        GMALayer = Layer(BaseDataSet)

        Out = pd.pivot_table(GMALayer.AttributeTable, values = 'Dis', 
                             index = 'A1', columns = 'A2')
        Out.index.name = None
        Out.columns.name = None

        return Out

    def Envelope(self, Union = False, **kwargs):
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

        SQLStatement = f'''SELECT {MDSQL} AS geom,{self._field_col} FROM "{self.Name}"'''

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement, tranOpts = kwargs)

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

        NewLayer = self._copy_empty_layer_(**kwargs)
        self._layer.erase(MLayer._layer, NewLayer._layer,
                          options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES'],
                          callback = env.CallBack
                          )

        return NewLayer

    def Explode(self, **kwargs):
        '''
        Separate a selected multipart feature into its individual.

        Returns
        ----------
        Type: Layer.

        '''
        GMALayer = self._vector_translate_(explodeCollections = True, **kwargs)
        
        return GMALayer

    
    def Extent(self, **kwargs):
        '''
        The extent of a geometry is the bounding rectangle.

        Returns
        ----------
        Type: Layer.

        '''
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'Extent', KeepFields = False)
        NewLayer = SplSQL.Execute(GeometryType = 'wkbMultiPolygon', tranOpts = kwargs)

        return NewLayer

    def ExteriorRing(self, **kwargs):
        '''
        Returns a of LinearRings representing the outer boundary of each polygon.

        Returns
        ----------
        Type: Layer.

        '''
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_ExteriorRing', KeepFields = False)
        NewLayer = SplSQL.Execute(GeometryType = 'wkbLineString', tranOpts = kwargs)
        
        return NewLayer

    def InteriorRing(self, N = 1, **kwargs):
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
        GMALayer = self.SQLQuery(SQLExpr = SQLStatement, tranOpts = kwargs)

        return GMALayer

    @property
    def FeatureCount(self):
        '''The number of feature. -> int'''
        return self._layer.feature_count
    
    @property
    def FieldNames(self):
        '''Field names. -> list'''
        return self._layer.feature_defn.field_names

    @property
    def FieldsInfo(self):
        '''The name, data type, precision, and width of each field. -> DataFrame'''

        FT = self.GetFeature(0)

        FieldsInfo = FT.FieldsInfo
        FieldsInfo = FieldsInfo.drop('Values', axis = 1)

        return FieldsInfo

    def FixGeometry(self, **kwargs):
        '''
        Fix invalid geometric features in Layer.

        Returns
        ----------
        Type: Layer.

        '''

        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_MakeValid')
        NewLayer = SplSQL.Execute(tranOpts = kwargs)
        
        return NewLayer

    def GenGrid(self, GridType = 'Square', Size = 1, **kwargs):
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
            MDSQL = 'ST_SquareGrid'
        elif GridType == 'Triangular':
            MDSQL = 'ST_TriangularGrid'
        elif GridType == 'Hexagonal':
            MDSQL = 'ST_HexagonalGrid'
        else:
            raise ValueError("Please select one GridType from ['Square', 'Triangular', 'Hexagonal'].")
        
        NorSQL = sql.NormalizeSQL(self, SQLGeomFun = 'ST_Union')
        NorSQL.set_geom_fun(MDSQL, Size)
        
        kwargs.update(dict(explodeCollections = True))
        NewLayer = NorSQL.Execute(GeometryType = 'wkbMultiPolygon', 
                                  tranOpts = kwargs)

        return NewLayer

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
        
        try:
            pd.set_option('future.no_silent_downcasting', True)
        except:
            pass
        GeomTestRe = GMALayer.AttributeTable
        GeomTestRe = GeomTestRe.replace([-1, 0, 1], [False, False, True])

        return GeomTestRe
    
    @property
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
        NewLayer = self._copy_empty_layer_(**kwargs)
        
        self._layer.identity(MLayer._layer, NewLayer._layer,
                             options = ['SKIP_FAILURES=YES',
                                        'PROMOTE_TO_MULTI=YES',
                                        f'METHOD_PREFIX={MPREFIX}'],
                             callback = env.CallBack)
        
        return NewLayer

    @property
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
        
        UseSQL = kwargs.get('UseSQL', False)
        if UseSQL:
            
            if len(Ext) == 0:
                SrcRegion = None
            else:
                SpFilter = Ext.GetFeature()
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
            BaseDataSet = vrt.execute_sql(vrt_ds, SQLStatement, tranOpts = kwargs)
            NewLayer = Layer(BaseDataSet)  
    
            return NewLayer            
            
        if len(Ext) > 0:
            SpFilter = Ext.GetFeature()
            self._layer.set_spatial_filter(SpFilter._geom)
        
        NewLayer = self._copy_empty_layer_(**kwargs)
        self._layer.intersection(MLayer._layer, NewLayer._layer,
                          options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES',
                                     f'METHOD_PREFIX={MPREFIX}'],
                          callback = env.CallBack
                          )
        self._layer.set_spatial_filter(None)
        
        return NewLayer
    
    def JoinTable(self, RLayer, LeftOn = None, RightOn = None, Suffixes = '', **kwargs):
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
            length of the left Layer. Default(None) using self RowID column.

        RightOn = str, list or None. Default None.
            Feild names to join on in the right Layer. Can also be a list of the
            length of the right Layer. Default(None) using RLayer RowID column.
            
        Suffixes = str. Default ''.
            Extended character used to mark the RightOn column.

        Returns
        ----------
        Type: Layer.

        '''
        vrt_file = vrt.build_vrt_ds(self, RLayer)
        
        if LeftOn is None and RightOn is None:
            On = f'"layer1".{self._fid_col} = "layer2".{RLayer._fid_col}'
        else:
            if LeftOn is None:
                LeftOn = self.FieldNames
            if isinstance(LeftOn, (list, tuple)) is False:
                LeftOn = [LeftOn]
    
            if RightOn is None:
                RightOn = LeftOn
            if isinstance(RightOn, (list, tuple)) is False:
                RightOn = [RightOn]
                
            On = ' and '.join([f'"layer1".{lf} = "layer2".{rg}'
                               for lf, rg in zip(LeftOn, RightOn)])
        
        Right = ','.join([f'"layer2".{rg} AS {rg}{Suffixes}'
                           for rg in RLayer.FieldNames])
        SQLStatement = f'''
                        SELECT "layer1".*, {Right}
                           FROM "layer1" 
                        LEFT JOIN "layer2" ON {On}
                        '''
        BaseDataSet = vrt.execute_sql(vrt_file, SQLStatement, tranOpts = kwargs)

        NewLayer = Layer(BaseDataSet)

        return NewLayer

    def Merge(self, *MLayers, **kwargs):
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
        
        BaseDataSet = vrt_ds.open_vrt(**kwargs)
        
        return Layer(BaseDataSet)

    @property
    def Metadata(self):
        '''Layer metadata. -> dict'''
        MeDict = self._source_information

        return MeDict.get('metadata', {})
    
    def MinBoundingCircle(self, **kwargs):
        '''
        Constructs the Minimum Bounding Circle for a generic geometry.

        Returns
        ----------
        Type: Layer.

        '''
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'GEOSMinimumBoundingCircle')
        NewLayer = SplSQL.Execute(GeometryType = 'wkbMultiPolygon', tranOpts = kwargs)

        return NewLayer

    def MinRotatedRectangle(self, **kwargs):
        '''
        Calculate the minimum rotated rectangular polygon which encloses the input geometry.

        Returns
        ----------
        Type: Layer.

        '''
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'GEOSMinimumRotatedRectangle')
        NewLayer = SplSQL.Execute(GeometryType = 'wkbMultiPolygon', tranOpts = kwargs)
        
        return NewLayer
    
    def MinWidth(self, **kwargs):
        '''
        Calculate the LINESTRING geometry which represents the minimum diameter of the geometry.

        Returns
        ----------
        Type: Layer.

        '''
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'GEOSMinimumWidth')
        NewLayer = SplSQL.Execute(GeometryType = 'wkbMultiLineString', tranOpts = kwargs)
        
        return NewLayer

    def Multi(self, **kwargs):
        '''
        Make single part geometry into their multi counterpart.

        Returns
        ----------
        Type: Layer.

        '''
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_Multi')
        NewLayer = SplSQL.Execute(tranOpts = kwargs)

        return NewLayer

    @property
    def Name(self):
        '''Layer name. -> str'''
        return self._layer.name
    
    def PointOnSurface(self, **kwargs):
        '''
        Computes a point guaranteed to lie in a polygon, or on a geometry.

        Returns
        ----------
        Type: Layer.

        '''
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_PointOnSurface')
        NewLayer = SplSQL.Execute(GeometryType = 'wkbMultiPoint', tranOpts = kwargs)
        
        return NewLayer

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

    @property
    def Projection(self):
        '''Feature projection. -> str'''
        return self.SpatRef.Export()

    def RemoveRepeatedPoints(self, **kwargs):
        '''
        Remove all duplicate points.

        Returns
        ----------
        Type: Layer.

        '''

        SQLStatement = (f'SELECT RemoveRepeatedPoints({self._geom_col}) AS geom,'
                        '{self._field_col} FROM "{self.Name}"')

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement, tranOpts = kwargs)

        return GMALayer
    
    def Rename(self, NewName):
        '''
        Rename the layer' name to the new name.

        Parameters
        ----------   
        NewName: str.
            New Layer name.  
            
        '''
        self._layer.rename(str(NewName))

    def Reproject(self, NewProj = 'WGS84', **kwargs):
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
            return self.Copy(**kwargs)
        elif self.Projection == '':
            return self.Copy(**kwargs)
        else:
            vrt_ds = vrt.VRTDataSource()
            vrt_ds.warp_layer(self, TargetSRS = NewSpat.Export())
            BaseDataSet = vrt_ds.open_vrt(**kwargs)
            return Layer(BaseDataSet)
    
    def Rotate(self, Angle = 90, **kwargs):
        '''
        Rotate an angle of the layer.

        Parameters
        ----------
        Angle = float. Default 90.
            Rotation angle (In Degrees) with the point [0, 0] as the origin.

        Returns
        ----------
        Type: Layer.

        '''

        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'RotateCoords', SQLGeomFunPars = Angle)
        NewLayer = SplSQL.Execute(tranOpts = kwargs)
        
        return NewLayer

    def SQLQuery(self, SQLExpr, tranOpts = {}, *args, **kwargs):
        '''
        Query the data with a full SpatiaLite SQL expression.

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

        NewLayer = Layer(vrt_ds.open_vrt(**tranOpts))

        return NewLayer

    def SaveAs(self, Output, Format = 'ESRI Shapefile', LayerName = None,  Mode = None, 
               **kwargs):
        '''
        Save Layer as a vector file.

        Parameters
        ----------
        Output: str.
            The output vector file path.

        **Optional
        ----------
        Format = str. Default 'ESRI Shapefile'.
            Output file format. For other formats, see gft.RasterSummary().CreatableFormats.
            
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
        
    def Scale(self, Factor = 1, **kwargs):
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

        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ScaleCoords', SQLGeomFunPars = Factor)
        NewLayer = SplSQL.Execute(tranOpts = kwargs)
        
        return NewLayer

    def Shift(self, Distance = 1, **kwargs):
        '''
        Shilf a distance of the layer.

        Parameters
        ----------
        Distance = float or list. Default 1.
            X, Y shift distance. If a single value is provided, it is assumed that X = Y.

        Returns
        ----------
        Type: Layer.

        '''
        
        Distance = tools.resize_items(Distance, 2)

        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ShiftCoords', SQLGeomFunPars = Distance)
        NewLayer = SplSQL.Execute(tranOpts = kwargs)
        
        return NewLayer

    def SelectIntersect(self, MLayer, **kwargs):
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
        
        NorSQL = sql.NormalizeSQL(self, MLayer, KeepFieldsLayerID = 0)
        NorSQL.set_where_fun(SLQWhereFun = 'ST_Intersects')
        
        kwargs.update(dict(geometryType = self.GeomType))
        NewLayer = NorSQL.Execute(tranOpts = kwargs)
        
        return NewLayer
    
    def SelectWhere(self, Expr, **kwargs):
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

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement, tranOpts = kwargs)

        return GMALayer

    def Simplify(self, Tolerance = 0, PreserveTopology = False, **kwargs):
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

        NewLayer = SplSQL.Execute(tranOpts = kwargs)
        
        return NewLayer

    def Single(self, **kwargs):
        '''
        Make multi part geometry into their single counterpart.

        Returns
        ----------
        Type: Layer.

        '''
        
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'CastToSingle')
        NewLayer = SplSQL.Execute(tranOpts = kwargs)
        
        return NewLayer
    
    def SharedPaths(self, MLayer, **kwargs):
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
        NewLayer = NorSQL.Execute(GeometryType = 'wkbMultiLineString', tranOpts = kwargs)

        return NewLayer
    
    def ShortestLine(self, MLayer, **kwargs):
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
        NewLayer = NorSQL.Execute(GeometryType = 'wkbMultiLineString', tranOpts = kwargs)      
        
        return NewLayer
    
    def Snap(self, MLayer = None, Tolerance = 0, **kwargs):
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
            SelSQL = sql.NormalizeSQL(self, MLayer, SQLGeomFun = 'ST_Snap', KeepFieldsLayerID = 0, 
                                      SQLGeomFunPars = Tolerance)
        else:
            SelSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_SnapToGrid', KeepFields = True, 
                                   SQLGeomFunPars = Tolerance)
        NewLayer = SelSQL.Execute(tranOpts = kwargs)

        return NewLayer

    @property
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
        NewLayer = self._copy_empty_layer_(**kwargs)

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
                return self._geom_at_df[self.FieldNames]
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

    def ToDataSet(self, Resolution = 1, Field = None, Boundary = None, NoData = None, **kwargs):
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
                            f'please choose one from {self.FieldNames}!')

        if NoData is None:
            NoData = dtype.GetDefaultNoDataValue(GMADT)
        else:
            NoData = check.ValueType(NoData, 'real')

        # 2.3 创建栅格数据集
        from .utils import CreateRasterEx
        from .base import RasterizeLayer
        NewBaseDataSet = CreateRasterEx(Shape = (1, YLAT, XLON), DataType = GMADT, **kwargs)
        
        NewBaseDataSet.set_spat_ref(self.SpatRef._spat_ref)
        NewBaseDataSet.set_geo_transform(Transform)
        
        BaseBand = NewBaseDataSet.get_band(1)
        BaseBand.set_nodata(NoData)

        RasterizeLayer(NewBaseDataSet, [1], self._layer, **Options)
        
        return DataSet(NewBaseDataSet)

    def ToOtherGeomType(self, NewGeomType = 'MultiPolygon', **kwargs):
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
        GMALayer = self._vector_translate_(makeValid = True, geometryType = GType, **kwargs)

        return GMALayer

    def Union(self, MLayer, MPREFIX = 'L1_', **kwargs):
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

        NewLayer = self._copy_empty_layer_(**kwargs)

        self._layer.union(MLayer._layer, NewLayer._layer,
                          options = ['SKIP_FAILURES=YES',
                                     'PROMOTE_TO_MULTI=YES',
                                     f'METHOD_PREFIX={MPREFIX}'],
                          callback = env.CallBack)

        return NewLayer

    def Update(self, MLayer, **kwargs):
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

        NewLayer = self._copy_empty_layer_(**kwargs)
        
        self._layer.update(MLayer._layer, NewLayer._layer,
                           options = ['SKIP_FAILURES=YES',
                                    'PROMOTE_TO_MULTI=YES',
                                    'METHOD_PREFIX=""'],
                           callback = env.CallBack)

        return NewLayer

    def VerticesToPoints(self, **kwargs):
        '''
        Creates points generated from specified vertices or locations.

        Returns
        ----------
        Type: Layer.

        '''

        SQLStatement = f'''SELECT ST_DissolvePoints({self._geom_col}) AS geom, * FROM "{self.Name}"'''

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement, tranOpts = kwargs)

        return GMALayer

    def VoronojDiagram(self, ExtraFrameSize = 5, **kwargs):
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

        NorSQL = sql.NormalizeSQL(self, SQLGeomFun = 'ST_Collect')
        NorSQL.set_geom_fun('ST_VoronojDiagram', False, ExtraFrameSize)
        
        kwargs.update(dict(geometryType = 'MultiPolygon', explodeCollections = True))
        NewLayer = NorSQL.Execute(tranOpts = kwargs)

        return NewLayer

    def XYTableToPoint(self, XField, YField, Proj = None, **kwargs):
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

        if XField in self.FieldNames and YField in self.FieldNames:
            pass
        else:
            raise ValueError(f'Please select X, Y feild from {self.FieldNames}.')

        SQLStatement = f'''
                          SELECT
                                ST_GeomFromText(printf("POINT (%f %f)", "{XField}", "{YField}")) AS geom, *
                          FROM
                                "{self.Name}"
                        '''

        if Proj is None:
            Proj = 'WGS84' if self.Projection == '' else self.Projection
        else:
            Proj = SpatialReference(Proj).Export()
            
        GMALayer = self.SQLQuery(SQLExpr = SQLStatement, LayerSRS = Proj, 
                                 tranOpts = kwargs)

        return GMALayer

    def _clear_caches_(self):
        '''Clear cache results.'''
        for attr_name, attr_value in self.__class__.__dict__.items():
            if isinstance(attr_value, cached_property):
                if hasattr(self, attr_name):
                    delattr(self, attr_name)

    def _copy_empty_layer_(self, **kwargs):
        '''Copy an empty layer. -> layer'''  
        from .create import CreateLayer
        NewLayer = CreateLayer(Proj = self.SpatRef, GeomType = self.GeomType, **kwargs)
 
        return NewLayer

    @property    
    def _geom_col(self):    
        return self._layer.geom_col
    
    @property    
    def _field_col(self):
        return ','.join(self.FieldNames)

    @property    
    def _fid_col(self):
        return self._layer.fid_col

    @property
    def _dataset_link(self):
        '''DataSet path link.--> str'''
        return self._dataset.linked_path

    @property
    def _first_fid(self):
        return self._layer.first_fid

    def _norm_mlayer_(self, MLayer):
        '''Normalize the MLayer by referencing the self.'''
        
        if isinstance(MLayer, Feature):
            MLayer = MLayer.ToLayer()

        if self.SpatRef != MLayer.SpatRef:
            MLayer = MLayer.Reproject(self.SpatRef)

        return MLayer
        
    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
        ft_count = len(self)

        max_rows = pd.get_option("display.max_rows")
        min_rows = pd.get_option("display.min_rows")
        max_cols = pd.get_option("display.max_columns")

        if ft_count > max_rows:
            
            half_max_epr_len = 5
            
            idx0 = range(half_max_epr_len)
            idx1 = ['...']
            idx2 = range(ft_count-half_max_epr_len, ft_count)

            data0 = (self.GetFeature(i)._iter_field_value_() for i in idx0)
            data1 = [['...'] * len(self.FieldNames)] # * (ft_count - half_max_epr_len * 2)
            data2 = (self.GetFeature(i)._iter_field_value_() for i in idx2)

            df0 = pd.DataFrame(data0, columns = self.FieldNames, index = idx0)
            df1 = pd.DataFrame(data1, columns = self.FieldNames, index = idx1)
            df2 = pd.DataFrame(data2, columns = self.FieldNames, index = idx2)
            
            df = pd.concat([df0, df1, df2])

        else:
            df = self.AttributeTable
        
        fmt = pd.io.formats.format
        formatter = fmt.DataFrameFormatter(df,
                                           bold_rows = True,
                                           max_rows=max_rows,
                                           min_rows=min_rows,
                                           max_cols=max_cols,
                                           show_dimensions = False,
                                           )
        repr_html = fmt.DataFrameRenderer(formatter).to_html(notebook=True)

        repr_df = df.to_html()
        summary = f'<p>{ft_count} %s × {len(self.FieldNames)} %s</p>'
        if self.GeomType:
            summary = summary % ('Geometries', 'Fields')
        else:
            summary = summary % ('Rows', 'Fields')
            
        repr_html = ("<div>\n%s\n%s\n</div>") % (repr_df, summary)

        return repr_html

    @property
    def _source_information(self):
        '''Source information.'''
        MeDict = LoadJson(self._dataset.info)        
        return MeDict
    
    def _to_pandas_(self):
        '''Get layer attribute table to Pandas DataFrame. -> DataFrame'''
        def _read_csv_(PathOrStrIO):
            from ..core.iplib import read_csv
            return read_csv(PathOrStrIO, 
                          keep_default_na = False,
                          usecols = self.FieldNames,
                          encoding = self._encoding,
                          dtype = 'O')
        
        if len(self.FieldNames) == 0:
            return pd.DataFrame(index = range(len(self)), columns = self.FieldNames)

        # 写入属性表信息到内存（二进制）
        Driver = self._dataset.driver.upper()
        VSI = self._dataset_link.lower().startswith('/vsimem/')

        if Driver == 'CSV' and not VSI:
            VirtualCSVPath = self._dataset_link
            AT = _read_csv_(VirtualCSVPath)
        else:
            if Driver == 'CSV':
                VirtualCSVPath = self._dataset_link
            else:
                VirtualCSVPath = _MEMTempPath('.csv')
                ## 将属性表写入虚拟文件
                VectorTranslate(self._dataset, VirtualCSVPath, 
                                skipFailures = True,
                                format = "CSV", layers = [self.Name])

            # 以读取的方式打开虚拟文件
            from .base import VSIFRead, Unlink
            ATIO = VSIFRead(VirtualCSVPath)
            DataBytes = bytes(ATIO).decode(self._encoding, errors = 'replace')
           
            # 使用 Pandas 读取二进制属性表数据
            AT = _read_csv_(io.StringIO(DataBytes))
            Unlink(VirtualCSVPath)

        return AT
    
    def _get_slice_(self, indice, axis = 'row'):
        if axis == 'row':
            first_fid = self._first_fid
            features = self.FeatureCount
            sel_all = [str(i) for i in range(first_fid, features + first_fid)]
        else:
            sel_all = self.FieldNames
            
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
    
    def _get_limit_(self, rowSlice, sel_rows):
        
        if not sel_rows:
            return ''
        step = rowSlice.step
        if step not in [None, 1, -1]:
            return ''
        elif step == -1:
            sel_rows = sorted(sel_rows)
    
        st = int(sel_rows[0])
        if st is None:
            st = self._first_fid
        return f'LIMIT {len(sel_rows)} OFFSET {st - self._first_fid}'
        
    def __getitem__(self, indices):
        '''Sclice[index, columns] Layer. -> Layer'''

        sel_cols, sel_rows = self.FieldNames, []

        if isinstance(indices, (slice, int, list)):
            rowSlice = indices
            sel_rows = self._get_slice_(rowSlice, axis = 'row')
        elif isinstance(indices, tuple):
            rowSlice = indices[0]
            sel_rows = self._get_slice_(rowSlice, axis = 'row')
            if len(indices) > 1:
                sel_cols = self._get_slice_(indices[1], axis = 'col')
           
        if not sel_cols and self.FieldNames:
            raise ValueError('Not filtered to any of the fields!')
            
        where = ''
        if len(sel_rows) != len(self):
            if isinstance(rowSlice, slice):
                where = self._get_limit_(rowSlice, sel_rows)
            if where == '':
                if len(sel_rows) < len(self) / 2:
                    SelRows = ','.join(sel_rows)
                    where = f'''WHERE {self._fid_col} IN ({SelRows})'''
                else:
                    first_fid = self._first_fid
                    features = self.FeatureCount
                    sel_all = np.arange(first_fid, features + first_fid).astype('<U11')
                    un_sel_rows = set(sel_all) - set(sel_rows)
                    UnSelRows = ','.join(un_sel_rows)
                    where = f'''WHERE {self._fid_col} NOT IN ({UnSelRows})'''  

        SelColumns = ',"%s"' * len(sel_cols) % tuple(sel_cols)
        SQLStatement = (f'''SELECT {self._geom_col}{SelColumns} FROM "{self.Name}" '''
                        f'''{where}''')

        GMALayer = self.SQLQuery(SQLExpr = SQLStatement) 
        
        return GMALayer

    def __setitem__(self, indices, value):
        '''Update [index, columns] Layer. -> Layer'''

        sel_cols, sel_rows = self.FieldNames, []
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
        new_fields = set(sel_cols) - set(self.FieldNames)     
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
        
    def __del__(self):  
        if env.WorkSpace.lower() in self._dataset_link.lower():
            self._unlink_()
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

    @property
    def Area(self):
        '''The area of the feature (current coordinate system unit). -> float'''
        return self._geom.area

    @property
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

    @property
    def FID(self):
        '''Feature ID. -> int'''
        return self._feature.fid

    @property
    def Fields(self):
        '''Feature attribute table fields. -> dict'''
        return dict(zip(*self.FieldsInfo.iloc[:,:2].values.T))

    @property
    def FieldsInfo(self):
        '''Feature attribute table fields info. -> DataFrame'''

        ColumnsDT = ['Name', 'Values', 'Type', 'Code',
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
    
    @property
    def GeomPoints(self):
        '''Geometric points. -> list'''
        
        def Get(Geom):

            if Geom.geom_count >= 1:
                Points = [Get(sg) for sg in Geom]
            else:  
                Points = Geom.get_points()
                
            return Points

        return Get(self._geom)

    @property
    def GeomType(self):
        '''Geometry type name. -> str'''
        return dtype.GetGeomTypeName(self._geom.geom_type)

    @property
    def GeometricCenter(self):
        '''Geometric center of the Feature. -> list'''
        GC = list(np.mean(self.Points2D, axis = 0))
        return GC

    @property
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

    @property
    def Length(self):
        '''The length of the feature (current coordinate system unit). -> float'''
        return self._geom.length

    @property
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

    @property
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
            if isinstance(attr_value, property):
                if hasattr(self, attr_name):
                    delattr(self, attr_name)

    def _dec_multi_geom_(self):
        '''Decompose the multi geom to geoms list!'''

        Features = []
        
        values = [self._feature._get_field_value_(fdn, i) 
                  for i, fdn in self._iter_fdn_()]
        f_names = self.FieldNames
        
        for sub_geom in self._geom:
            OGRFeature = BaseFeature(self._feature_defn)
            OGRFeature.set_geom(sub_geom)
            ## 添加字段
            for n, v in zip(f_names, values):
                OGRFeature.set_field(n, v)
            Features.append(Feature(OGRFeature))

        return Features

    @property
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
