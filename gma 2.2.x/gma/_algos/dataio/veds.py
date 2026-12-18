# -*- coding: utf-8 -*-

from .base import (BaseDataSet, BaseFeature, rasterize, read_json_from_text,
                   np, io, env, tools, error, gdata, dtype, gformat)

from .utils import create_raster, _mem_temp_path, get_xy_resolution, get_sel, get_sel_from_list
from .spatref import SpatialReference
from .warp import GeoTranslate
from . import vrt, sql

def GMAVectorTranslate(input, output = None, format = None, optional = {}, **kwargs):
    
    if 'callback' not in kwargs:
        kwargs['callback'] = env.CallBack

    for k, v in kwargs.items():
        if 'srs' in k:
            spat = SpatialReference(v)
            kwargs[k] = spat.Export()
    
    in_bds = getattr(input, '_dataset', None)
    if in_bds:
        kwargs['src_layers'] = input.Name
    else:         
        in_bds = input

    out_bds = getattr(output, '_dataset', None)
    if out_bds:
        if format:
            raise error.TranslateError('Modifying the format of existing files is not supported!')
        format = out_bds.driver
        ve_format = gformat.GetVectorFormat(format)  
        kwargs['format'] = None
        kwargs['layer_creation_options'] = ve_format.VLCOptions
    else:
        if format is None:
            format = env.GeoConfig.get("VeFormat", 'GPKG')
        ve_format = gformat.GetVectorFormat(format)  
        
        out_bds = _mem_temp_path(ve_format.Extension) if output is None else output

        kwargs['format'] = ve_format.Name
        kwargs['layer_creation_options'] = ve_format.VLCOptions

    if 'skip_failures' not in kwargs:
        kwargs['skip_failures'] = True
            
    if 'sql_dialect' not in kwargs:
        kwargs['sql_dialect'] = 'SQLite'
         
    if 'geometry_type' in kwargs:
        gtype = kwargs['geometry_type']
        gtype, dim = dtype.get_tran_geom_dtype_name(gtype, True)
        if gtype == 'Unknown':
            kwargs['geometry_type'] = None
        else:
            kwargs['geometry_type'] = gtype  
        if 'dim' not in kwargs:
            kwargs['dim'] = dim

    if 'make_valid' not in kwargs:
        kwargs['make_valid'] = True

    return_result = optional.pop('return_result', True)

    gtr = GeoTranslate('vector_translate', **kwargs)
    new_bds = gtr.tran(in_bds, out_bds, **optional)

    if not return_result:
        return
    
    if 'dst_layer' in kwargs:
        id_or_name = kwargs['dst_layer']
    elif 'src_layers' in kwargs:
        id_or_name = kwargs['src_layers']
    else:
        id_or_name = 0 
    glayer = Layer(new_bds, layer_id_or_name = id_or_name)

    return glayer

