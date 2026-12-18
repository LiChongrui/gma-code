# -*- coding: utf-8 -*-

from . import dtype
from .base import (BaseDataSet, BaseFeature, pd, np, io, cached_property, 
                   lru_cache, check, env, LoadJson, tools, get, error)

from .utils import _MEMTempPath, GetResolution, GMAHTMLTable, getSel, getSelFromList
from .spatref import SpatialReference
from . import vrt, sql

def GMAVectorTranslate(Input, Output = None, Format = None, Optional = {}, **kwargs):
    
    from .warp import VectorTranslate

    crsParNames = ['srcSRS', 'dstSRS']
    for crsName in crsParNames:
        if crsName in kwargs:
            crs = kwargs[crsName]
            if crs != None:
                spat = SpatialReference(crs)
                kwargs[crsName] = spat.Export()
    
    if isinstance(Input, Layer):
        thisDS = Input._dataset
        kwargs['layers'] = Input.Name
    else:         
        thisDS = Input

    if isinstance(Output, Layer):
        outDS = Output._dataset
        kwargs['format'] = None
        kwargs['layerCreationOptions'] = None
    else:
        if Format is None:
            Format = env.GeoConfig.get("VeFormat", 'GPKG')
        VeFormat = get.GetVectorFormat(Format)  
        
        if Output is None:
            outDS = _MEMTempPath(VeFormat.Extension)
        else:
            outDS = Output

        kwargs['format'] = VeFormat.Name
        kwargs['layerCreationOptions'] = VeFormat.VLCOptions

    if 'skipFailures' not in kwargs:
        kwargs['skipFailures'] = True
            
    if 'SQLDialect' not in kwargs:
        kwargs['SQLDialect'] = 'SQLite'
         
    if 'geometryType' in kwargs:
        GeomType = kwargs['geometryType']
        GeomType, SDim = dtype.GetTranGeomTypeName(GeomType, True)
        if GeomType == 'Unknown':
            kwargs['geometryType'] = None
        else:
            kwargs['geometryType'] = GeomType   
        if 'dim' not in kwargs:
            kwargs['dim'] = SDim

    if 'makeValid' not in kwargs:
        kwargs['makeValid'] = True
        
    try:
        BaseResult = VectorTranslate(thisDS, outDS, **kwargs)
    except Exception as E:
        raise error.TranslateError(str(E)) from None
        
    if isinstance(BaseResult, int):
        raise error.TranslateError()
 
    ReturnResult = Optional.get('ReturnResult', True)
    if not ReturnResult:
        return
    
    if 'layerName' in kwargs:
        id_or_name = kwargs['layerName']
    elif 'layers' in kwargs:
        id_or_name = kwargs['layers']
    else:
        id_or_name = 0  

    NewLayer = Layer(BaseResult, layer_id_or_name = id_or_name)

    return NewLayer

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
            raise error.GMAError(f'Does not support {GMALayer} to Layer!')

        if 'encoding' in kwargs:
            self._encoding = kwargs['encoding']
        else:
            self._encoding = 'UTF-8'
    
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
            
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        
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

        SplSQL = sql.NormalizeSQL(self, SQLGeomFun = GeomFun, KeepFieldsLayerID = 0)
        SplSQL.set_geom_fun(MDSQL, pars)

        NewLayer = SplSQL.Execute(GeometryType = 'wkbMultiPolygon', tranOpts = kwargs)
        
        return NewLayer

    def CalculateGeometry(self, Area = False, Length = False, GeomType = False, 
                          Circularity = False, NumPoints = False, NumGeometries = False, 
                          EllipsoidArea = False, EllipsoidLength = False,  
                          KeepFields = False, KeepGeom = False, **kwargs):
        '''
        Calculate geometry attribute.

        **Optional
        ----------
        Area = bool or str. Default False.
            Whether to calculate the area of the polygon. GeoGCS: deg2; ProjCS:m2.
            If str, it will be the new name of the output result.
            
        Length = bool or str. Default False.
            Whether to calculate the length of a line. GeoGCS: deg; ProjCS:m. 
            If str, it will be the new name of the output result.
            
        GeomType = bool or str. Default False.
            Whether to get the type of the geometry. If str, it will be the new name of the output result.

        Circularity = bool or str. Default False.
            Whether to computes the Circularity Index from the given Geometry.
            If str, it will be the new name of the output result.

        NumPoints = bool or str. Default False.
            Whether to count the number of inflection points. If str, it will be the new name of the output result.

        NumGeometries = bool or str. Default False.
            Whether to count the number of geometries. If str, it will be the new name of the output result.
        
        EllipsoidArea = bool or str. Default False.
            Whether to calculate the area of the polygon using crs's ellipsoid. Unit: m2.
            If str, it will be the new name of the output result.
            
        EllipsoidLength = bool or str. Default False.
            Whether to calculate the length of a line using crs's ellipsoid. Unit: m. 
            If str, it will be the new name of the output result.
      
        KeepFields = bool or list. Default False.
            Whether to retain attribute table fields. If list, it specifies the field names to be retained.
            
        KeepGeom = bool. Default False.
            Whether to retain geometry field.
            
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.
        '''

        isLine = True if 'line' in self.GeomType.lower() else False
        baseFuns = {'Area': [Area, 'ST_Area', False],  
                    'Length': [Length,'ST_Length' if isLine else 'ST_Perimeter', False], 
                    'GeomType': [GeomType, 'ST_GeometryType', False], 
                    'Circularity': [Circularity, 'Circularity', False], 
                    'NumPoints': [NumPoints, 'ST_NPoints', False], 
                    'NumGeometries': [NumGeometries, 'ST_NumGeometries', False], 
                    'EllipsoidArea': [EllipsoidArea, 'ST_Area', True], 
                    'EllipsoidLength': [EllipsoidLength, 'ST_Length' if isLine else 'ST_Perimeter', True], 
                    }

        SplSQL = sql.SimpleSQL(self, KeepFields = KeepFields, KeepGeom = KeepGeom)

        for name, (SetPar, SQLFun, HavePar) in baseFuns.items():
            if SetPar:
                OutName = name if SetPar == True else str(SetPar)
                SqlPar = 'TRUE' if HavePar and eval(name) else None
                SplSQL.add_geom_fun(SQLFun, SQLPars = SqlPar, NewName = OutName)   

        NewLayer = SplSQL.Execute(tranOpts = kwargs)    
        return NewLayer
    
    def CalculateSummaryStatistics(self, Statistics, Case = None, Where = None, **kwargs):
        '''
        Calculates summary statistics for fields in a table.

        Parameters
        ----------
        Statistics: dict, list or str.
            Conduct statistical analysis on selected fields according to the predefined statistical methods.
        
            Format 1: Statistics = {Method: [Field0, Field1, ...]}
                
                All fields will undergo Method(Field) and will be stored in Field_Method field.

                Example: Statistics = {'sum': ['field0', 'field1']}

            Format 2: Statistics = {Method: {Field0: NewName0, Field1: NewName1, ...}}
            
                All fields will undergo Method(Field) and will be stored in NewName field.

                Example: Statistics = {'sum': {'field0': 'NewName0sum', 'field1': 'NewName1sum'}}

            Format 3: Statistics = 'Field0 + Field1 AS sum_result'
            
                Calculate the sum of Field0 and Field1 as "sum_result".

            If it is a list, it must be a list of str in the format 3.
                
            Including statistics types: 'min', 'max', 'sum', 'avg', 'count', 'total', ... 
            For more, see SQLite grammar.
  
        **Optional
        ----------
        Case = str, list or None. Default None.
            The field or fields in the input that will be used to calculate statistics
            separately for each unique attribute value (or combination of attribute values
            when multiple fields are specified).
            
        Where = str or None. Default None.
            The SQL query string expressions to evaluate. For example:
                Where = 'ROWID = 1 OR Name IN ("GMA", "Layer")'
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
        if Case is not None:
            errors = [c for c in tools.keep_iterable(Case) if c not in self.FieldNames]
            if errors:
                raise error.FieldError(errors = errors) from None

        SplSQL = sql.SimpleSQL(self, GroupBy = Case, KeepFields = Case, KeepGeom = False) 
        SplSQL.add_stats_fun(Statistics)
        if Where:
            SplSQL.set_where(Where)

        NewLayer = SplSQL.Execute(tranOpts = kwargs)    
        
        return NewLayer
    
    def CastSDim(self, SDim = 'XY', Z = None, M = None, **kwargs):
        '''
        Casting space dimension of Layer.

        **Optional
        ----------
        SDim = str. Default 'XY'.
            Space dimensions. Can be 'XY', 'XYZ', 'XYM' or 'XYZM'.
            
        Z = float or None. Default None.
            Z value. Only valid when SDIM is in 'XYZ', 'ZYZM' and layer SDIM is 'XY'.

        M = float or None. Default None.
            M value. Only valid when SDIM is in 'XYM', 'ZYZM' and layer SDIM is 'XY'.
            
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        SDim = str(SDim).upper()
        if SDim == 'XY':
            GeomFunPars = None
        elif SDim == 'XYM':
            GeomFunPars = None if M is None else check.ValueType(M, 'real')
        elif SDim == 'XYZ':
            GeomFunPars = None if Z is None else check.ValueType(Z, 'real')
        elif SDim == 'XYZM':
            if Z == M == None:
                GeomFunPars = None
            else:
                GeomFunPars = [0 if M is None else check.ValueType(Z, 'real'), 
                               0 if M is None else check.ValueType(M, 'real')]   
        else:
            raise error.MethodError(errors = SDim, 
                                    allSels = ['XY', 'XYM', 'XYZ', 'XYZM'])

        kwargs['dim'] = SDim
        SqlSQL = sql.SimpleSQL(self, SQLGeomFun = f'CastTo{SDim}', SQLGeomFunPars = GeomFunPars)
        NewLayer = SqlSQL.Execute(GeometryType = self.GeomType, tranOpts = kwargs)   

        return NewLayer

    def Centroid(self, **kwargs):
        '''
        The points representing the centroid of each geometry.

        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.
            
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
            
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to io.CreateLayer.

        Returns
        ----------
        Type: Layer.

        '''
        MLayer = self._norm_mlayer_(MLayer, CopyToVSI = True) 
        Ext = MLayer.Extent()

        if len(Ext) > 0:
            SpFilter = Ext.GetFeature()
            self._layer.set_spatial_filter(SpFilter._geom)
        
        NewLayer = self._copy_empty_layer_(**kwargs)
        opt = env.VectorOverlayOptions.copy()
        self._layer.clip(MLayer._layer, NewLayer._layer,
                         options = opt, 
                         callback = env.CallBack)
        
        self._layer.set_spatial_filter(None)
        
        return NewLayer

    def ClosestPoint(self, MLayer, **kwargs):
        '''
        Calculate the closest point on layer to layer2.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!
            
        **Optional
        ----------
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        MLayer = self._norm_mlayer_(MLayer)
        NorSQL = sql.NormalizeSQL(self, MLayer, SQLGeomFun = 'ST_ClosestPoint')
        NewLayer = NorSQL.Execute(GeometryType = 'wkbMultiPoint', tranOpts = kwargs)
 
        return NewLayer

    def Collect(self, UseField = None, KeepFields = True, **kwargs):
        '''
        Collect features based on field values.

        **Optional
        ----------
        UseField = str, list or None. Default None.
            The field name(s) used to merge Features! If it's None, then dissolve all features.

        KeepFields = bool or list. Default False.
            Whether to retain attribute table fields. If list, it specifies the field names to be retained.
        
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        if UseField is None:
            Group = None
        else:
            UseField = tools.keep_iterable(UseField)
            for fn in UseField:
                if fn not in self.FieldNames:
                    raise ValueError(f'{fn} is not attribute table field names.')
            Group = UseField
        
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_Collect', KeepFields = KeepFields, GroupBy = Group)
        GeomType, kwargs['dim'] = dtype.GetTranMultiGeomTypeName(self.GeomType, True)
        NewLayer = SplSQL.Execute(GeometryType = GeomType, tranOpts = kwargs)
        
        return NewLayer

    def ConcaveHull(self, **kwargs):
        '''
        The concave hull of a geometry is the smallest concave Polygon containing
        all the points in each geometry.
        
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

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
        
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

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
            
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        
        Name = self.Name if Name is None else str(Name)
  
        vrt_ds = vrt.VRTDataSource()
        vrt_ds.add_layer(self, NewName = Name)
        NewLayer = vrt_ds.open_vrt(**kwargs)
  
        return NewLayer

    def DelaunayTriangulation(self, Tolerance = 0, **kwargs):
        '''
        Return a Delaunay triangulation of the vertices of the geometry.

        **Optional
        ----------
        Tolerance = float. Default 0.0.
            Snapping tolerance to use for improved robustness.
 
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''

        Tolerance = check.ValueType(Tolerance, 'ureal')

        NorSQL = sql.NormalizeSQL(self, SQLGeomFun = 'ST_Collect')
        NorSQL.set_geom_fun('ST_DelaunayTriangulation', Tolerance)
        kwargs['explodeCollections'] = True
        NewLayer = NorSQL.Execute(GeometryType = 'wkbMultiPolygon', tranOpts = kwargs)

        return NewLayer

    def Dissolve(self, UseField = None, KeepFields = True, **kwargs):
        '''
        Dissolve features based on field values.

        **Optional
        ----------
        UseField = str, list or None. Default None.
            The field name(s) used to dissolve Features! If it's None, then dissolve all features.

        KeepFields = bool or list. Default False.
            Whether to retain attribute table fields. If list, it specifies the field names to be retained.
 
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        
        if UseField is None:
            Group = None
        else:
            UseField = tools.keep_iterable(UseField)
            for fn in UseField:
                if fn not in self.FieldNames:
                    raise error.FieldError(errors = fn, allSels = self.FieldNames)
            Group = UseField
        
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_Union', KeepFields = KeepFields, GroupBy = Group)
        GeomType, kwargs['dim'] = dtype.GetTranMultiGeomTypeName(self.GeomType, True)
        NewLayer = SplSQL.Execute(GeometryType = GeomType, tranOpts = kwargs)
        
        return NewLayer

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
        
        if not self._geom_col or not MLayer._geom_col:
            raise error.GeomError()
 
        if DMethod is None:
            UseEllipsoid = check.ValueType(UseEllipsoid, 'bool')
            sqlMethod = 'ST_Distance'
            sqlPars = [f'a1.{self._geom_col}', f'a2.{MLayer._geom_col}', 
                       'True' if self.SpatRef.Type == 'Geographic' else '']

        elif DMethod in ['Hausdorff', 'Frechet']:

            DensifyFract = check.ValueType(DensifyFract, 'ureal')
            if not (0 < DensifyFract < 1):
                raise ValueError('DensifyFract must be between 0 and 1.')

            sqlMethod = f'ST_{DMethod}Distance'
            sqlPars = [f'a1.{self._geom_col}', f'a2.{MLayer._geom_col}', DensifyFract]

        else:
            raise error.MethodError(errors = DMethod, allSels = ['Hausdorff', 'Frechet'])
            
        Len1 = len(str(self.FeatureCount))
        Len2 = len(str(MLayer.FeatureCount))
        
        DM = f'{sqlMethod}({tools.concat_items(sqlPars, ", ")}) AS Dis'
        
        SQLStatement = f'''
                        SELECT {DM},
                            printf("L1Geom%0{Len1}d", a1.{self._fid_col}) AS A1,
                            printf("L2Geom%0{Len2}d", a2.{MLayer._fid_col}) AS A2
                        FROM
                            "layer1" AS a1, "layer2" AS a2
                        '''
        vrt_file = vrt.build_vrt_ds(self, MLayer)
        GMALayer = vrt.execute_sql(vrt_file, SQLStatement, tranOpts = dict(Format = 'CSV'))
        
        Out = pd.pivot_table(GMALayer.ToDataFrame(), values = 'Dis', index = 'A1', columns = 'A2')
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
   
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        SQLGeomFun = 'ST_Union' if Union else None
        NorSQL = sql.NormalizeSQL(self, SQLGeomFun = SQLGeomFun, KeepFieldsLayerID=[0])  
        NorSQL.set_geom_fun('ST_Envelope')
        NewLayer = NorSQL.Execute(GeometryType = 'wkbMultiPolygon', tranOpts = kwargs)
        
        return NewLayer

    def Erase(self, MLayer, **kwargs):
        '''
        Remove areas that are covered by the method layer.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!
              
        **kwargs:
            Other parameters passed to io.CreateLayer.

        Returns
        ----------
        Type: Layer.

        '''
          
        MLayer = self._norm_mlayer_(MLayer, CopyToVSI = True)

        NewLayer = self._copy_empty_layer_(**kwargs)
        opt = env.VectorOverlayOptions.copy()
        self._layer.erase(MLayer._layer, NewLayer._layer,
                          options = opt,
                          callback = env.CallBack)

        return NewLayer

    def Explode(self, **kwargs):
        '''
        Separate a selected multipart feature into its individual.
        
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        kwargs['explodeCollections'] = True
        GMALayer = GMAVectorTranslate(self, **kwargs)
        
        return GMALayer

    def Extent(self, **kwargs):
        '''
        The extent of a geometry is the bounding rectangle.
        
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'Extent', KeepFields = False)
        NewLayer = SplSQL.Execute(GeometryType = 'wkbPolygon', tranOpts = kwargs)

        return NewLayer

    def ExteriorRing(self, **kwargs):
        '''
        Returns a of LinearRings representing the outer boundary of each polygon.
        
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_ExteriorRing', KeepFields = False)
        NewLayer = SplSQL.Execute(GeometryType = 'wkbMultiLineString', tranOpts = kwargs)
        
        return NewLayer

    def InteriorRing(self, N = 1, **kwargs):
        '''
        Returns a of LinearRings representing the inner boundary of each polygon.
        
        **Optional
        ----------
        N = int. Default 1.
            Extracted inner ring index (starting from 1).
            
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''

        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_InteriorRingN', SQLGeomFunPars = N, 
                               KeepFields = False)
        SplSQL.set_where_fun('ST_NumInteriorRing', Const = f'>={N}')
        NewLayer = SplSQL.Execute(GeometryType = 'wkbMultiLineString', tranOpts = kwargs)
        
        return NewLayer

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
        ColumnsDT = ['Name', 'Type', 'Precision', 'Width']
        FInfo = pd.DataFrame(columns = ColumnsDT, dtype = 'object')

        for i, d in enumerate(self._layer.feature_defn.__iter_field_info__()):
            FInfo.loc[i, ColumnsDT] = list(d.keys()) + list(d.values())[0]

        return FInfo

    def FixGeometry(self, **kwargs):
        '''
        Fix invalid geometric features in Layer.
        
        Returns
        ----------
        Type: Layer.

        '''
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_MakeValid')
        NewLayer = SplSQL.Execute(GeometryType = self.GeomType, tranOpts = kwargs)
        
        return NewLayer

    def GenGrid(self, GridType = 'Square', Size = 1, **kwargs):
        '''
        Gen a grid of cells (having the edge length of size) precisely covering the
        input Layer.

        **Optional
        ----------
        GridType = str. Default 'Square'.
            Grid type.Can be 'Square', 'Triangular', 'Hexagonal'.
            
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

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
            raise error.MethodError(errors = GridType, allSels = ['Square', 'Triangular', 'Hexagonal'])

        NorSQL = sql.NormalizeSQL(self, SQLGeomFun = 'ST_Union')
        NorSQL.set_geom_fun(MDSQL, Size)
        
        kwargs['explodeCollections'] = True
        NewLayer = NorSQL.Execute(GeometryType = 'wkbMultiPolygon', tranOpts = kwargs)

        return NewLayer
    
    def GeomToStr(self, WKT = True, Gml = False, Kml = False, GeoJSON = False,
                  EWKB = False, EWKT = False, SVG = False, **kwargs):
        '''
        Converts geometry to string.
        
        **Optional
        ----------
        WKT = bool. Default True.
            Whether to convert to WTK string.
        
        Gml = bool. Default False.
            Whether to convert to Gml string.
        
        Kml = bool. Default False.
            Whether to convert to Kml string.
            
        GeoJSON = bool. Default False.
            Whether to convert to GeoJSON string.
            
        EWKB = bool. Default False.
            Whether to convert to EWKB string.
            
        EWKT = bool. Default False.
            Whether to convert to EWKT string.
            
        SVG = bool. Default False.
            Whether to convert to SVG string.
            
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.
        '''
        
        SplSQL = sql.SimpleSQL(self, KeepFields = False)
        if WKT:
            SplSQL.add_geom_fun('AsText', NewName = 'WKT')
        if Gml:
            SplSQL.add_geom_fun('AsGml', NewName = 'Gml')
        if Kml:
            SplSQL.add_geom_fun('AsKml', NewName = 'Kml')
        if GeoJSON:
            SplSQL.add_geom_fun('AsGeoJSON', NewName = 'GeoJSON')
        if EWKB:
            SplSQL.add_geom_fun('AsEWKB', NewName = 'EWKB')
        if EWKT:
            SplSQL.add_geom_fun('AsEWKT', NewName = 'EWKT')
        if SVG:
            SplSQL.add_geom_fun('AsSVG', NewName = 'SVG')
        
        NewLayer = SplSQL.Execute(tranOpts = kwargs)
        
        return NewLayer

    @lru_cache
    def GeomSelfTest(self):
        '''
        Geometry self-test. Include: Empty, Simple, Valid, 3D, Measured, Valid Reason,
        Polygon Clockwise Rule(Counter-Clockwise Rule).

        Returns
        ----------
        Type: Layer.
            In this context, 0 indicates False, 1 indicates True, -1 indicates that the 
            input geometry object is not of the required type.

        '''
        SplSQL = sql.SimpleSQL(self, KeepFields = False)
        
        SplSQL.add_geom_fun('ST_IsEmpty', NewName = 'IsEmpty')
        SplSQL.add_geom_fun('ST_IsSimple', NewName = 'IsSimple')
        SplSQL.add_geom_fun('ST_IsValid', NewName = 'IsValid')
        SplSQL.add_geom_fun('ST_IsValid', NewName = 'IsValid')
        SplSQL.add_geom_fun('ST_IsValidReason', NewName = 'IsValidReason')
        SplSQL.add_geom_fun('ST_IsRing', NewName = 'IsRing')
        SplSQL.add_geom_fun('ST_Is3D', NewName = 'Is3D')
        SplSQL.add_geom_fun('ST_IsMeasured', NewName = 'IsMeasured')
        SplSQL.add_geom_fun('ST_IsPolygonCW', NewName = 'IsPolygonCW')
        SplSQL.add_geom_fun('ST_IsPolygonCCW', NewName = 'IsPolygonCCW')

        NewLayer = SplSQL.Execute(tranOpts = dict(Format = 'CSV'))

        # try:
        #     pd.set_option('future.no_silent_downcasting', True)
        # except:
        #     pass
        
        # GeomTestRe = NewLayer.ToDataFrame().astype('O')
        # GeomTestRe = GeomTestRe.replace([-1, 0, 1], [False, False, True])

        return NewLayer
    
    @property
    def GeomType(self):
        '''Geometry type. -> str'''
        GeomType = dtype.GetGeomTypeName(self._layer.geom_type)

        return GeomType

    def GetFeature(self, RowNum = 0):
        '''
        Get a feature.

        **Optional
        ----------
        RowNum = int. Default 0.
            Number ID of Feature. Default first.

        Returns
        ----------
        Type: Feature.

        '''
        return self._get_row_(RowNum)

    def Identity(self, MLayer, MPrefix = 'L1_', **kwargs):
        '''
        Identify the features of this layer with the ones from the identity layer.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!

        **Optional
        ----------
        MPrefix = str. Default 'L1_'.
            Set a prefix for the field names that will be created from the
            fields of the method layer.
  
        **kwargs:
            Other parameters passed to io.CreateLayer.

        Returns
        ----------
        Type: Layer.

        '''

        MLayer = self._norm_mlayer_(MLayer, CopyToVSI = True)   
        NewLayer = self._copy_empty_layer_(**kwargs)


        opt = env.VectorOverlayOptions.copy()
        if MPrefix:
            opt.append(f'METHOD_PREFIX={MPrefix}')

        self._layer.identity(MLayer._layer, NewLayer._layer,
                             options = opt, 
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

    def Intersection(self, MLayer, MPrefix = 'L1_', **kwargs):
        '''
        Intersection of two layers.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!

        **Optional
        ----------
        MPrefix = str. Default 'L1_'.
            Set a prefix for the field names that will be created from the
            fields of the method layer.

        **kwargs:
            Other parameters passed to io.CreateLayer.

        Returns
        ----------
        Type: Layer.

        '''
        MLayer = self._norm_mlayer_(MLayer, CopyToVSI = True)
        
        Ext = MLayer.Extent()
          
        if len(Ext) > 0:
            SpFilter = Ext.GetFeature()
            self._layer.set_spatial_filter(SpFilter._geom)
        
        NewLayer = self._copy_empty_layer_(**kwargs)

        opt = env.VectorOverlayOptions.copy()
        if MPrefix:
            opt.append(f'METHOD_PREFIX={MPrefix}')
            # 'INPUT_PREFIX=ttt_',

        self._layer.intersection(MLayer._layer, NewLayer._layer,
                                 options = opt, 
                                 callback = env.CallBack)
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
            
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
            
        vrt_file = vrt.build_vrt_ds(self, RLayer)

        if LeftOn is None and RightOn is None:
            On = f'"layer1".{self._fid_col} = "layer2".{RLayer._fid_col}'
        else:
            if LeftOn is None and RightOn is not None:
                LeftOn = RightOn
            elif LeftOn is not None and RightOn is None:
                RightOn = LeftOn
                
            RightOn = tools.keep_iterable(RightOn)
            LeftOn = tools.keep_iterable(LeftOn)
            
            On = ' and '.join([f'"layer1".{lf} = "layer2".{rg}'
                               for lf, rg in zip(LeftOn, RightOn)])
        
        ############# 输出字段
        LeftFields = ','.join([f'"layer1".{lg}' for lg in self.FieldNames])
        RightFields = ','.join([f'"layer2".{rg} AS {Suffixes}{rg}'
                                for rg in RLayer.FieldNames])
        LeftGeom = f'"layer1".{self._geom_col}' if self._geom_col else ''

        SelectAll = tools.concat_items([LeftGeom, LeftFields, RightFields], ',')
        ############# 输出字段
        
        SQLStatement = f'''SELECT {SelectAll} FROM "layer1" JOIN "layer2" ON {On}'''
        GeomType, kwargs['dim'] = dtype.GetTranGeomTypeName(self.GeomType, True)

        NewLayer = vrt.execute_sql(vrt_file, SQLStatement, tranOpts = kwargs, 
                                   GeometryType = GeomType)

        return NewLayer

    def Merge(self, *MLayers, **kwargs):
        '''
        Merge all layers.

        Parameters
        ----------
        *MLayers: Layer or list of Layer.
            Other GMA Layers!
            
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        
        MLayers = [self._norm_mlayer_(mly) for mly in MLayers]

        vrt_ds = vrt.VRTDataSource()
        vrt_ds.union_layer(self, *MLayers)
        
        NewLayer = vrt_ds.open_vrt(**kwargs)
        
        return NewLayer

    @property
    def Metadata(self):
        '''Layer metadata. -> dict'''
        MeDict = self._source_information

        return MeDict.get('metadata', {})
    
    def MinBoundingCircle(self, **kwargs):
        '''
        Constructs the Minimum Bounding Circle for a generic geometry.
        
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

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
        
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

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
        
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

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
        
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_Multi')
        GeomType, kwargs['dim'] = dtype.GetTranMultiGeomTypeName(self.GeomType, True)
        NewLayer = SplSQL.Execute(GeometryType = GeomType, tranOpts = kwargs)

        return NewLayer

    @property
    def Name(self):
        '''Layer name. -> str'''
        return self._layer.name
    
    def OrderBy(self, Field, Direction = 'ASC', **kwargs):
        '''
        Sort by field.

        Parameters
        ----------
        Field: str or list.
            Fields or list of fields to be sorted.

        **Optional
        ----------
        Direction = str. Default 'ASC'.
            Sort order, which can be ascending('ASC') or descending('DESC').

        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.  

        Returns
        ----------
        Type: Layer.

        '''
        
        Fields = tools.keep_iterable(Field)
        allFields = self.FieldNames
        errorF = [f for f in Fields if f not in allFields]
        if errorF:
            raise error.FieldError(errors = errorF, allSels = allFields)

        Directions = tools.resize_items(Direction, len(Fields))
        errorD = [d for d in Directions if d not in ['ASC', 'DESC']]
        if errorD:
            raise error.MethodError(errors = errorD, allSels = ['ASC', 'DESC']) 
        
        order = [f'{f} {d}' for f, d in zip(Fields, Directions)]
        SQLExpr = f'SELECT * FROM {self.Name} ORDER BY {", ".join(order)}'
        NewLayer = self.SQLQuery(SQLExpr, tranOpts = kwargs)
        
        return NewLayer

    def PointOnSurface(self, **kwargs):
        '''
        Computes a point guaranteed to lie in a polygon, or on a geometry.
        
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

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

        MapF = plot.MapFrame()#BaseMapProj = self.SpatRef)
        kwargs['OnlyForPreview'] = True
        PL = MapF.AddLayer(self, **kwargs)

        return PL

    @property
    def Projection(self):
        '''Feature projection. -> str'''
        return self.SpatRef.Export()
    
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
            
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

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
            NewLayer = vrt_ds.open_vrt(**kwargs)
            
            return NewLayer
    
    def Rotate(self, Angle = 90, **kwargs):
        '''
        Rotate an angle of the layer.

        Parameters
        ----------
        Angle = float. Default 90.
            Rotation angle (In Degrees) with the point [0, 0] as the origin.
            
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''

        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'RotateCoords', SQLGeomFunPars = Angle)
        NewLayer = SplSQL.Execute(GeometryType = self.GeomType, tranOpts = kwargs)
        
        return NewLayer
    
    def Sanitize(self, **kwargs):
        '''
        Sanitize geometry. Including removing duplicate points and ensuring closed rings.
        
        **Optional
        ----------
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'SanitizeGeometry') 
        NewLayer = SplSQL.Execute(GeometryType = self.GeomType, tranOpts = kwargs)
        
        return NewLayer

    def SaveAs(self, Output, Format = 'ESRI Shapefile', LayerName = None, Mode = None, 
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
            Output file format. For other formats, see gft.VectorSummary().CreatableFormats.
            
        LayerName = str or None. Default None.
            Output layer name. Default(None) is the self name.
            
        Mode = str or None. Default None.
            Access mode. Default(None) is 'creation'. Other supported mode include:

            'update', 'append', 'upsert' and 'overwrite'.
            
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        '''

        ## 新图层名
        kwargs['layerName'] = LayerName
        ## 保存模式
        kwargs['accessMode'] = Mode  

        GMAVectorTranslate(self, Output, Format, Optional = {'ReturnResult': False}, **kwargs)
        
    def Scale(self, Factor = 1, **kwargs):
        '''
        Select the intersecting features.

        **Optional
        ----------
        Factor = float or list. Default 1.
            X, Y scale factors. If a single value is provided, it is assumed that X = Y.
  
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        
        Factor = tools.resize_items(Factor, 2)
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ScaleCoords', SQLGeomFunPars = Factor)
        NewLayer = SplSQL.Execute(GeometryType = self.GeomType, tranOpts = kwargs)
        
        return NewLayer

    def Shift(self, Distance = 1, **kwargs):
        '''
        Shilf a distance of the layer.
        
        **Optional
        ----------
        Distance = float or list. Default 1.
            X, Y shift distance. If a single value is provided, it is assumed that X = Y.
    
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.
        
        Returns
        ----------
        Type: Layer.

        '''
        
        Distance = tools.resize_items(Distance, 2)
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ShiftCoords', SQLGeomFunPars = Distance)
        NewLayer = SplSQL.Execute(GeometryType = self.GeomType, tranOpts = kwargs)
        
        return NewLayer
    
    def SelectOverlay(self, MLayer, Method = 'Intersects', **kwargs):
        '''
        Select features that conform to the overlay rule.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!
 
        **Optional
        ----------
        Method = str. Default 'Intersects'.
            Overlay method. Supported methods include: 'Intersects', 'Disjoint', 'Within', 'Equals', 'Touches'.

        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        
        MLayer = self._norm_mlayer_(MLayer)        

        NorSQL = sql.NormalizeSQL(self, MLayer, KeepFieldsLayerID = 0)
        NorSQL.set_where_fun(SLQWhereFun = f'ST_{Method}')
        NorSQL.geom = f'a1.{self._geom_col}'

        NewLayer = NorSQL.Execute(tranOpts = kwargs)
        
        return NewLayer

    def SelectWhere(self, Expr, KeepFields = True, **kwargs):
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
            
        **Optional
        ----------     
        KeepFields = bool or list. Default False.
            Whether to retain attribute table fields. If list, it specifies the field names to be retained.
         
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        SplSQL = sql.SimpleSQL(self, KeepFields = KeepFields, KeepGeom = True)
        SplSQL.set_where(Expr)
        NewLayer = SplSQL.Execute(GeometryType = self.GeomType, tranOpts = kwargs)
        
        return NewLayer

    def Simplify(self, Tolerance = 0, PreserveTopology = False, **kwargs):
        '''
        Simplify geometries in the Layer.

        **Optional
        ----------
        Tolerance = float. Default 0.0.
            Tolerance allowed when simplifying geometric features.

        PreserveTopology = bool. Default False.
            Simplify the geometry while preserving topology.
              
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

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
        NewLayer = SplSQL.Execute(GeometryType = self.GeomType, tranOpts = kwargs)
        
        return NewLayer

    def Single(self, **kwargs):
        '''
        Make multi part geometry into their single counterpart.
        
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'CastToSingle')
        NewLayer = SplSQL.Execute(GeometryType = self.GeomType, tranOpts = kwargs)
        
        return NewLayer
    
    def SharedPaths(self, MLayer, **kwargs):
        '''
        Calculate the shared paths between two layers.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!
            
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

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
        
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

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
   
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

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

        NewLayer = SelSQL.Execute(GeometryType = self.GeomType, tranOpts = kwargs)

        return NewLayer

    @property
    def SpatRef(self):
        '''Spatial Reference. -> SpatialReference'''
        return SpatialReference(self._layer.spat_ref)
    
    def SQLQuery(self, SQLExpr, tranOpts = {}, **kwargs):
        '''
        Query the data with a full SpatiaLite SQL expression.

        Parameters
        ----------
        SQLExpr: str.
            The query string to evaluate.
            
        **Optional
        ----------
        tranOpts = dict. Default {}.
            Vector translate options. For more, see GMAVectorTranslate.
      
        **kwargs:
            Other parameters passed to algos.dataio.vrt.VRTDataSource.add_layer.

        Returns
        ----------
        Type: Layer.

        '''
        vrt_ds = vrt.VRTDataSource()
        vrt_ds.add_layer(self, SrcSQL = SQLExpr, **kwargs)
        NewLayer = vrt_ds.open_vrt(**tranOpts)
        
        return NewLayer
    
    def SymDifference(self, MLayer, MPrefix = 'L1_', **kwargs):
        '''
        Symmetrical difference of two layers.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!

        **Optional
        ----------
        MPrefix = str. Default 'L1_'.
            Set a prefix for the field names that will be created from the
            fields of the method layer.
            
        **kwargs:
            Other parameters passed to io.CreateLayer.

        Returns
        ----------
        Type: Layer.

        '''

        MLayer = self._norm_mlayer_(MLayer)
        NewLayer = self._copy_empty_layer_(**kwargs)

        opt = env.VectorOverlayOptions.copy()
        if MPrefix:
            opt.append(f'METHOD_PREFIX={MPrefix}')
 
        self._layer.sym_difference(MLayer._layer, NewLayer._layer,
                                   options = opt,
                                   callback = env.CallBack)

        return NewLayer
    
    # @cached_property
    # def tm(self):
        
    #     return TableMath(self)

    def ToDataFrame(self, WKTGeomStr = False):
        '''
        Read vector information into a pandas DataFrame.

        **Optional
        ----------
        WKTGeomStr = bool. Default False.
            Whether to export the geometry in WKT format!

        Returns
        ----------
        Type: DataFrame.

        '''
        def _read_csv_(PathOrStrIO, **kwargs):
            kwargs['engine'] = 'c'
            kwargs['low_memory'] = False
            kwargs['keep_default_na'] = False
            return pd.read_csv(PathOrStrIO, **kwargs)
        
        if len(self.FieldNames) == 0:
            return pd.DataFrame(index = range(len(self)), columns = self.FieldNames)

        # 写入属性表信息到内存（二进制）
        Driver = self._dataset.driver.upper()
        VSI = self._dataset_link.lower().startswith('/vsimem/')

        if Driver == 'CSV' and not VSI:
            VirtualCSVPath = self._dataset_link
            ResultDataFrame = _read_csv_(VirtualCSVPath)
        else:
            if Driver == 'CSV':
                VirtualCSVPath = self._dataset_link
            else:
                VirtualCSVPath = _MEMTempPath('.csv')
                ## 将属性表写入虚拟文件
                from ..format.get import GetVectorFormat
                VeFormat = GetVectorFormat('CSV')
                if WKTGeomStr == True:
                    VeFormat.SetCreationOptions(GEOMETRY = 'AS_WKT')
                else:
                    VeFormat.CreationOptions.pop('GEOMETRY', None)
                self.SaveAs(VirtualCSVPath, Format = VeFormat)
                
            # 以读取的方式打开虚拟文件
            from .base import VSIFRead, Unlink
            ATIO = VSIFRead(VirtualCSVPath)
            DataBytes = bytes(ATIO).decode(self._encoding, errors = 'replace')
           
            # 使用 Pandas 读取二进制属性表数据
            ResultDataFrame = _read_csv_(io.StringIO(DataBytes))
            if Driver != 'CSV':
                Unlink(VirtualCSVPath)
                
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
            
        **kwargs:
            Other parameters passed to algos.dataio.utils.CreateRasterEx. 
            
        Returns
        ----------
        Type: DataSet.

        '''
        from .rads import DataSet

        ResolutionX, ResolutionY = GetResolution(Resolution)

        # 1 计算 X, Y 分辨率，并配置仿射变换
        if Boundary is None:
            XMin, YMin, XMax, YMax = self.Boundary
        else:
            XMin, YMin, XMax, YMax = check.INITBoundary(Boundary)

        if env.PixOffset == 1:
            HRX = ResolutionX * 0.5
            HRY = ResolutionY * 0.5
        else:
            HRX = HRY = 0

        XMin, YMin, XMax, YMax = XMin - HRX, YMin + HRY, XMax - HRX, YMax + HRY
        
        if ResolutionX > (XMax - XMin) or ResolutionY > (YMax - YMin):
            raise error.GMAError(r'Result is empty!')

        GeoTransform = (XMin, ResolutionX, 0, YMax, 0, -ResolutionY)

        XLON = int(np.ceil((XMax - XMin) / ResolutionX))
        YLAT = int(np.ceil((YMax - YMin) / ResolutionY))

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
        NewBaseDataSet.set_geo_transform(GeoTransform)
        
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
                
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        kwargs['geometryType'], kwargs['dim'] = dtype.GetTranGeomTypeName(NewGeomType, True)
        GMALayer = GMAVectorTranslate(self, **kwargs)
        return GMALayer

    def Union(self, MLayer, MPrefix = 'L1_', **kwargs):
        '''
        Union of two layers.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!

        **Optional
        ----------
        MPrefix = str. Default 'L1_'.
            Set a prefix for the field names that will be created from the
            fields of the method layer.

        **kwargs:
            Other parameters passed to io.CreateLayer.
    
        Returns
        ----------
        Type: Layer.

        '''
        MLayer = self._norm_mlayer_(MLayer, CopyToVSI = True)

        NewLayer = self._copy_empty_layer_(**kwargs)

        opt = env.VectorOverlayOptions.copy()
        if MPrefix:
            opt.append(f'METHOD_PREFIX={MPrefix}')

        self._layer.union(MLayer._layer, NewLayer._layer,
                          options = opt,
                          callback = env.CallBack)

        return NewLayer

    def Update(self, MLayer, **kwargs):
        '''
        Update this layer with features from the update layer.

        Parameters
        ----------
        MLayer: Layer.
            Another GMA Layer!
            
        **Optional
        ----------
        **kwargs:
            Other parameters passed to io.CreateLayer.    

        Returns
        ----------
        Type: Layer.

        '''
        MLayer = self._norm_mlayer_(MLayer, CopyToVSI = True)
        NewLayer = self._copy_empty_layer_(**kwargs)

        opt = env.VectorOverlayOptions.copy()

        self._layer.update(MLayer._layer, NewLayer._layer,
                           options = opt,
                           callback = env.CallBack)

        return NewLayer

    def VerticesToPoints(self, **kwargs):
        '''
        Creates points generated from specified vertices or locations.
        
        **Optional
        ----------
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate. 

        Returns
        ----------
        Type: Layer.

        '''
        SplSQL = sql.SimpleSQL(self, SQLGeomFun = 'ST_DissolvePoints')
        NewLayer = SplSQL.Execute(GeometryType = 'wkbMultiPoint', tranOpts = kwargs)
        
        return NewLayer

    def VoronojDiagram(self, ExtraFrameSize = 5, EdgesOnly = False, **kwargs):
        '''
        Return a geometric object representing the Voronoj Diagram corresponding
        to the input Geometry.

        **Optional
        ----------
        ExtraFrameSize = float. Default 5(%).
            Allows to arbitrarily set the percent extension of the bounding frame.
            
        EdgesOnly = bool. Default False.
            The returned geometry type. Default(False) MultiPolygon, else MultiLinestring.

        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        ExtraFrameSize = check.ValueType(ExtraFrameSize, 'real')
        EdgesOnly = check.ValueType(EdgesOnly, 'bool')

        NorSQL = sql.NormalizeSQL(self, SQLGeomFun = 'ST_Collect')
        NorSQL.set_geom_fun('ST_VoronojDiagram', [EdgesOnly, ExtraFrameSize])
        kwargs['explodeCollections'] = True
        GT = 'wkbMultiLineString' if EdgesOnly else 'wkbMultiPolygon'
        NewLayer = NorSQL.Execute(GeometryType = GT, tranOpts = kwargs)

        return NewLayer

    def XYTableToPoint(self, XField, YField, Proj = 'WGS84', **kwargs):
        '''
        Creates a point Layer based on X, Y-coordinates from a table.

        Parameters
        ----------
        XField: str.
            The field in the input table that contains the x-coordinates (or longitude).

        YField: str.
            The field in the input table that contains the y-coordinates (or latitude).

        **Optional
        ----------
        Proj = str, int, class or None. Default 'WGS84'.
            The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters. 

        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.  

        Returns
        ----------
        Type: Layer.

        '''

        allFields =  self.FieldNames

        if XField not in allFields:
            raise error.FieldError(errors = XField, allSels = allFields)
        if YField not in self.FieldNames:
            raise error.FieldError(errors = YField, allSels = allFields)
 
        Proj = SpatialReference(Proj).Export()
            
        SplSQL = sql.SimpleSQL(self)
        SplSQL.out_geomfun_res = [f'ST_GeomFromText(printf("POINT (%f %f)", "{XField}", "{YField}")) AS geom']

        NewLayer = SplSQL.Execute(GeometryType = 'wkbPoint', LayerSRS = Proj, tranOpts = kwargs)
        
        return NewLayer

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
    
    def _get_row_(self, rowNum = 0):

        if not getattr(self, '_rowNum_feature', None):
            self._rowNum_feature = {}

        if rowNum in self._rowNum_feature:
            return self._rowNum_feature[rowNum]

        selNum = rowNum + self._first_fid
        try:
            FT = self._layer.get_feature(selNum)
            if FT.fid != selNum:
                raise
            else:
                resFT = Feature(FT)
                self._rowNum_feature[rowNum] = resFT
                return resFT
        except:
            for i, FT in enumerate(self):
                self._rowNum_feature[rowNum] = FT
                if i == rowNum:
                    return FT
            raise RuntimeError(f'Unable to read {rowNum}(rowNum) feature!') from None
    
    @property    
    def _sql_field_col(self):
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
    
    def _is_vsi_(self):
        return self._dataset_link.startswith(('/vsi', '/vsicurl', 
                                              '/vsizip', '/vsimem', 
                                              '/vsigzip', '/vsitar'))
        
    def _norm_mlayer_(self, MLayer, CopyToVSI = False):
        '''Normalize the MLayer by referencing the self.'''
        
        if isinstance(MLayer, Feature):
            MLayer = MLayer.ToLayer()

        if self.SpatRef != MLayer.SpatRef:
            MLayer = MLayer.Reproject(self.SpatRef)
        elif CopyToVSI:
            if not MLayer._is_vsi_():
                MLayer = MLayer.Copy()

        return MLayer
        
    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
        ########################################################################### 
        ft_count = len(self)

        field_names = self.FieldNames
        field_count = len(field_names)

        max_rows, max_cols = env.JupyterShowMaxShape

        selFidRange, _ = getSel(ft_count, max_rows)
        selFieldsRange, lFields = getSel(field_count, max_cols)

        lInfo = 1
        table = GMAHTMLTable(lFields, lInfo, False) 

        if self._geom_col:   
            baseInfos = {'SpatRef':self.SpatRef.Name, 'GeomType':self.GeomType, 'Boundary': self.Boundary}
            table.set_base_info(baseInfos)
            table.addText(f'{ft_count} Geometries × {field_count} Fields')
        else:
            table.addText(f'{ft_count} Rows × {field_count} Fields')

        ### 数据
        def getFields(i, selFieldsRange):
            rowi = self._get_row_(i)
            fid = rowi.FID 
            allFields = list(rowi._iter_field_value_())
            selFields = getSelFromList(selFieldsRange, allFields)
            return [fid] + selFields
        
        def setItems(selFidRange, selFieldsRange):
            fidRange0 = selFidRange[0]
            for i in range(*fidRange0):
                table.addRow(getFields(i, selFieldsRange))

            fidRange1 = selFidRange[1]    
            if fidRange1 != (0, 0):
                table.addRow(['...'] * (lInfo + lFields))
                for i in range(*fidRange1):
                    table.addRow(getFields(i, selFieldsRange))

        ### 表格内容
        setItems(selFidRange, selFieldsRange)

        #### 表头
        table.addHead([self._fid_col] + getSelFromList(selFieldsRange, field_names))

        #### 数据类型
        table.addType(getSelFromList(selFieldsRange, list(self.FieldsInfo['Type'].values)))

        return table.to_html()

    @property
    def _source_information(self):
        '''Source information.'''
        MeDict = LoadJson(self._dataset.info)        
        return MeDict
    
    def _get_sql_pragma_function_list_(self, **kwargs):
        '''
        Retrieve the complete list of functions supported by SQLite.

        Returns
        ----------
        Type: Layer.

        '''
        return self.SQLQuery("SELECT DISTINCT * FROM pragma_function_list ORDER BY name", 
                             tranOpts = kwargs)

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

        SelColumns = [f'"{col}"' for col in sel_cols]
        SelAll = tools.concat_items([self._geom_col] + SelColumns, ', ')
        
        SQLStatement = (f'''SELECT {SelAll} FROM "{self.Name}" {where}''')
        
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

        ## 2.新增列/重建列
        dtypes = values.dtypes
        for n in sel_cols: 
            ftype = dtype.GetFieldDataTypeCode(dtypes[n])
            if n not in self.FieldNames: 
                self._layer.create_new_field(n, ftype)

            ## 重建时间序列
            if ftype in [9, 10, 11]: # 重建时间序列
                values[n] = values[n].astype(str)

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

        ColumnsDT = ['Name', 'Values', 'Type',# 'Code',
                      'Precision', 'Width']

        FInfo = pd.DataFrame(columns = ColumnsDT, dtype = 'object')

        for i, fdn in self._iter_fdn_():
            Name = fdn.name
            TypeName = fdn.data_type_name
            Precision = fdn.precision
            Width = fdn.width

            FieldValue = self._feature._get_field_value_(fdn, i)

            FInfo.loc[i, :] = [Name, FieldValue,
                               TypeName,
                               # TypeCode,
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
                Points = Geom.get_points(ndim = 0)    
            return Points

        return Get(self._geom)

    @property
    def GeomType(self):
        '''Geometry type name. -> str'''  
        return dtype.GetGeomTypeName(self._geom.geom_type if self._geom else None)

    @property
    def GeometricCenter(self):
        '''Geometric center of the Feature. -> list'''
        GC = np.mean(self.Points2D, axis = 0)
        return GC

    @property
    def GeometryCount(self):
        '''The number of geometry. -> int'''
        count = self._geom.geom_count
        if count == 0:
            if not self._geom.is_empty():
                count = 1
        return count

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

        MapF = plot.MapFrame()#BaseMapProj = self.SpatRef)
        
        kwargs['OnlyForPreview'] = True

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

        from .spatref import CoordinateTransformation
        Tran = CoordinateTransformation(self.SpatRef, NewProj) 
        
        Info = Tran.GeometryTransform(GeomResult)
 
        if Info != 0:
            from .base import GeomTranErrors
            errorInfo = GeomTranErrors.get(Info, 'FAILURE').replace('_', ' ').lower()
            raise error.TranslateError(errorInfo)
 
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

    def ToLayer(self, Name = None, **kwargs):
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
                               GeomType = self.GeomType, **kwargs)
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

    # def _dec_multi_geom_(self):
    #     '''Decompose the multi geom to geoms list!'''

    #     Features = []
        
    #     values = [self._feature._get_field_value_(fdn, i) 
    #               for i, fdn in self._iter_fdn_()]
    #     f_names = self.FieldNames
        
    #     for sub_geom in self._geom:
    #         OGRFeature = BaseFeature(self._feature_defn)
    #         OGRFeature.set_geom(sub_geom)
    #         ## 添加字段
    #         for n, v in zip(f_names, values):
    #             OGRFeature.set_field(n, v)
    #         Features.append(Feature(OGRFeature))

    #     return Features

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
        max_cols = env.JupyterShowMaxShape[0]

        field_count = self._feature_defn.field_count
        selFieldsRange, lFields = getSel(field_count, max_cols)

        if self._geom:
            table = GMAHTMLTable(5, 1, True)
            baseInfos = {'SpatRef':self.SpatRef.Name, 'GeomType':self.GeomType,
                         'GeomCount': self.GeometryCount, 'Boundary': self.Boundary}
            table.set_base_info(baseInfos)

            import base64
            bio, ax = self._preview_to_jpg_bytesIO_(PointSize = 20)
            fig_data = bio.getvalue()
            encoded = base64.b64encode(fig_data).decode('ascii')
            fig_data = f"data:image/png;base64,{encoded}"

            ########################################################
            widthBou = ax.get_xlim()
            width = widthBou[1] - widthBou[0]
            heightBou = ax.get_ylim()
            height = heightBou[1] - heightBou[0]
            bili = width / height

            heightBase = min(35 * lFields, 350)
            heightBase = 250 if heightBase < 250 else heightBase
            widthBase = heightBase * bili
            if widthBase > 600:
                widthBase = 600
                heightBase = widthBase / bili
            ########################################################
            img = f'<img src="{fig_data}" class="img" width="{widthBase}" height="{heightBase}">'

            table1 = GMAHTMLTable(1, 0, False) 
            table1.addHead(['Preview'])
            table1.addRow([img])
            table.addContainer(table1.to_html())

        else:
            table = GMAHTMLTable(5, 1, False)

        columns = ['', 'Name', 'Value', 'Type', 'Precision', 'Width']
        table.addHead(columns)

        def setData(rangeF):
            for i in range(*rangeF):
                fdn = self._feature.get_field_defn(i)
                value = self._feature._get_field_value_(fdn, i)
                data = [i, fdn.name, value, fdn.data_type_name, fdn.precision, fdn.width]
                table.addRow(data)
        
        setData(selFieldsRange[0])
        if selFieldsRange[1] != (0, 0):
            data = ['...'] * 6
            table.addRow(data)
            setData(selFieldsRange[1])

        return table._repr_html_()
    
    def _preview_to_jpg_bytesIO_(self, **kwargs):
        
        from io import BytesIO
        import matplotlib.pyplot as plt
        bio = BytesIO()
        plt.ioff()
        showFT = self.Preview(**kwargs)
        ax = showFT.Axes
        plt.savefig(bio, format = 'png', transparent=True, bbox_inches = 'tight')
        plt.ion()
        plt.close(ax.get_figure())

        return bio, ax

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

class Table:
  
    def __init__(self, GMALayer, **kwargs):
        
        self._GMALayer = GMALayer
        self._allFields = self._GMALayer.FieldNames

    def _test_and_get_tb_stats_fields_(self, StatsFields):

        if StatsFields is None:
            return self._allFields
        StatsFields = tools.keep_iterable(StatsFields)
        for sf in StatsFields:
            if sf not in self._allFields:
                raise error.FieldError(errors = [sf])
 
        return StatsFields

    def _tb_math_(self, StatsFun, StatsFunPars = None, StatsFields = None, **kwargs):

        SplSQL = sql.SimpleSQL(self._GMALayer, KeepFields = False, KeepGeom = False)
        
        StatsFunPars = tools.concat_items(StatsFunPars)
        StatsFields = self._test_and_get_tb_stats_fields_(StatsFields)

        for sf in StatsFields:
            fun = f'{StatsFun}({SplSQL._concat_items_([sf, StatsFunPars])})'
            SplSQL.statsFields.append(f'{fun} AS "{sf}"')

        NewTable = SplSQL.Execute(tranOpts = kwargs)
 
        return NewTable
    
    def _tb_stats_(self, StatsFun, StatsFunPars = None, StatsFields = None, Axis = 0, **kwargs):

        if Axis == 0:
            return self._tb_math_(StatsFun, StatsFunPars, StatsFields, **kwargs)
        
        SplSQL = sql.SimpleSQL(self._GMALayer, KeepFields = False, KeepGeom = False)
        StatsFields = self._test_and_get_tb_stats_fields_(StatsFields)
        if StatsFun in sql.sqlOperators:
            fun = SplSQL._concat_items_(StatsFields, sql.sqlOperators.get(StatsFun))
            SplSQL.statsFields.append(f'{fun} AS "{StatsFun}"')
        else:
            fun = SplSQL._concat_items_(StatsFields)
            SplSQL.statsFields.append(f'{StatsFun}({fun}) AS "{StatsFun}"')

        NewTable = SplSQL.Execute(tranOpts = kwargs)

        return NewTable

    def sum(self, StatsFields = None, Axis = 0, **kwargs):

        return self._tb_stats_('Sum', StatsFields = StatsFields, Axis = Axis, **kwargs)
    
    def Min(self, StatsFields = None, Axis = 0, **kwargs):

        return self._tb_stats_('Min', StatsFields = StatsFields, Axis = Axis, **kwargs)
    
    def Max(self, StatsFields = None, Axis = 0, **kwargs):

        return self._tb_stats_('Max', StatsFields = StatsFields, Axis = Axis, **kwargs)
    
    def Mean(self, StatsFields = None, Axis = 0, **kwargs):

        return self._tb_stats_('AVG', StatsFields = StatsFields, Axis = Axis, **kwargs)  
    
    def CountBy(self, StatsFields = None, **kwargs):
        
        StatsFields = self._test_and_get_tb_stats_fields_(StatsFields)
        SplSQL = sql.SimpleSQL(self._GMALayer, GroupBy = StatsFields, 
                               KeepFields = StatsFields, KeepGeom = False)
        
        SplSQL.statsFields.append('Count() AS Count')
        NewTable = SplSQL.Execute(tranOpts = kwargs)

        return NewTable
    
    def Abs(self, StatsFields = None, **kwargs):
        
        return self._tb_math_('Abs', StatsFields = StatsFields, **kwargs) 

    def Acos(self, StatsFields = None, **kwargs):
        
        return self._tb_math_('Acos', StatsFields = StatsFields, **kwargs) 

    def Asin(self, StatsFields = None, **kwargs):
        
        return self._tb_math_('Asin', StatsFields = StatsFields, **kwargs) 

    def Atan(self, StatsFields = None, **kwargs):
        
        return self._tb_math_('Atan', StatsFields = StatsFields, **kwargs) 
    
    def Atan2(self, y, StatsFields = None, **kwargs):
        
        return self._tb_math_('Atan2', StatsFields = StatsFields, StatsFunPars = y, **kwargs) 

    def Ceil(self, StatsFields = None, **kwargs):
        
        return self._tb_math_('Ceil', StatsFields = StatsFields, **kwargs) 

    def Cos(self, StatsFields = None, **kwargs):
        
        return self._tb_math_('Cos', StatsFields = StatsFields, **kwargs) 

    def Cot(self, StatsFields = None, **kwargs):
        
        return self._tb_math_('Cot', StatsFields = StatsFields, **kwargs) 

    def Degrees(self, StatsFields = None, **kwargs):
        
        return self._tb_math_('Degrees', StatsFields = StatsFields, **kwargs) 

    def Exp(self, StatsFields = None, **kwargs):
        
        return self._tb_math_('Exp', StatsFields = StatsFields, **kwargs) 

    def Floor(self, StatsFields = None, **kwargs):
        
        return self._tb_math_('Floor', StatsFields = StatsFields, **kwargs) 

    def Log(self, b, StatsFields = None, **kwargs):
        
        return self._tb_math_('Log', StatsFields = StatsFields, StatsFunPars = b, **kwargs) 

    def Power(self, p, StatsFields = None, **kwargs):
        
        return self._tb_math_('Power', StatsFields = StatsFields, StatsFunPars = p, **kwargs) 

    def Radians(self, StatsFields = None, **kwargs):
        
        return self._tb_math_('Radians', StatsFields = StatsFields, **kwargs) 

    def Sign(self, StatsFields = None, **kwargs):
        
        return self._tb_math_('Sign', StatsFields = StatsFields, **kwargs) 

    def Sin(self, StatsFields = None, **kwargs):
        
        return self._tb_math_('Sin', StatsFields = StatsFields, **kwargs) 

    def Sqrt(self, StatsFields = None, **kwargs):
        
        return self._tb_math_('Sqrt', StatsFields = StatsFields, **kwargs) 

    def Stddev(self, StatsFields = None, SType = 'pop', **kwargs):
        
        mathFun = 'Stddev_pop' if SType == 'pop' else 'Stddev_samp'
        return self._tb_math_(mathFun, StatsFields = StatsFields, **kwargs) 

    def Tan(self, StatsFields = None, **kwargs):
        
        return self._tb_math_('Tan', StatsFields = StatsFields, **kwargs) 
    
    def Var(self, StatsFields = None, SType = 'pop', **kwargs):
        
        mathFun = 'Var_pop' if SType == 'pop' else 'Var_samp'
        
        return self._tb_math_(mathFun, StatsFields = StatsFields, **kwargs) 