class LayerSpatialite:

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
            fun2 = 'ST_SingleSidedBuffer'
            pars2 = [Distance, 0]
        elif LineSide == 'Right':
            fun2 = 'ST_SingleSidedBuffer'
            pars2 = [Distance, 1]
        elif LineSide == 'Both':
            fun2 = 'ST_Buffer'
            pars2 = [Distance]
        else:
            raise error.ParameterError(errors = LineSide, all_sels = ['Both','Left','Right'])

        if Dissolve == True:
            fun, keep_lyid = 'ST_Union', []
        else:
            fun, keep_lyid = None, [0]

        nor_spl = sql.NormalizeSQL(self, geom_fun = fun, keep_fields_layer_id = keep_lyid)
        nor_spl.set_geom_fun(fun2, pars2)

        glayer = nor_spl.execute(gtype = 'wkbMultiPolygon', tran_opts = kwargs)
        
        return glayer
    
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

        is_line = True if 'line' in self.GeomType.lower() else False
        base_funs = {'Area': [Area, 'ST_Area', False],  
                    'Length': [Length,'ST_Length' if is_line else 'ST_Perimeter', False], 
                    'GeomType': [GeomType, 'ST_GeometryType', False], 
                    'Circularity': [Circularity, 'Circularity', False], 
                    'NumPoints': [NumPoints, 'ST_NPoints', False], 
                    'NumGeometries': [NumGeometries, 'ST_NumGeometries', False], 
                    'EllipsoidArea': [EllipsoidArea, 'ST_Area', True], 
                    'EllipsoidLength': [EllipsoidLength, 'ST_Length' if is_line else 'ST_Perimeter', True], 
                    }

        spl_sql = sql.SimpleSQL(self, keep_fields = KeepFields, keep_geom = KeepGeom)   

        for name, (set_par, fun, have_par) in base_funs.items():
            if set_par:
                out_mame = name if set_par == True else str(set_par)
                par = 'TRUE' if have_par and eval(name) else None
                spl_sql.add_geom_fun(fun, pars = par, new_name = out_mame)   

        glayer = spl_sql.execute(tran_opts = kwargs)    
        return glayer
    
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

        spl_sql = sql.SimpleSQL(self, group_by = Case, keep_fields = Case, keep_geom = False) 
        spl_sql.add_stats_fun(Statistics)
        if Where:
            spl_sql.set_where(Where)

        glayer = spl_sql.execute(tran_opts = kwargs)    
        
        return glayer
    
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
        dim = str(SDim).upper()
        if dim == 'XY':
            fun_pars = None
        elif dim == 'XYM':
            fun_pars = None if M is None else M
        elif dim == 'XYZ':
            fun_pars = None if Z is None else Z
        elif dim == 'XYZM':
            if Z == M == None:
                fun_pars = None
            else:
                fun_pars = [0 if M is None else Z, 0 if M is None else M]   
        else:
            raise error.ParameterError(errors = dim, all_sels = ['XY', 'XYM', 'XYZ', 'XYZM'])

        kwargs['dim'] = dim
        spl_sql = sql.SimpleSQL(self, geom_fun = f'CastTo{dim}', geom_fun_pars = fun_pars)
        glayer = spl_sql.execute(gtype = self.GeomType, tran_opts = kwargs)  
        return glayer
    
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
        spl_sql = sql.SimpleSQL(self, geom_fun = 'ST_Centroid')
        glayer = spl_sql.execute(gtype = 'wkbMultiPoint', tran_opts = kwargs)
        
        return glayer
        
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
        mlayer = self._norm_mlayer_(MLayer, copy_to_vsi = True) 
        ext = mlayer.Extent()

        if len(ext) > 0:
            eft = ext.GetFeature()
            self._layer.set_spatial_filter(eft._geom)
        
        glayer = self._copy_empty_layer_(**kwargs)
        opt = env.VectorOverlayOptions.copy()
        self._layer.clip(mlayer._layer, glayer._layer,
                         options = opt, 
                         callback = env.CallBack)
        
        self._layer.set_spatial_filter(None)
        
        return glayer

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
        mlayer = self._norm_mlayer_(MLayer)
        nor_sql = sql.NormalizeSQL(self, mlayer, geom_fun = 'ST_ClosestPoint')
        glayer = nor_sql.execute(gtype = 'wkbMultiPoint', tran_opts = kwargs)
 
        return glayer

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
            group = None
        else:
            group = self._get_sel_fields_(UseField)
        
        spl_sql = sql.SimpleSQL(self, geom_fun = 'ST_Collect', keep_fields = KeepFields, group_by = group)
        gtype, kwargs['dim'] = dtype.get_tran_multi_geom_dtype_name(self.GeomType, True)
        glayer = spl_sql.execute(gtype = gtype, tran_opts = kwargs)
        
        return glayer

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
        
        spl_sql = sql.SimpleSQL(self, geom_fun = 'ST_ConcaveHull', keep_fields =False)
        glayer = spl_sql.execute(gtype = 'wkbMultiPolygon', tran_opts = kwargs)
        
        return glayer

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
        spl_sql = sql.SimpleSQL(self, geom_fun = 'ST_ConvexHull', keep_fields =False)
        glayer = spl_sql.execute(gtype = 'wkbMultiPolygon', tran_opts = kwargs)
        
        return glayer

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
        
        name = self.Name if Name is None else str(Name)

        vrt_ds = vrt.VRTDataSource()
        vrt_ds.add_layer(self, new_name = name)
        glayer = vrt_ds.open_vrt(**kwargs)
  
        return glayer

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

        nor_sql = sql.NormalizeSQL(self, geom_fun = 'ST_Collect')
        nor_sql.set_geom_fun('ST_DelaunayTriangulation', Tolerance)
        kwargs['explode_collections'] = True
        glayer = nor_sql.execute(gtype = 'wkbMultiPolygon', tran_opts = kwargs)

        return glayer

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
            group = None
        else:
            group = self._get_sel_fields_(UseField)
        
        spl_sql = sql.SimpleSQL(self, geom_fun = 'ST_Union', keep_fields = KeepFields, group_by = group)
        gtype, kwargs['dim'] = dtype.get_tran_multi_geom_dtype_name(self.GeomType, True)
        glayer = spl_sql.execute(gtype = gtype, tran_opts = kwargs)
        
        return glayer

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
        Type: Layer.

        '''

        mlayer = self._norm_mlayer_(MLayer)
        
        if DMethod is None:
            method = 'ST_Distance'
            pars = [f'a1.{self._geom_col}', f'a2.{mlayer._geom_col}', 
                    'True' if 'geographic' in self.SpatRef.Type else '']

        elif DMethod in ['Hausdorff', 'Frechet']:

            if not (0 < DensifyFract < 1):
                raise ValueError('DensifyFract must be between 0 and 1.')

            method = f'ST_{DMethod}Distance'
            pars = [f'a1.{self._geom_col}', f'a2.{mlayer._geom_col}', DensifyFract]

        else:
            raise error.MethodError(errors = DMethod, all_sels = ['Hausdorff', 'Frechet'])
            
        l1 = len(str(self.FeatureCount))
        l2 = len(str(mlayer.FeatureCount))
        
        dis_m = f'{method}({tools.concat_items(pars, ", ")}) AS Distance'
        
        statement = f'''SELECT {dis_m},
                            printf("L1Geom%0{l1}d", a1.{self._fid_col}) AS A1,
                            printf("L2Geom%0{l2}d", a2.{mlayer._fid_col}) AS A2
                        FROM
                            "layer1" AS a1, "layer2" AS a2
                        '''
        vrt_file = vrt.build_vrt_ds(self, mlayer)
        glayer = vrt.execute_sql(vrt_file, statement, tran_opts = dict(format = 'CSV'))
        
        return glayer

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
        geom_fun = 'ST_Union' if Union else None
        nor_sql = sql.NormalizeSQL(self, geom_fun = geom_fun, keep_fields_layer_id = [0])  
        nor_sql.set_geom_fun('ST_Envelope')
        glayer = nor_sql.execute(gtype = 'wkbMultiPolygon', tran_opts = kwargs)
        
        return glayer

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
          
        mlayer = self._norm_mlayer_(MLayer, copy_to_vsi = True)

        glayer = self._copy_empty_layer_(**kwargs)
        opt = env.VectorOverlayOptions.copy()
        self._layer.erase(mlayer._layer, glayer._layer,
                          options = opt,
                          callback = env.CallBack)

        return glayer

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
        kwargs['explode_collections'] = True
        glayer = GMAVectorTranslate(self, **kwargs)
        
        return glayer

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
        spl_sql = sql.SimpleSQL(self, geom_fun = 'Extent', keep_fields =False)
        glayer = spl_sql.execute(gtype = 'wkbPolygon', tran_opts = kwargs)

        return glayer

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
        spl_sql = sql.SimpleSQL(self, geom_fun = 'ST_ExteriorRing', keep_fields = False)
        glayer = spl_sql.execute(gtype = 'wkbMultiLineString', tran_opts = kwargs)
        
        return glayer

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

        spl_sql = sql.SimpleSQL(self, geom_fun = 'ST_InteriorRingN', geom_fun_pars = N, 
                               keep_fields = False)
        spl_sql.set_where_fun('ST_NumInteriorRing', const = f'>={N}')
        glayer = spl_sql.execute(gtype = 'wkbMultiLineString', tran_opts = kwargs)
        
        return glayer
    
    def FixGeometry(self, **kwargs):
        '''
        Fix invalid geometric features in Layer.
        
        Returns
        ----------
        Type: Layer.

        '''
        spl_sql = sql.SimpleSQL(self, geom_fun = 'ST_MakeValid')
        glayer = spl_sql.execute(gtype = self.GeomType, tran_opts = kwargs)
        
        return glayer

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
        
        if GridType == 'Square':
            fun = 'ST_SquareGrid'
        elif GridType == 'Triangular':
            fun = 'ST_TriangularGrid'
        elif GridType == 'Hexagonal':
            fun = 'ST_HexagonalGrid'
        else: 
            raise error.MethodError(errors = GridType, all_sels = ['Square', 'Triangular', 'Hexagonal'])

        nor_sql = sql.NormalizeSQL(self, geom_fun = 'ST_Union')
        nor_sql.set_geom_fun(fun, Size)
        
        kwargs['explode_collections'] = True
        glayer = nor_sql.execute(gtype = 'wkbMultiPolygon', tran_opts = kwargs)

        return glayer
    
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
        
        spl_sql = sql.SimpleSQL(self, keep_fields = False)
        if WKT:
            spl_sql.add_geom_fun('AsText', new_name = 'WKT')
        if Gml:
            spl_sql.add_geom_fun('AsGml', new_name = 'Gml')
        if Kml:
            spl_sql.add_geom_fun('AsKml', new_name = 'Kml')
        if GeoJSON:
            spl_sql.add_geom_fun('AsGeoJSON', new_name = 'GeoJSON')
        if EWKB:
            spl_sql.add_geom_fun('AsEWKB', new_name = 'EWKB')
        if EWKT:
            spl_sql.add_geom_fun('AsEWKT', new_name = 'EWKT')
        if SVG:
            spl_sql.add_geom_fun('AsSVG', new_name = 'SVG')
        
        glayer = spl_sql.execute(tran_opts = kwargs)
        
        return glayer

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
        spl_sql = sql.SimpleSQL(self, keep_fields = False)
        
        spl_sql.add_geom_fun('ST_IsEmpty', new_name = 'IsEmpty')
        spl_sql.add_geom_fun('ST_IsSimple', new_name = 'IsSimple')
        spl_sql.add_geom_fun('ST_IsValid', new_name = 'IsValid')
        spl_sql.add_geom_fun('ST_IsValidReason', new_name = 'IsValidReason')
        spl_sql.add_geom_fun('ST_IsRing', new_name = 'IsRing')
        spl_sql.add_geom_fun('ST_Is3D', new_name = 'Is3D')
        spl_sql.add_geom_fun('ST_IsMeasured', new_name = 'IsMeasured')
        spl_sql.add_geom_fun('ST_IsPolygonCW', new_name = 'IsPolygonCW')
        spl_sql.add_geom_fun('ST_IsPolygonCCW', new_name = 'IsPolygonCCW')

        glayer = spl_sql.execute()

        return glayer
    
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

        mlayer = self._norm_mlayer_(MLayer, copy_to_vsi = True)   
        glayer = self._copy_empty_layer_(**kwargs)


        opt = env.VectorOverlayOptions.copy()
        if MPrefix:
            opt.append(f'METHOD_PREFIX={MPrefix}')

        self._layer.identity(mlayer._layer, glayer._layer,
                             options = opt, 
                             callback = env.CallBack)
        
        return glayer
    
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
        mlayer = self._norm_mlayer_(MLayer, copy_to_vsi = True)
        
        ext = mlayer.Extent()
          
        if len(ext) > 0:
            eft = ext.GetFeature()
            self._layer.set_spatial_filter(eft._geom)
        
        glayer = self._copy_empty_layer_(**kwargs)

        opt = env.VectorOverlayOptions.copy()
        if MPrefix:
            opt.append(f'METHOD_PREFIX={MPrefix}')
            # 'INPUT_PREFIX=ttt_',

        self._layer.intersection(mlayer._layer, glayer._layer,
                                 options = opt, 
                                 callback = env.CallBack)
        
        self._layer.set_spatial_filter(None)
        
        return glayer
    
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
            on = f'"layer1".{self._fid_col} = "layer2".{RLayer._fid_col}'
        else:
            if LeftOn is None and RightOn is not None:
                LeftOn = RightOn
            elif LeftOn is not None and RightOn is None:
                RightOn = LeftOn
                
            right_on = tools.keep_iterable(RightOn)
            left_on = tools.keep_iterable(LeftOn)
            
            on = ' and '.join([f'"layer1".{lf} = "layer2".{rg}'
                               for lf, rg in zip(left_on, right_on)])
        
        ############# 输出字段
        left_fields = ','.join([f'"layer1".{lg}' for lg in self.FieldNames])
        right_fields = ','.join([f'"layer2".{rg} AS {Suffixes}{rg}'
                                for rg in RLayer.FieldNames])
        left_geom = f'"layer1".{self._geom_col}' if self._geom_col else ''

        select_all = tools.concat_items([left_geom, left_fields, right_fields], ',')
        ############# 输出字段
        
        statement = f'''SELECT {select_all} FROM "layer1" JOIN "layer2" ON {on}'''
        gtype, kwargs['dim'] = dtype.get_tran_geom_dtype_name(self.GeomType, True)

        glayer = vrt.execute_sql(vrt_file, statement, tran_opts = kwargs, gtype = gtype)

        return glayer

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
        
        mlayers = [self._norm_mlayer_(mly) for mly in MLayers]

        vrt_ds = vrt.VRTDataSource()
        vrt_ds.union_layer(self, *mlayers)

        glayer = vrt_ds.open_vrt(**kwargs)
        
        return glayer
    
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
        spl_sql = sql.SimpleSQL(self, geom_fun = 'GEOSMinimumBoundingCircle')
        glayer = spl_sql.execute(gtype = 'wkbMultiPolygon', tran_opts = kwargs)

        return glayer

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
        spl_sql = sql.SimpleSQL(self, geom_fun = 'GEOSMinimumRotatedRectangle')
        glayer = spl_sql.execute(gtype = 'wkbMultiPolygon', tran_opts = kwargs)
        
        return glayer
    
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
        spl_sql = sql.SimpleSQL(self, geom_fun = 'GEOSMinimumWidth')
        glayer = spl_sql.execute(gtype = 'wkbMultiLineString', tran_opts = kwargs)
        
        return glayer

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
        spl_sql = sql.SimpleSQL(self, geom_fun = 'ST_Multi')
        gtype, kwargs['dim'] = dtype.get_tran_multi_geom_dtype_name(self.GeomType, True)
        glayer = spl_sql.execute(gtype = gtype, tran_opts = kwargs)

        return glayer

    def OrderBy(self, Field, Ascending = True, **kwargs):
        '''
        Sort by field.

        Parameters
        ----------
        Field: str or list.
            Fields or list of fields to be sorted.

        **Optional
        ----------
        Ascending = bool or list. Default True.
            Sort order, which can be True(ascending) or False(descending).

        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.  

        Returns
        ----------
        Type: Layer.

        '''
        
        sel_fields = self._get_sel_fields_(Field)

        direct = ['ASC' if d else 'DESC' for d in tools.resize_items(Ascending, len(sel_fields))]
        
        order = [f'{f} {d}' for f, d in zip(sel_fields, direct)]
        sql_expr = f'SELECT * FROM {self.Name} ORDER BY {", ".join(order)}'
        glayer = self.SQLQuery(sql_expr, tran_opts = kwargs)
        
        return glayer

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
        spl_sql = sql.SimpleSQL(self, geom_fun = 'ST_PointOnSurface')
        glayer = spl_sql.execute(gtype = 'wkbMultiPoint', tran_opts = kwargs)
        
        return glayer
    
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
            vrt_ds.warp_layer(self, target_srs = NewSpat.Export())
            glayer = vrt_ds.open_vrt(**kwargs)
            
            return glayer
    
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

        spl_sql = sql.SimpleSQL(self, geom_fun = 'RotateCoords', geom_fun_pars = Angle)
        glayer = spl_sql.execute(gtype = self.GeomType, tran_opts = kwargs)
        
        return glayer
    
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
        spl_sql = sql.SimpleSQL(self, geom_fun = 'SanitizeGeometry') 
        glayer = spl_sql.execute(gtype = self.GeomType, tran_opts = kwargs)
        
        return glayer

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
        
        factor = tools.resize_items(Factor, 2)
        spl_sql = sql.SimpleSQL(self, geom_fun = 'ScaleCoords', geom_fun_pars = factor)
        glayer = spl_sql.execute(gtype = self.GeomType, tran_opts = kwargs)
        
        return glayer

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
        
        dis = tools.resize_items(Distance, 2)
        spl_sql = sql.SimpleSQL(self, geom_fun = 'ShiftCoords', geom_fun_pars = dis)
        glayer = spl_sql.execute(gtype = self.GeomType, tran_opts = kwargs)
        
        return glayer
    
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
        
        mlayer = self._norm_mlayer_(MLayer)

        nor_sql = sql.NormalizeSQL(self, mlayer, keep_fields_layer_id = 0)
        nor_sql.set_where_fun(f'ST_{Method}')
        nor_sql.geom = f'a1.{self._geom_col}'

        glayer = nor_sql.execute(tran_opts = kwargs)
        
        return glayer

    def Select(self, Where = '', KeepFields = True, KeepGeom = True, **kwargs):
        '''
        Using SQL WHERE expressions to filter features by attribute table fields.

        **Optional
        ----------   
        Where = str. Default ''.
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
            
        **Optional
        ----------     
        KeepFields = bool or list. Default False.
            Whether to retain attribute table fields. If list, it specifies the field names to be retained.

        KeepGeom = bool. Default True.
            Whether to retain geometry field.
         
        **kwargs:
            Other parameters passed to algos.dataio.veds.GMAVectorTranslate.

        Returns
        ----------
        Type: Layer.

        '''
        spl_sql = sql.SimpleSQL(self, keep_fields = KeepFields, keep_geom = KeepGeom)
        if Where:
            spl_sql.set_where(Where)

        glayer = spl_sql.execute(gtype = self.GeomType, tran_opts = kwargs)
        
        return glayer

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
        
        if PreserveTopology:
            fun = 'ST_SimplifyPreserveTopology'
        else:
            fun = 'ST_Simplify'        
        
        spl_sql = sql.SimpleSQL(self, geom_fun = fun, geom_fun_pars = Tolerance)
        glayer = spl_sql.execute(gtype = self.GeomType, tran_opts = kwargs)
        
        return glayer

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
        
        spl_sql = sql.SimpleSQL(self, geom_fun = 'CastToSingle')
        glayer = spl_sql.execute(gtype = self.GeomType, tran_opts = kwargs)
        
        return glayer
    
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
        mlayer = self._norm_mlayer_(MLayer)
        
        nor_sql = sql.NormalizeSQL(self, mlayer, geom_fun = 'ST_SharedPaths')
        glayer = nor_sql.execute(gtype = 'wkbMultiLineString', tran_opts = kwargs)
        
        return glayer
    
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
        mlayer = self._norm_mlayer_(MLayer)
        
        nor_sql = sql.NormalizeSQL(self, mlayer, geom_fun = 'ST_ShortestLine')
        glayer = nor_sql.execute(gtype = 'wkbMultiLineString', tran_opts = kwargs)      
        
        return glayer
    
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
            mlayer = self._norm_mlayer_(MLayer)
            SelSQL = sql.NormalizeSQL(self, mlayer, geom_fun = 'ST_Snap', keep_fields_layer_id = 0, 
                                      geom_fun_pars = Tolerance)
        else:
            SelSQL = sql.SimpleSQL(self, geom_fun = 'ST_SnapToGrid', keep_fields = True, 
                                   geom_fun_pars = Tolerance)

        glayer = SelSQL.execute(gtype = self.GeomType, tran_opts = kwargs)

        return glayer
    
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
        vrt_ds.add_layer(self, src_sql = SQLExpr, **kwargs)
        glayer = vrt_ds.open_vrt(**tranOpts)
        
        return glayer
    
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

        mlayer = self._norm_mlayer_(MLayer)
        glayer = self._copy_empty_layer_(**kwargs)

        opt = env.VectorOverlayOptions.copy()
        if MPrefix:
            opt.append(f'METHOD_PREFIX={MPrefix}')
 
        self._layer.sym_difference(mlayer._layer, glayer._layer,
                                   options = opt,
                                   callback = env.CallBack)

        return glayer
    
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
        kwargs['geometry_type'], kwargs['dim'] = dtype.get_tran_geom_dtype_name(NewGeomType, True)
        glayer = GMAVectorTranslate(self, **kwargs)
        return glayer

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
        mlayer = self._norm_mlayer_(MLayer, copy_to_vsi = True)
        glayer = self._copy_empty_layer_(**kwargs)

        opt = env.VectorOverlayOptions.copy()
        if MPrefix:
            opt.append(f'METHOD_PREFIX={MPrefix}')

        self._layer.union(mlayer._layer, glayer._layer,
                          options = opt,
                          callback = env.CallBack)

        return glayer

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
        mlayer = self._norm_mlayer_(MLayer, copy_to_vsi = True)
        glayer = self._copy_empty_layer_(**kwargs)

        opt = env.VectorOverlayOptions.copy()

        self._layer.update(mlayer._layer, glayer._layer,
                           options = opt,
                           callback = env.CallBack)

        return glayer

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
        spl_sql = sql.SimpleSQL(self, geom_fun = 'ST_DissolvePoints')
        glayer = spl_sql.execute(gtype = 'wkbMultiPoint', tran_opts = kwargs)
        
        return glayer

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

        nor_sql = sql.NormalizeSQL(self, geom_fun = 'ST_Collect')
        nor_sql.set_geom_fun('ST_VoronojDiagram', [EdgesOnly, ExtraFrameSize])
        kwargs['explode_collections'] = True
        gtype = 'wkbMultiLineString' if EdgesOnly else 'wkbMultiPolygon'
        glayer = nor_sql.execute(gtype = gtype, tran_opts = kwargs)

        return glayer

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
        x_field, y_field = self._get_sel_fields_([XField, YField])

        proj_wkt = SpatialReference(Proj).Export()
            
        spl_sql = sql.SimpleSQL(self)
        spl_sql.out_geomfun_res = [f'ST_GeomFromText(printf("POINT (%f %f)", "{x_field}", "{y_field}")) AS geom']

        glayer = spl_sql.execute(gtype = 'wkbPoint', layer_srs = proj_wkt, tran_opts = kwargs)
        
        return glayer

class Layer(LayerSpatialite):
    
    def __init__(self, glayer, **kwargs):

        if isinstance(glayer, Layer):
            self._dataset = glayer._dataset
            self._layer = glayer._layer
            
        elif isinstance(glayer, BaseDataSet):
            self._dataset = glayer
            layer_id_or_name = kwargs.get('layer_id_or_name', 0)
            self._layer = self._dataset.get_layer(layer_id_or_name)
        else:
            raise error.GMAError(f'Does not support {glayer} to Layer!')

        if 'encoding' in kwargs:
            self._encoding = kwargs['encoding']
        else:
            self._encoding = 'UTF-8'
    
    @property
    def Boundary(self):
        '''The left, bottom, right, and top borders of the layer. -> tuple'''
        return self._layer.boundary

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

        import pandas as pd
        columns = ['Name', 'Type', 'Precision', 'Width']
        f_info = pd.DataFrame(columns = columns, dtype = 'object')

        for i, d in enumerate(self._layer.feature_defn.__iter_field_info__()):
            f_info.loc[i, columns] = list(d.keys()) + list(d.values())[0]

        return f_info
    
    @property
    def GeomType(self):
        '''Geometry type. -> str'''
        return dtype.get_geom_dtype_name(self._layer.geom_type)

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

    @property
    def Metadata(self):
        '''Layer metadata. -> dict'''
        me_dict = self._source_information

        return me_dict.get('metadata', {})

    @property
    def Name(self):
        '''Layer name. -> str'''
        return self._layer.name
    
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

        mf = plot.MapFrame()#BaseMapProj = self.SpatRef)
        kwargs['OnlyForPreview'] = True
        ml = mf.AddLayer(self, **kwargs)

        return ml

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
        kwargs['dst_layer'] = LayerName
        ## 保存模式
        kwargs['access_mode'] = Mode
        GMAVectorTranslate(self, Output, Format, optional = {'return_result': False}, **kwargs)
        
    @property
    def SpatRef(self):
        '''Spatial Reference. -> SpatRef'''
        from ..spat import exspat
        return exspat.SpatRef(self._layer.spat_ref)
    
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
        import pandas as pd
        def _read_csv_(path_or_strio, **kwargs):
            kwargs['engine'] = 'c'
            kwargs['low_memory'] = False
            kwargs['keep_default_na'] = False
            return pd.read_csv(path_or_strio, **kwargs)
        
        if len(self.FieldNames) == 0:
            return pd.DataFrame(index = range(len(self)), columns = self.FieldNames)

        # 写入属性表信息到内存（二进制）
        driver_name = self._dataset.driver.upper()
        vsi_or_not = self._dataset_link.lower().startswith('/vsimem/')

        if driver_name == 'CSV' and not vsi_or_not:
            vir_csv_path = self._dataset_link
            res_df = _read_csv_(vir_csv_path)
        else:
            if driver_name == 'CSV':
                vir_csv_path = self._dataset_link
            else:
                vir_csv_path = _mem_temp_path('.csv')
                ## 将属性表写入虚拟文件
                from ..core.gformat import GetVectorFormat
                ve_format = GetVectorFormat('CSV')
                if WKTGeomStr == True:
                    ve_format.SetCreationOptions(GEOMETRY = 'AS_WKT')
                else:
                    ve_format.CreationOptions.pop('GEOMETRY', None)
                self.SaveAs(vir_csv_path, Format = ve_format)
                
            # 以读取的方式打开虚拟文件
            from .base import vsi_read, un_link
            atio = vsi_read(vir_csv_path)
            data_bytes = bytes(atio).decode(self._encoding, errors = 'replace')
           
            # 使用 Pandas 读取二进制属性表数据
            res_df = _read_csv_(io.StringIO(data_bytes))
            if driver_name != 'CSV':
                un_link(vir_csv_path )
                
        return res_df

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

        res_x, res_y = get_xy_resolution(Resolution)

        # 1 计算 X, Y 分辨率，并配置仿射变换
        if Boundary is None:
            x_min, y_min, x_max, y_max = self.Boundary
        else:
            x_min, y_min, x_max, y_max = Boundary

        if env.PixOffset == 1:
            hrx = res_x * 0.5
            hry = res_y * 0.5
        else:
            hrx = hry = 0

        x_min, y_min, x_max, y_max = x_min - hrx, y_min + hry, x_max - hrx, y_max + hry
        
        if res_x > (x_max - x_min) or res_y > (y_max - y_min):
            raise error.GMAError(r'Result is empty!')

        geo_transform = (x_min, res_x, 0, y_max, 0, -res_y)

        x_lon = int(np.ceil((x_max - x_min) / res_x))
        y_lat = int(np.ceil((y_max - y_min) / res_y))

        # 2 构建转换参数
        if Field is None:
            options = {'burn_values': [1]}
            rtype = 'Byte'
        else:
            field_defn = self._layer.feature_defn
            options = {'options': [f'ATTRIBUTE={Field}']}
            rtype = None
            for fd_info in field_defn.__iter_field_info__():
                if Field in fd_info:
                    fdtype = fd_info[Field][0]
                    rtype = dtype.field_to_raster_dtype(fdtype)
                    break
            if rtype is None:
                raise error.FieldError(errors = Field, all_sels = self.FieldNames)

        nodata = dtype.get_default_nodata_value(rtype) if NoData is None else NoData

        # 2.3 创建栅格数据集
        bds = create_raster(shape = (1, y_lat, x_lon), dtype = rtype, **kwargs)
        bds.set_spat_ref(self.SpatRef._spat_ref)
        bds.set_geo_transform(geo_transform) 
        b_band = bds.get_band(1)
        b_band.set_nodata(nodata)

        rasterize(bds, [1], self._layer, **options)
        
        return DataSet(bds)

    def _copy_empty_layer_(self, **kwargs):
        '''Copy an empty layer. -> layer'''  
        from .create import create_layer
        glayer = create_layer(proj = self.SpatRef, gtype = self.GeomType, **kwargs)
 
        return glayer

    @property    
    def _geom_col(self):    
        return self._layer.geom_col
    
    def _get_row_(self, row_num = 0):

        if not getattr(self, '_row_num_feature', None):
            self._row_num_feature = {}

        if row_num in self._row_num_feature:
            return self._row_num_feature[row_num]

        sel_num = row_num + self._first_fid
        try:
            FT = self._layer.get_feature(sel_num)
            if FT.fid != sel_num:
                raise
            else:
                res_ft = Feature(FT)
                self._row_num_feature[row_num] = res_ft
                return res_ft
        except:
            for i, ft in enumerate(self):
                self._row_num_feature[row_num] = ft
                if i == row_num:
                    return ft
            raise error.GeomError(f'Unable to read {row_num}(rowNum) feature!') from None
    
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
        
    def _norm_mlayer_(self, mlayer, copy_to_vsi = False):
        '''Normalize the MLayer by referencing the self.'''

        if not isinstance(mlayer, (Feature, Layer)):
            from .create import create_feature
            mlayer = create_feature(mlayer, proj = self.Projection)

        if isinstance(mlayer, Feature):
            mlayer = mlayer.ToLayer()
        
        if self.SpatRef != mlayer.SpatRef:
            mlayer = mlayer.Reproject(self.SpatRef)

        elif copy_to_vsi:
            if not mlayer._is_vsi_():
                mlayer = mlayer[:]

        return mlayer
        
    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
        ########################################################################### 
        ft_count = len(self)

        field_names = self.FieldNames
        field_count = len(field_names)

        max_rows, max_cols = env.JupyterShowMaxShape

        sel_fid_range, _ = get_sel(ft_count, max_rows)
        sel_fields_range, l_fields = get_sel(field_count, max_cols)

        l_info = 1 
        table = gdata.GMAHTMLTable(l_fields, l_info, 0, False) 

        if self._geom_col:   
            base_infos = {'SpatRef':self.SpatRef.Name, 'GeomType':self.GeomType, 'Boundary': self.Boundary}
            table.set_base_info(base_infos)
            table.add_text(f'{ft_count} Geometries × {field_count} Fields')
        else:
            table.add_text(f'{ft_count} Rows × {field_count} Fields')

        ### 数据
        def get_fields(i, sel_fields_range):
            rowi = self._get_row_(i)
            fid = rowi.FID 
            all_fields = list(rowi._iter_field_value_())
            sel_fields = get_sel_from_list(sel_fields_range, all_fields)
            return [fid] + sel_fields
        
        def set_items(sel_fid_range, sel_fields_range):
            fid_range0 = sel_fid_range[0]
            for i in range(*fid_range0):
                table.add_row(get_fields(i, sel_fields_range))

            fid_range1 = sel_fid_range[1]    
            if fid_range1 != (0, 0):
                table.add_row(['...'] * (l_info + l_fields))
                for i in range(*fid_range1):
                    table.add_row(get_fields(i, sel_fields_range))

        ### 表格内容
        set_items(sel_fid_range, sel_fields_range)

        #### 表头
        table.add_head([self._fid_col] + get_sel_from_list(sel_fields_range, field_names))

        #### 数据类型
        table.add_type(get_sel_from_list(sel_fields_range, list(self.FieldsInfo['Type'].values)))

        return table.to_html()

    @property
    def _source_information(self):
        '''Source information.'''
        med_dict = read_json_from_text(self._dataset.info)        
        return med_dict
    
    def _get_sel_fields_(self, fields):
        sel_fields = tools.keep_iterable(fields)
        all_fields = self.FieldNames

        error_names = [f for f in sel_fields if f not in all_fields]
        if error_names:
            raise error.FieldError(errors = error_names, all_sels = all_fields) 
        
        return sel_fields
    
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
    
    def _get_limit_(self, slice_row, sel_rows):
        
        if not sel_rows:
            return ''
        step = slice_row.step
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
            slice_row = indices
            sel_rows = self._get_slice_(slice_row, axis = 'row')
        elif isinstance(indices, tuple):
            slice_row = indices[0]
            sel_rows = self._get_slice_(slice_row, axis = 'row')
            if len(indices) > 1:
                sel_cols = self._get_slice_(indices[1], axis = 'col')

        sel_cols = self._get_sel_fields_(sel_cols)
            
        where = ''
        if len(sel_rows) != len(self):
            if isinstance(slice_row, slice):
                where = self._get_limit_(slice_row, sel_rows)
            if where == '':
                if len(sel_rows) < len(self) / 2:
                    SelRows = ','.join(sel_rows)
                    where = f'''WHERE {self._fid_col} IN ({SelRows})'''
                else:
                    first_fid = self._first_fid
                    features = self.FeatureCount
                    sel_all = np.arange(first_fid, features + first_fid).astype('<U11')
                    un_sel_rows = set(sel_all) - set(sel_rows)
                    un_sel_rows = ','.join(un_sel_rows)
                    where = f'''WHERE {self._fid_col} NOT IN ({un_sel_rows})'''  

        sel_col = [f'"{col}"' for col in sel_cols]
        sel_all = tools.concat_items([self._geom_col] + sel_col, ', ')
        
        expr = (f'''SELECT {sel_all} FROM "{self.Name}" {where}''')
        
        glayer = self.SQLQuery(SQLExpr = expr) 
        
        return glayer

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
        
        import pandas as pd
        values = pd.DataFrame(value, index = sel_rows, columns = sel_cols)

        ## 2.新增列/重建列
        dtypes = values.dtypes
        for n in sel_cols: 
            ftype = dtype.get_field_dtype_code(dtypes[n])
            if n not in self.FieldNames: 
                self._layer.create_new_field(n, ftype)

            ## 重建时间序列
            if ftype in [9, 10, 11]: # 重建时间序列
                values[n] = values[n].astype(str)

        ############################################ 开始事务               
        ## 修改并写入字段
        for r, d in values.iterrows():
            feature = self._layer.get_feature(int(r))
            for n, v in d.items():
                feature.set_field(n, v)
            self._layer.set_feature(feature)
        ############################################ 提交事务    
        
        ## 清除缓存
        self._layer.re_reading()

    def __len__(self):
        '''Len of Layer. -> int'''
        return self.FeatureCount

    def __add__(self, mlayer):
        return self.Union(mlayer)

    def __sub__(self, mlayer):
        return self.Erase(mlayer)

    def __and__(self, mlayer):
        return self.Intersection(mlayer)

    def __or__(self, mlayer):
        return self.Update(mlayer)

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
        return self._geom.boundary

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

        mfeature = self._norm_mfeature_(MFeature)
        rgeom = self._geom.goverlay(mfeature._geom, method = 'Difference')

        gfeature = self._reset_geom_(rgeom)

        return gfeature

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

        mfeature = self._norm_mfeature_(MFeature)
        dis = self._geom.goverlay(mfeature._geom, method = 'Distance')
        
        return dis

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
        return self._geom.export(Type)
        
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
        rgeom = self._geom.get_extent()
        gfeature = self._reset_geom_(rgeom)

        return gfeature

    @property
    def FID(self):
        '''Feature ID. -> int'''
        return self._feature.fid

    @property
    def Fields(self):
        '''Feature attribute table fields. -> dict'''
        fields = {fdn.name:self._feature._get_field_value_(fdn, i) for i, fdn in self._iter_fdn_()}
        return fields

    @property
    def FieldsInfo(self):
        '''Feature attribute table fields info. -> DataFrame'''

        import pandas as pd

        columns = ['Name', 'Values', 'Type', 'Precision', 'Width']

        f_data = []
        for i, fdn in self._iter_fdn_():
            f_data.append([fdn.name, self._feature._get_field_value_(fdn, i),
                           fdn.data_type_name, fdn.precision, fdn.width])
              
        if f_data:
            f_info = pd.DataFrame(f_data, columns = columns, dtype = 'object')
        else:
            f_info = pd.DataFrame(columns = columns, dtype = 'object')
        return f_info
    
    @property
    def GeomPoints(self):
        '''Geometric points. -> list'''  
        def get_points(geom):
            if geom.geom_count >= 1:
                points = [get_points(sg) for sg in geom]
            else:  
                points = geom.get_points(ndim = 0)    
            return points
        return get_points(self._geom)

    @property
    def GeomType(self):
        '''Geometry type name. -> str'''  
        return dtype.get_geom_dtype_name(self._geom.geom_type if self._geom else None)

    @property
    def GeometricCenter(self):
        '''Geometric center of the Feature. -> list'''
        return np.mean(self.Points2D, axis = 0)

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
        mfeature = self._norm_mfeature_(MFeature)
        rgeom = self._geom.goverlay(mfeature._geom, method = 'Intersection')

        gfeature = self._reset_geom_(rgeom)

        return gfeature
    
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

        mfeature = self._norm_mfeature_(MFeature)

        return self._geom.geom_test(mfeature._geom, 'Contains')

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

        mfeature = self._norm_mfeature_(MFeature)
        
        return self._geom.geom_test(mfeature._geom, 'Intersect')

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
        mfeature = self._norm_mfeature_(MFeature)
        
        return self._geom.geom_test(mfeature._geom, 'Overlaps')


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

        mfeature = self._norm_mfeature_(MFeature)

        return self._geom.geom_test(mfeature._geom, 'Touches')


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
        geom_points = self._ele_geom_points
        p_2d = sum(geom_points, [])
        return p_2d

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

        mf = plot.MapFrame()#BaseMapProj = self.SpatRef)
        
        kwargs['OnlyForPreview'] = True

        mft = mf.AddFeature(self, **kwargs)

        return mft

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
        geom = self._geom.copy()

        from .spatref import CoordinateTransformation
        tran = CoordinateTransformation(self.SpatRef, NewProj) 
        
        tran.TransformGeometry(geom)

        gfeature = self._reset_geom_(geom)

        return gfeature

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
        rgeom = self._geom.self_tran(Tolerance, method = 'Simplify')

        gfeature = self._reset_geom_(rgeom)

        return gfeature

    @property
    def SpatRef(self):
        '''Spatial Reference. -> SpatRef'''
        from ..spat import exspat
        return exspat.SpatRef(self._geom.spat_ref)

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
        mfeature = self._norm_mfeature_(MFeature)
        rgeom = self._geom.goverlay(mfeature._geom, method = 'SymDifference')

        gfeature = self._reset_geom_(rgeom)

        return gfeature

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
        
        from .create import create_layer

        glayer = create_layer(self, name = Name, proj = self.SpatRef, 
                              gtype = self.GeomType, **kwargs)
        return glayer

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
        mfeature = self._norm_mfeature_(MFeature)
        rgeom = self._geom.goverlay(mfeature._geom, method = 'Union')

        gfeature = self._reset_geom_(rgeom)

        return gfeature

    @property
    def _ele_geom_points(self):
        points = []
        def get_points(geom):
            for sub_geom in geom:
                if sub_geom.geom_count >= 1:
                    get_points(sub_geom)
                else:
                    points.append(sub_geom.get_points())
        get_points(self._geom)

        return points
    
    def _get_sel_fields_(self, fields):
        sel_fields = tools.keep_iterable(fields)
        all_fields = self._feature_defn.field_names

        error_names = [f for f in sel_fields if f not in all_fields]
        if error_names:
            raise error.FieldError(errors = error_names, all_sels = all_fields) 
        
        return sel_fields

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
        
    def _norm_mfeature_(self, mfeature):

        if not isinstance(mfeature, Feature):
            from .create import create_feature
            mfeature = create_feature(mfeature, proj = self.Projection)

        if self.SpatRef != mfeature.SpatRef:
            mfeature = mfeature.Reproject(self.SpatRef)

        return mfeature
    
    def __str__(self):
        return f'<Feature:{self.GeomType}>'

    def __repr__(self):
        return f'<Feature:{self.GeomType}>'

    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
        max_cols = env.JupyterShowMaxShape[0]

        field_count = self._feature_defn.field_count
        sel_fields_range, lFields = get_sel(field_count, max_cols)

        if self._geom:
            table = gdata.GMAHTMLTable(5, 1, 0, True)
            base_infos = {'SpatRef':self.SpatRef.Name, 'GeomType':self.GeomType,
                          'GeomCount': self.GeometryCount, 'Boundary': self.Boundary}
            table.set_base_info(base_infos)

            import base64
            bio, ax = self._preview_to_bytes_io_(PointSize = 20)
            fig_data = bio.getvalue()
            encoded = base64.b64encode(fig_data).decode('ascii')
            fig_data = f"data:image/png;base64,{encoded}"

            ########################################################
            width_bou = ax.get_xlim()
            width = width_bou[1] - width_bou[0]
            height_bou = ax.get_ylim()
            height = height_bou[1] - height_bou[0]
            bili = width / height

            height_base = min(35 * lFields, 350)
            height_base = 250 if height_base < 250 else height_base
            width_base = height_base * bili
            if width_base > 600:
                width_base = 600
                height_base = width_base / bili
            ########################################################
            img = f'<img src="{fig_data}" class="img" width="{width_base}" height="{height_base}">'

            table1 = gdata.GMAHTMLTable(1, 0, 0, False) 
            table1.add_head(['Preview'])
            table1.add_row([img])
            table.add_container(table1.to_html())

        else:
            table = gdata.GMAHTMLTable(5, 1, 0, False)

        columns = ['', 'Name', 'Value', 'Type', 'Precision', 'Width']
        table.add_head(columns)

        def set_data(frange):
            for i in range(*frange):
                fdn = self._feature.get_field_defn(i)
                value = self._feature._get_field_value_(fdn, i)
                data = [i, fdn.name, value, fdn.data_type_name, fdn.precision, fdn.width]
                table.add_row(data)
        
        set_data(sel_fields_range[0])
        if sel_fields_range[1] != (0, 0):
            data = ['...'] * 6
            table.add_row(data)
            set_data(sel_fields_range[1])

        return table._repr_html_()
    
    def _preview_to_bytes_io_(self, format = 'png',**kwargs):
        
        from io import BytesIO
        import matplotlib.pyplot as plt
        bio = BytesIO()
        plt.ioff()
        show_ft = self.Preview(**kwargs)
        ax = show_ft.Axes
        plt.savefig(bio, format = format, transparent = True, bbox_inches = 'tight')
        plt.ion()
        plt.close(ax.get_figure())

        return bio, ax

    def _reset_geom_(self, new_geom):
        '''Reset geometry. -> Feature'''
        new_feature = self._feature.copy()
        if new_geom.spat_ref is None:
            new_geom.set_spat_ref(self.SpatRef._spat_ref)
        new_feature.set_geom(new_geom)
  
        gfeature = Feature(new_feature)

        return gfeature

    def __setitem__(self, field_name_or_id, value):
        self._feature.set_field(field_name_or_id, value)

    def _get_field_id_by_field_name_(self, field_name):
        f_names = self._feature_defn.field_names
        for i, n in enumerate(f_names):
            if field_name == n:
                return i
        raise error.FieldError(errors = field_name, all_sels=f_names)

    def __getitem__(self, field_name_or_id):
        if isinstance(field_name_or_id, int):
            fdn = self._feature.get_field_defn(field_name_or_id)
        else:
            field_id = self._get_field_id_by_field_name_(field_name_or_id)
            fdn = self._feature.get_field_defn(field_id)
        v = self._feature._get_field_value_(fdn, field_name_or_id)
        return v
