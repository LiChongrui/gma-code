# -*- coding: utf-8 -*-

from ..core.iplib import (ogr, osr, gdal, pd, np, io,
                          cached_property, lru_cache, GDALkwargs)
from ..core import dtype, check
from ..spat.spatref import SpatialReference
from ..format.driver import VEFORProcessing

class DataSource:
    '''Multi dimensional vectior layers.'''
    def __init__(self, VectorTran):
        
        if isinstance(VectorTran, gdal.Dataset):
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
        return self._VectorTran.GetDriver().ShortName
    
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
    
    def GetLayer(self, ID = 0):
        '''
        Get a layer.

        **Optional
        ----------
        ID = int. Default 0.
            Layer ID. Default first layer.
            
        Returns
        ----------
        Type: Layer.  

        '''
        try:
            LY = self._VectorTran.GetLayer(ID)
        except:
            raise RuntimeError(f'Unable to read {ID} layer!') from None
        
        if LY is None:
            raise RuntimeError(f'Unable to read {ID} layer! Layer is empty!')
            
        GMALayer = Layer(LY) 
        
        return GMALayer
    
    # def _ToOGRDataSource(self):
    #     '''To ogr.DataSource.'''
    #     return self._VectorTran
    
    def _ToGDALDataSet(self):
        '''To gdal.DataSource.'''
        return self._VectorTran # gdal.OpenEx(self._VectorTran.GetDescription())
        
class Layer:
    
    def __init__(self, GDALDataSetOrOGRLayer):
            
        if isinstance(GDALDataSetOrOGRLayer, ogr.Layer):
            OGRLayer = GDALDataSetOrOGRLayer

            Driver = gdal.GetDriverByName('GPKG')
            GDALDataSet = Driver.Create(self._MEMTempPath, 0, 0, 0, 0)
            GDALDataSet.CopyLayer(OGRLayer, OGRLayer.GetName())            
            
        elif isinstance(GDALDataSetOrOGRLayer, gdal.Dataset):
            GDALDataSet = GDALDataSetOrOGRLayer
            Driver = GDALDataSet.GetDriver().ShortName.upper()
            FilePath = GDALDataSet.GetDescription().lower()
            
            if FilePath.startswith('/vsimem/') and Driver == 'GPKG':
                pass
            else:
                GDALDataSet = gdal.VectorTranslate(self._MEMTempPath, 
                                                   GDALDataSet,
                                                   accessMode = 'update',
                                                   format = 'GPKG') 
              
        else:
            raise RuntimeError(f'Does not support {GDALDataSetOrOGRLayer} to Layer!')   
            
        self._GDALDataSet = GDALDataSet  
        
        self._Encoding = 'UTF-8'
 
        ## 移除临时文件
        # try:
        #     gdal.Unlink(self._GDALDataSet.GetDescription())
        # except:
        #     pass
    
        self._kwargs = GDALkwargs

    
    def Copy(self):
        '''
        Copy Layer self.
        
        Returns
        ----------
        Type: Layer.         
        
        '''   
        OGRLayer = self._GDALDataSet.GetLayer(0)
        
        return Layer(OGRLayer)
        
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

        MapF = plot.MapFrame(BaseMapProj = self.Projection)

        PL = MapF.AddLayer(self, **kwargs)
        
        return PL
        
    @cached_property
    def Info(self):
        '''Layer info. -> DataFrame'''
        
        OGRLayer = self._GDALDataSet.GetLayer(0)    
        
        LayerInfo = pd.DataFrame()
        LayerInfo.columns.name = 'Item'
        
        try:
            Metadata = [OGRLayer.GetMetadata_Dict()] 
        except:
            Metadata = [{}] 
        LayerInfo.loc['Metadata', 'Value'] = Metadata
        
        try:
            GeomType = dtype.OGRToGMADT(OGRLayer.GetGeomType())
        except:
            GeomType = 'Unknown'
        LayerInfo.loc['GeomType', 'Value'] = GeomType

        try:
            FTCount = OGRLayer.GetFeatureCount()
        except:
            FTCount = 0
        LayerInfo.loc['FeatureCount', 'Value'] = FTCount
            
        try:
            Name = OGRLayer.GetName()
        except:
            Name = self._GDALDataSet.GetDescription()
        LayerInfo.loc['Name', 'Value'] = Name
               
        try:
            Boundary = OGRLayer.GetExtent()
            Boundary = (Boundary[0], Boundary[2], Boundary[1], Boundary[3])
        except:
            Boundary = (0, 0, 1, 1)
        LayerInfo.loc['Boundary', 'Value'] = Boundary
            
        try:
            SpatRef = OGRLayer.GetSpatialRef()
            Projection = SpatRef.ExportToWkt() 
        except:
            Projection = ''
        LayerInfo.loc['Projection', 'Value'] = Projection
            
        return LayerInfo

    def _ToGDALDataSet(self):
        '''To gdal.DataSource.'''
        return self._GDALDataSet
        
    @property
    def _TempATBool(self):
        '''Temporary boolean DataFrame.'''
        TempATBool = pd.DataFrame(index = range(self.FeatureCount),
                                  columns = self.FieldsInfo['Field Name'].values)
        
        return TempATBool
        
    def __getitem__(self, Indices):
        '''Sclice[index, columns] Layer. -> Layer'''
        TempATBool = self._TempATBool
        try:
            Result = TempATBool.loc[Indices]
        except Exception as E:
            raise KeyError(E.args[0]) from None
            
        if isinstance(Result, pd.Series):      
            if isinstance(Result.name, int):
                Result = pd.DataFrame(Result).T 
            else:
                Result = pd.DataFrame(Result)    
        elif isinstance(Result, float):   
            Result = pd.DataFrame(Result, 
                                  index = [Indices[0]], 
                                  columns = [Indices[1]])     

        ColumnsList = list(Result.columns)

        Columns = '","'.join([str(n) for n in ColumnsList])
        RowIDs = ','.join([str(i + self._FirstID) for i in Result.index])
        
        SQLStatement = f"""SELECT geom,"{Columns}" FROM "{self.Name}" WHERE ROWID IN ({RowIDs})"""
        SelectGDALDataSet = self._ExecuteSQLITE(SQLStatement = SQLStatement) 
        
        return Layer(SelectGDALDataSet)

    def __setitem__(self, Indices, Value):
        '''Update [index, columns] Layer. -> Layer'''
        TempATBool = self._TempATBool
        try:
            TempATBool.loc[Indices] = Value
        except Exception as E:
            raise KeyError(E.args[0]) from None

        OldNames = list(self.FieldsInfo['Field Name'])
        
        # 清除缓存
        self._ClearCaches()

        UpdateLayer = self._GDALDataSet.GetLayer(0)
        # 新建字段
        for n, DT in TempATBool.dtypes.items():
            if n not in OldNames:
                ODT = dtype.PandasToFieldDTCode(DT)
                FieldDefn = ogr.FieldDefn(n, ODT)
                UpdateLayer.CreateField(FieldDefn)   

        # 为新 Layer 添加要素和值
        for i, D in TempATBool.dropna(how = 'all').iterrows():
            D = D.dropna()
            if D.empty:
                continue
            Feature = UpdateLayer.GetFeature(i + self._FirstID)   
  
            for n, v in D.items():
                Feature.SetField(n, v)
                
            UpdateLayer.SetFeature(Feature)
            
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

        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult)        
        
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
   
    @property       
    def _FirstID(self):
        '''First FID!'''
        FFID = self._OGRFeatures[0].GetFID()
        return FFID     
            
    def __len__(self):
        '''Len of Layer. -> int'''
        return self.FeatureCount

    def __reduce__(self):
        '''For Spyder. -> tuple'''
        class GMAAttributeTable(pd.DataFrame):
            def __init__(self, Data):
                super().__init__(Data)   
                
        Reduce = GMAAttributeTable(self.AttributeTable).__reduce__()
        
        return Reduce
    
    # def __str__(self):
    #     '''Print Fields of Layer. -> str'''
    #     return self.AttributeTable.__str__()
    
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
    
    def __iter__(self):
        self._Index = 0
        return self

    def __next__(self):
        if self._Index < len(self):
            Result = self.GetFeature(self._Index)
            self._Index += 1
            return Result
        else:
            raise StopIteration

    @property
    def _FieldsSQL(self):
        '''Fields name of select. -> str'''
        ATNames = self._FieldNames
        if ATNames:
            KeepField = f'''"{'","'.join(ATNames)}"'''
        else:
            KeepField = '*' 
        
        return KeepField

    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
        return self.AttributeTable._repr_html_()
    
    @property
    def _MEMTempPath(self):
        '''OGR Features. -> list'''
        return f'/vsimem/{np.random.uniform(10000, 100000)}.gpkg'
    
    @cached_property
    def _OGRFeatures(self):
        '''OGR Features. -> list'''
        return list(self._GDALDataSet.GetLayer(0))
    
    def _ClearCaches(self):
        '''Clear cache results.'''
        
        PropertyCache = ['AttributeTable', '_OGRFeatures']
        for Property in PropertyCache:
            if hasattr(self, Property):
                exec(f'del self.{Property}')
                     
        LruCache = ['GetWKTGeometry', 'CalculateGeometry', 'ToDataFrame']  
        for LruCache in LruCache:
            if hasattr(self, LruCache):
                exec(f'self.{LruCache}.cache_clear()')
                        
    @cached_property    
    def AttributeTable(self):
        '''Get layer attribute table. -> DataFrame'''

        # 写入属性表信息到内存（二进制）
        VirtualCSVPath = f'/vsimem/{np.random.uniform(10000, 100000)}.csv'
        # VirtualCSVFile = gdal.VSIFOpenL(VirtualCSVPath, 'w')

        ## 将属性表写入虚拟文件
        gdal.VectorTranslate(VirtualCSVPath, self._GDALDataSet, format = "CSV",
                             skipFailures = True)
        # gdal.VSIFCloseL(VirtualCSVFile)
        # 关闭第一次转换内容

        # 以读取的方式打开虚拟文件
        VirtualCSVFile = gdal.VSIFOpenL(VirtualCSVPath, 'r')
        gdal.VSIFSeekL(VirtualCSVFile, 0, 2)  # 将文件指针移动到文件末尾
        FileSize = gdal.VSIFTellL(VirtualCSVFile)  # 获取当前文件指针位置
        gdal.VSIFSeekL(VirtualCSVFile, 0, 0)  # 将文件指针移动到文件开头
        
        ATIO = gdal.VSIFReadL(1, FileSize, VirtualCSVFile)
        DataBytes = bytes(ATIO).decode(self._Encoding, errors = 'replace')
        gdal.VSIFCloseL(VirtualCSVFile)
        
        # 使用 Pandas 读取二进制属性表数据
        try:
            AT = pd.read_csv(io.StringIO(DataBytes))
            if len(self.FieldsInfo) == 1:
                AT = AT.iloc[:, [0]]
        except:
            AT = pd.DataFrame(index = range(self.FeatureCount))

        # 清理虚拟文件    
        gdal.Unlink(VirtualCSVPath)

        return AT
        
    # def ToDataSource(self):
    #     '''To GMA DataSource. -> DataSource'''
    #     return DataSource(self._ToOGRDataSource())

    @property
    def Name(self):
        '''Layer name. -> str'''
        return self.Info.loc['Name', 'Value']
    
    @property
    def _FieldNames(self):
        '''Layer name. -> str'''
        return list(map(str, self.FieldsInfo['Field Name']))
                
    @property
    def Metadata(self):
        '''Layer metadata. -> dict'''
        return self.Info.loc['Metadata', 'Value']
    
    @property
    def GeomType(self):
        '''Geometry type. -> str'''
        return self.Info.loc['GeomType', 'Value']
        
    @property
    def FeatureCount(self):
        '''The number of feature. -> int'''
        return self.Info.loc['FeatureCount', 'Value']
    
    @property
    def Projection(self):
        '''Layer coordinate system/projection. -> str'''
        return self.Info.loc['Projection', 'Value']
    
    @property
    def Boundary(self):
        '''The left, bottom, right, and top borders of the layer. -> tuple'''
        return self.Info.loc['Boundary', 'Value']

    @property
    def FieldsInfo(self):
        '''The name, data type, precision, and width of each field. -> DataFrame'''
        
        FT = self.GetFeature(0)
       
        FieldsInfo = FT.FieldsInfo
        FieldsInfo = FieldsInfo.drop('Values', axis = 1)
        
        return FieldsInfo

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
            ATNames = set(self.FieldsInfo['Field Name'])
            
            if FieldName.issubset(ATNames) is False:
                
                raise ValueError(f'{list(FieldName - ATNames)} are not attribute table field names.')
    
            SQLField =  '","'.join(FieldName)
            Group = f'GROUP BY "{SQLField}"'
            
        MDSQL = 'ST_Union(geom)'
            
        SQLStatement = f'''SELECT {MDSQL} AS geom,{self._FieldsSQL} FROM "{self.Name}" {Group}'''

        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult)
    
    def SQLQuery(self, SQLExpr):
        '''
        Query the data of a Layer with a SQL expression.

        Parameters
        ---------- 
        SQLExpr: str.
            The query string to evaluate.
 
        Returns
        ----------
        Type: Layer.        

        '''
        
        return Layer(self._ExecuteSQLITE(SQLExpr))
        

    def _ExecuteSQLITE(self, SQLStatement = None, GDALDataSet = None, ModifySelf = False, 
                       **kwargs):
        '''gdal.DataSet -> gdal.DataSet'''
        
        GDALDataSet = self._GDALDataSet if GDALDataSet is None else GDALDataSet
        
        if ModifySelf == True:
            OutPath = self._GDALDataSet.GetDescription()
            kwargs['accessMode'] = 'update'
        else:
            OutPath = self._MEMTempPath
            kwargs['accessMode'] = None
            
        if 'srcSRS' not in kwargs:
            if self.Projection == '':
                kwargs['srcSRS'] = None
            else:
                kwargs['srcSRS'] = self.Projection
            
        if 'dstSRS' not in kwargs:
            kwargs['dstSRS'] = kwargs['srcSRS']
            
        Options = gdal.VectorTranslateOptions(format = 'GPKG',
                                              skipFailures = True,
                                              SQLDialect = "SQLITE",
                                              SQLStatement = SQLStatement,
                                              layerName = self.Name,
                                              **self._kwargs,
                                              **kwargs
                                              )
        
        try:
            GDALResult = gdal.VectorTranslate(OutPath, 
                                              GDALDataSet, 
                                              options = Options)
        except Exception as E:
            raise eval(f'{type(E).__name__}("""{E.args[0]}""")') from None

        return GDALResult
    
    @lru_cache
    def GetWKTGeometry(self):
        '''Convert geometric objects to WKT (Well-Known Text) format. -> DataFrame'''
        
        try:
            SQLStatement = f'SELECT ST_AsText(geom) AS WKT FROM "{self.Name}"'
            WKTResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
            WKTGeometryDF = Layer(WKTResult.GetLayer(0)).AttributeTable[['WKT']]
        except:
            
            WKTGeometryDF = pd.DataFrame(index = range(self.FeatureCount))  

        return WKTGeometryDF

    @lru_cache
    def CalculateGeometry(self, Length = True, Area = True, Circularity = False, NumPoints = True,
                          NumGeometries = True, Centroid = False, GeomCenter = False):
        '''
        Calculate geometry attribute. 

        **Optional
        ----------
        Length = bool. Default True.
            Whether to calculate the length of a line or the perimeter of a polygon.
            
        Area = bool. Default True.
            Whether to calculate the area of the polygon.
            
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
        
        Select = '''ST_GeometryType(geom) AS GeomType,'''
        Columns = ['GeomType']
        
        if Length is True:
            Select += '''CASE 
                            WHEN ST_GeometryType(geom) LIKE "%POLYGON%" THEN ST_Perimeter(geom)
                            ELSE ST_Length(geom)
                          END AS Length,'''            
            # Select += '''GeodesicLength(geom) AS Length,'''               
            Columns.append('Length')
            
        if Area is True:
            Select += '''ST_Area(geom) AS Area,'''  
            Columns.append('Area')
            
        if Circularity is True:
            Select += '''Circularity(geom) AS Circularity,'''  
            Columns.append('Circularity')
            
        if NumPoints is True:
            Select += '''ST_NPoints(geom) AS NumPoints,'''    
            Columns.append('NumPoints')
        
        if NumGeometries is True:
            Select += '''ST_NumGeometries(geom) AS NumGeometries,''' 
            Columns.append('NumGeometries')
            
        if Centroid is True:
            Select += '''ST_X(ST_Centroid(geom)) AS CentroidX,
                         ST_Y(ST_Centroid(geom)) AS CentroidY,''' 
            Columns += ['CentroidX', 'CentroidY']
            
        if GeomCenter is True:
            Select += '''ST_X(ST_PointOnSurface(geom)) AS GeomCenterX,
                         ST_Y(ST_PointOnSurface(geom)) AS GeomCenterY,''' 
            
            Columns += ['GeomCenterX', 'GeomCenterY']
                         
        SQLStatement = f'''SELECT {Select[:-1]} FROM "{self.Name}"'''    

        try:
            GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
            GeometryAttribute = Layer(GDALResult).AttributeTable
        except:
            GeometryAttribute = pd.DataFrame(index = range(self.FeatureCount),
                                             columns = Columns)

        return GeometryAttribute     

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
                                ST_IsEmpty(geom) AS IsEmpty,
                                ST_IsSimple(geom) AS IsSimple,
                                ST_IsValid(geom) AS IsValid,
                                ST_IsValidReason(geom) AS IsValidReason,
                                ST_IsRing(geom) AS IsRing,
                                ST_Is3D(geom) AS Is3D,
                                ST_IsMeasured(geom) AS IsMeasured,
                                ST_IsPolygonCW(geom) AS IsPolygonCW,
                                ST_IsPolygonCCW(geom) AS IsPolygonCCW
                           FROM 
                               "{self.Name}"'''

        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        GeomTestRe = Layer(GDALResult).AttributeTable
        GeomTestRe.replace([-1, 0, 1], [False, False, True], inplace = True)
        
        return GeomTestRe                     

    @lru_cache
    def ToDataFrame(self, AttributeTable = True, GeometryAttribute = False, WKTGeometry = True): 
        '''
        Read vector information into a DataFrame.

        **Optional
        ----------
        AttributeTable = bool. Default True.
            Whether to export the attribute table!
            
        GeometryAttribute = bool. Default False.
            Whether to export geometric attributes!
            
        WKTGeometry = bool. Default True.
            Whether to export the geometry in WKT format!
  
        Returns
        ----------
        Type: DataFrame.

        '''
        
        RAList = [pd.DataFrame()]
        if AttributeTable == True:
            RAList.append(self.AttributeTable)
   
        if GeometryAttribute == True:
            RAList.append(self.CalculateGeometry())
            
        if WKTGeometry == True:
            RAList.append(self.GetWKTGeometry())
            
        ResultDataFrame = pd.concat(RAList, axis = 1)    
        
        return ResultDataFrame
        
    def _CreatLayer(self):
        '''创建图层'''
        Proj = SpatialReference(self.Projection)._Spat
        OGTD = dtype.GMAToOGRCode(self.GeomType)
        
        Driver = gdal.GetDriverByName('GPKG')
        self._oDS = Driver.Create(self._MEMTempPath, 0, 0, 0, 0)
        self._oLayer = self._oDS.CreateLayer(self.Name, srs = Proj,
                                             geom_type = OGTD)

    def _CheckGMALayer(self, MLayer):
        '''转到 GMA Layer'''
        if isinstance(MLayer, Layer) is False:
            raise RuntimeError(f'{MLayer} is not a GMA Layer!')
        else:
            if self.Projection == '' or MLayer.Projection == '':
                return MLayer
            else:
                Proj1 = SpatialReference(self.Projection)._Spat
                Proj2 = SpatialReference(MLayer.Projection)._Spat     
                if Proj1.IsSame(Proj2) == 0:
                    MLayer = MLayer.Reproject(self.Projection)
                return MLayer
            
    def _MergeLayersToGDALDataSet(self, *MLayer):
        '''合并所有 Layer 到同一个 gdal DataSet！方便后续执行 SQL 语句。'''
        
        for LY in MLayer:
            if isinstance(LY, Layer) is False:
                raise RuntimeError(f'{LY} is not a GMA Layer!')

        Driver = gdal.GetDriverByName('GPKG')
        GDALDataSet = Driver.Create(self._MEMTempPath, 0, 0, 0, 0)
        GDALDataSet.CopyLayer(self._GDALDataSet.GetLayer(0), 'L1')
        
        for i, LY in enumerate(MLayer):
            GDALDataSet.CopyLayer(LY._GDALDataSet.GetLayer(0), f'L{i+2}')
            
        ## 移除临时文件
        gdal.Unlink(GDALDataSet.GetDescription())
            
        return GDALDataSet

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
        
        if DMethod is None:

            UseEllipsoid = check.ValueType(UseEllipsoid, 'bool')
            
            PType = SpatialReference(self.Projection).Type
            
            if PType == 'Geographic':
                if UseEllipsoid:
                    UE = ', True'
                else:
                    UE = ''
            else:
                UE = ''
                
            DM = f'ST_Distance(a1.geom, a2.geom{UE}) AS Dis'
            
        elif DMethod in ['Hausdorff', 'Frechet']:
            
            DensifyFract  = check.ValueType(DensifyFract, 'preal')
            DensifyFract  = DensifyFract if DensifyFract  <= 1 else 0.99999
            
            DM = f'ST_{DMethod}Distance(a1.geom, a2.geom, {DensifyFract}) AS Dis'
            
        else:
            raise ValueError(f'''Unsupported methods: {DMethod}]. Please select one from [None, 'Hausdorff', 'Frechet'].''')
        
        GDALDataSet = self._MergeLayersToGDALDataSet(MLayer)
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
                        
        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement,
                                         GDALDataSet = GDALDataSet)
        
        GMALayer = Layer(GDALResult)
        
        Out = pd.pivot_table(GMALayer.AttributeTable, values = 'Dis', index = 'A1', columns = 'A2')
        Out.index.name = None
        Out.columns.name = None
        
        return Out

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

        OGRDS = self._CheckGMALayer(MLayer)._GDALDataSet
        MLayer = OGRDS.GetLayer(0)
        
        L0 = self._GDALDataSet.GetLayer(0)
        self._CreatLayer()
        
        L0.Identity(MLayer, self._oLayer,
                    options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES',
                           f'METHOD_PREFIX={MPREFIX}']
                )
        
        return Layer(self._oDS)
    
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
            MDSQL = 'ST_Union(ST_Envelope(geom))'
        else:
            MDSQL = 'ST_Envelope(geom)'

        SQLStatement = f'''SELECT {MDSQL} AS geom,{self._FieldsSQL} FROM "{self.Name}"'''

        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult)     

    def Extent(self):
        '''
        The extent of a geometry is the bounding rectangle. 

        Returns
        ----------
        Type: Layer.

        '''

        SQLStatement = f'''SELECT Extent(geom) AS geom FROM "{self.Name}"'''

        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult)
    
    def Centroid(self):
        '''
        The points representing the centroid of each geometry.

        Returns
        ----------
        Type: Layer.

        '''
        SQLStatement = f'''SELECT ST_Centroid(geom) AS geom,{self._FieldsSQL} FROM "{self.Name}"'''

        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult)    
    
    def ConvexHull(self):
        '''
        The convex hull of a geometry is the smallest convex Polygon containing all 
        the points in each geometry.

        Returns
        ----------
        Type: Layer.

        '''
        
        MDSQL = 'ST_ConvexHull(geom)'
 
        SQLStatement = f'''SELECT {MDSQL} AS geom FROM "{self.Name}"'''

        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult) 
    
    def ConcaveHull(self):
        '''
        The concave hull of a geometry is the smallest concave Polygon containing 
        all the points in each geometry.

        Returns
        ----------
        Type: Layer.

        '''
        
        MDSQL = 'ST_ConcaveHull(geom)'
 
        SQLStatement = f'''SELECT {MDSQL} AS geom FROM "{self.Name}"'''
        
        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult) 
      
    def ExteriorRing(self):
        '''
        Returns a of LinearRings representing the outer boundary of each polygon.

        Returns
        ----------
        Type: Layer.

        '''
        
        MDSQL = 'ST_ExteriorRing(geom)'
 
        SQLStatement = f'''SELECT {MDSQL} AS geom FROM "{self.Name}"'''
        
        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult)
    
    def _DecFeatureCollection(self, GDALDataSet, GeomType = 'MultiPolygon'):
        '''Decompose the FeatureCollection into Polygon!'''
        
        NLY = GDALDataSet.GetLayer(0)
        Spat = NLY.GetSpatialRef()
        Schema = NLY.schema
        NFTs = list(NLY)
        
        GDALDataSet.DeleteLayer(0)
        
        GeomType = dtype.GMAToOGRCode(GeomType)
        NewLY = GDALDataSet.CreateLayer(self.Name, Spat, geom_type = GeomType)
        NewLY.CreateFields(Schema)

        FDefn = NewLY.GetLayerDefn()
        
        for NFT in NFTs:

            Geoms = list(NFT.GetGeometryRef())
            if len(Geoms) == 1:
                NewLY.CreateFeature(NFT)
                continue
            
            Fields = NFT.items()
            for i, Geom in enumerate(Geoms):
                NewFT = ogr.Feature(FDefn)
                NewFT.SetGeometry(Geom)
                for n, v in Fields.items():
                    NewFT.SetField(n, v)
        
                NewLY.CreateFeature(NewFT)
                
        return GDALDataSet
    
    def Explode(self):
        '''
        Separate a selected multipart feature into its individual.
        
        Returns
        ----------
        Type: Layer.

        '''
        GDALDataSet = Layer(self._GDALDataSet.GetLayer(0))._GDALDataSet

        GDALResult = self._DecFeatureCollection(GDALDataSet, self.GeomType)
        
        return Layer(GDALResult) 
    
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
        
        if XField in self._FieldNames and YField in self._FieldNames:
            pass
        else:
            raise ValueError(f'Please select X, Y feild from {self._FieldNames}.')        
        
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

        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement, srcSRS = Proj)
        
        return Layer(GDALResult) 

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

        MDSQL = f'ST_VoronojDiagram(ST_Collect(geom), FALSE, {ExtraFrameSize})'
 
        SQLStatement = f'''SELECT {MDSQL} AS geom FROM "{self.Name}"'''

        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        GDALResult = self._DecFeatureCollection(GDALResult)

        return Layer(GDALResult) 
    
    def Multi(self):
        '''
        Make single part geometry into their multi counterpart.
        
        Returns
        ----------
        Type: Layer.

        '''
 
        SQLStatement = f'''SELECT ST_Multi(geom) AS geom,{self._FieldsSQL} FROM "{self.Name}"'''

        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult) 
    
    
    def VerticesToPoints(self):
        '''
        Creates points generated from specified vertices or locations.
        
        Returns
        ----------
        Type: Layer.

        '''        
        
        SQLStatement = f'''SELECT ST_DissolvePoints(geom) AS geom, {self._FieldsSQL} FROM "{self.Name}"'''

        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult)         

    def Single(self):
        '''
        Make multi part geometry into their single counterpart.
        
        Returns
        ----------
        Type: Layer.

        '''
        
        SQLStatement = f'''SELECT CastToSingle(geom) AS geom,{self._FieldsSQL} FROM "{self.Name}"'''
        
        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult) 

    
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
        ATNames = set(self.FieldsInfo['Field Name'])
        # KeepField = '","'.join(ATNames) 
        
        if FieldName is None:
            Group = ''
        else:
            FieldName = set([FieldName]) if isinstance(FieldName, str) else set(FieldName)

            if FieldName.issubset(ATNames) is False:
                raise ValueError(f'{list(FieldName - ATNames)} are not attribute table field names.')
    
            SQLField =  '","'.join(FieldName)
            Group = f'GROUP BY "{SQLField}"'
        
        MDSQL = 'ST_Collect(geom)'
        SQLStatement = f'''SELECT {MDSQL} AS geom,{self._FieldsSQL} FROM "{self.Name}" {Group}'''

        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult)
    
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
        
        MDSQL = f'ST_DelaunayTriangulation(ST_Collect(geom), {Tolerance})'
        SQLStatement = f'SELECT {MDSQL} AS geom FROM "{self.Name}"' 
 
        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        GDALResult = self._DecFeatureCollection(GDALResult)
        
        return Layer(GDALResult)
    
    def PointOnSurface(self):
        '''
        Computes a point guaranteed to lie in a polygon, or on a geometry. 

        Returns
        ----------
        Type: Layer.

        '''
 
        SQLStatement = f'''SELECT ST_PointOnSurface(geom) AS geom,{self._FieldsSQL} FROM "{self.Name}"'''

        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult)   
    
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

        OGRDS = self._CheckGMALayer(MLayer)._GDALDataSet
        MLayer = OGRDS.GetLayer(0)

        L0 = self._GDALDataSet.GetLayer(0)
        self._CreatLayer()
        
        L0.Clip(MLayer, self._oLayer,
                options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES']
                )
        
        return Layer(self._oDS)
    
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
        OGRDS = self._CheckGMALayer(MLayer)._GDALDataSet
        MLayer = OGRDS.GetLayer(0)
        
        L0 = self._GDALDataSet.GetLayer(0)
        self._CreatLayer()
        
        L0.Erase(MLayer, self._oLayer,
                options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES']
                )

        return Layer(self._oDS)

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
        OGRDS = self._CheckGMALayer(MLayer)._GDALDataSet
        MLayer = OGRDS.GetLayer(0)
        
        L0 = self._GDALDataSet.GetLayer(0)
        self._CreatLayer()
        
        L0.Intersection(MLayer, self._oLayer,
                        options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES', 
                                   f'METHOD_PREFIX={MPREFIX}']
                        )

        return Layer(self._oDS)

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
        OGRDS = self._CheckGMALayer(MLayer)._GDALDataSet
        MLayer = OGRDS.GetLayer(0)
        
        L0 = self._GDALDataSet.GetLayer(0)
        self._CreatLayer()
        
        L0.Union(MLayer, self._oLayer,
                 options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES',
                            f'METHOD_PREFIX={MPREFIX}']
                 )

        return Layer(self._oDS)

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
        OGRDS = self._CheckGMALayer(MLayer)._GDALDataSet
        MLayer = OGRDS.GetLayer(0)
        
        L0 = self._GDALDataSet.GetLayer(0)
        self._CreatLayer()
        
        L0.Update(MLayer, self._oLayer,
                 options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES']
                 )

        return Layer(self._oDS)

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
        OGRDS = self._CheckGMALayer(MLayer)._GDALDataSet
        MLayer = OGRDS.GetLayer(0)
        
        L0 = self._GDALDataSet.GetLayer(0)
        self._CreatLayer()
        
        L0.SymDifference(MLayer, self._oLayer,
                         options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES',
                                    f'METHOD_PREFIX={MPREFIX}']
                         )

        return Layer(self._oDS)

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
        
        MLayer = self._CheckGMALayer(MLayer)
        MLayer2 = MLayer.Dissolve()

        GDALDataSet = self._MergeLayersToGDALDataSet(MLayer2)

        SQLStatement = '''
                            SELECT
                                a1.*
                            FROM 
                                "L1" AS a1,
                                "L2" AS a2
                            WHERE
                                ST_Intersects(a1.geom, a2.geom)     
                       '''

        GDALResult = self._ExecuteSQLITE(GDALDataSet = GDALDataSet, 
                                         SQLStatement = SQLStatement)
        
        return Layer(GDALResult)         
    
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
        VePro = VEFORProcessing(Format)
        Output = check.ParentPath(Output, VePro.Format)
        
        GDALDataSet = self._GDALDataSet

        Options = gdal.VectorTranslateOptions(format = VePro.Format,
                                              skipFailures = True,
                                              layerCreationOptions = VePro.VLCOptions,
                                              **self._kwargs)

        gdal.VectorTranslate(Output, GDALDataSet, options = Options)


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
            MDSQL = f'ST_SingleSidedBuffer(geom, {Distance}, {1})'
        elif LineSide == 'Right':
            MDSQL = f'ST_SingleSidedBuffer(geom, {Distance}, {0})'
        else:
            MDSQL = f'ST_Buffer(geom, {Distance})'

        if Dissolve == True:
            MDSQL = f'ST_Union({MDSQL})'
            
        SQLStatement = f'SELECT {MDSQL} AS geom,{self._FieldsSQL} FROM "{self.Name}"'

        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult)

        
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

        Resolution = check.ValueType(Resolution, 'preal') 
        Projection = self.Projection
  
        # 1. ogr.Layer
        OGRLayer = self._GDALDataSet.GetLayer(0)

        # 2. 创建数据集
        # SH = Resolution * 0.5
        
        # 2.1 计算 X, Y 分辨率，并配置仿射变换
        if Boundary is None:
            XMin, YMin, XMax, Ymax = self.Boundary
            # Transform = (XMin - SH, Resolution, 0, Ymax + SH, 0, -Resolution)
        else:
            XMin, YMin, XMax, Ymax = check.INITBoundary(Boundary)
        Transform = (XMin, Resolution, 0, Ymax, 0, -Resolution)

        XLON = int(np.ceil((XMax - XMin) / Resolution))
        YLAT = int(np.ceil((Ymax - YMin) / Resolution))
        
        FieldsInfo = self.FieldsInfo
        # 2.2 构建转换参数
        if Attribute is None:
            Options = {'burn_values': [1]}
            GMADT = 'Byte'
            GDALDTCode = 1        
        elif Attribute in self.FieldsInfo['Field Name'].values:
            OGRFDT = FieldsInfo.loc[FieldsInfo['Field Name'] == Attribute, 'Data Type'].to_list()[0]
            GDALDTCode = dtype.OGRFieldDTToGDALCode(OGRFDT)
            if GDALDTCode == 0:
                raise TypeError(f'Unsupported attribute data type {OGRFDT}!') 
            GMADT = dtype.GDALCodeToGMA(GDALDTCode)
            Options = {'options': [f'ATTRIBUTE={Attribute}']}  
        else:
            raise TypeError(f'Attribute name "{Attribute}" does not exist, please choose one from {list(FieldsInfo["Field Name"])}!') 
            
        if NoData is None:   
            NoData = dtype.GetDefaultNoDataValue(GMADT)
        else:
            NoData = check.ValueType(NoData, 'real')
        
        # 2.3 创建栅格数据集
        GDALDataSet = gdal.GetDriverByName('MEM').Create('', XLON, YLAT, 1, GDALDTCode)
        GDALDataSet.SetProjection(Projection)
        GDALDataSet.SetGeoTransform(Transform) 
        GDALDataSet.GetRasterBand(1).SetNoDataValue(NoData)
        
        # 3. 转换
        gdal.RasterizeLayer(GDALDataSet, [1], OGRLayer, **Options) 
        
        return DataSet(GDALDataSet)
    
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
        OutProj = SpatialReference(NewProj).Export()    
        Options = gdal.VectorTranslateOptions(format = 'GPKG',
                                              skipFailures = True,
                                              makeValid = True, 
                                              dstSRS = OutProj)

        GDALResult = gdal.VectorTranslate(self._MEMTempPath, self._GDALDataSet, options = Options)
        
        return Layer(GDALResult)

    def FixGeometry(self):
        '''
        Fix invalid geometric features in Layer.
        
        Returns
        ----------
        Type: Layer.
        
        '''        

        Options = gdal.VectorTranslateOptions(format = 'GPKG',
                                              # accessMode = 'update',
                                              skipFailures = True,
                                              makeValid = True)

        GDALResult = gdal.VectorTranslate(self._MEMTempPath,
                                          # self._GDALDataSet.GetDescription(), 
                                          self._GDALDataSet,
                                          options = Options)
        
        return Layer(GDALResult)      
        
    def RemoveRepeatedPoints(self):
        '''
        Remove all duplicate points.
        
        Returns
        ----------
        Type: Layer.
        
        '''        
        
        SQLStatement = f'''SELECT RemoveRepeatedPoints(geom) AS geom,{self._FieldsSQL} FROM "{self.Name}"'''
        
        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult)    
    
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
            MDSQL = f'ST_SquareGrid(ST_Union(geom), {Size})'
        elif GridType == 'Triangular':
            MDSQL = f'ST_TriangularGrid(ST_Union(geom), {Size})'    
        elif GridType == 'Hexagonal':
            MDSQL = f'ST_HexagonalGrid(ST_Union(geom), {Size})'    
        else:
            raise ValueError("Please select one GridType from ['Square', 'Triangular', 'Hexagonal'].")
        
        SQLStatement = f'''SELECT {MDSQL} AS geom FROM "{self.Name}"'''
        
        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        GDALResult = self._DecFeatureCollection(GDALResult)
        
        return Layer(GDALResult)

        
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
        
        Options = gdal.VectorTranslateOptions(format = 'GPKG',
                                              skipFailures = True,
                                              makeValid = True, 
                                              geometryType = GType)
    
        GDALResult = gdal.VectorTranslate(self._MEMTempPath, self._GDALDataSet, 
                                          options = Options)
        
        return Layer(GDALResult)    
    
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
         
        SQLStatement = f'SELECT {MDSQL}(geom, {Tolerance}) AS geom,{self._FieldsSQL} FROM "{self.Name}" WHERE geom IS NOT NULL'        
        
        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult)
    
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
            FT = self._GDALDataSet.GetLayer(0).GetFeature(FID + self._FirstID)
        except:
            raise RuntimeError(f'Unable to read {int(FID)} feature!') from None            
    
        if FT is None:
            FT = ogr.Feature(self._GDALDataSet.GetLayer(0).GetLayerDefn())
            # raise RuntimeError(f'Unable to read {int(FID)} feature!')
        return Feature(FT) 
        
class Feature:
    
    def __init__(self, GMAFeature):
        
        if isinstance(GMAFeature, ogr.Feature) is False:
            raise RuntimeError(f'Does not support {GMAFeature} to Feature!')  
        else:
            self._OGRFeature = GMAFeature
  
            self._OGRGeometryRef = self._OGRFeature.GetGeometryRef()
            
            try:
                self._OSRSpatialReference = self._OGRGeometryRef.GetSpatialReference()
            except:
                self._OSRSpatialReference = osr.SpatialReference()
            
            if self._OGRGeometryRef is not None:
                if self._OGRGeometryRef.IsValid() is False: 
        
                    if 'polygon' in self.GeomType.lower():
                        self._OGRGeometryRef.CloseRings()
                    ValidGeom = self._OGRGeometryRef.MakeValid()
                    if isinstance(ValidGeom, ogr.Geometry):
                        self._OGRGeometryRef = ValidGeom
            # else:
            #     raise RuntimeError('There are no geometric points!')  
            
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
        
        Driver = gdal.GetDriverByName('GPKG')
        oDS = Driver.Create(f'/vsimem/{np.random.uniform(10000, 100000)}.gpkg', 
                                  0, 0, 0, 0)
        
        OGTD = dtype.GMAToOGRCode(self.GeomType)
        OGRLayer = oDS.CreateLayer(f'{Name}', srs = self._OSRSpatialReference,
                                   geom_type = OGTD)
        
        if self._OGRFeature.items() == {}:
            FieldD = ogr.FieldDefn('GmaFID', ogr.OFTInteger)
            OGRLayer.CreateField(FieldD)
            
            FTNew = ogr.Feature(OGRLayer.GetLayerDefn())
            FTNew.SetGeometry(self._OGRGeometryRef)
            FTNew.SetField('GmaFID', self.FID)
            
            OGRLayer.CreateFeature(FTNew)

        else:
            for i, D in self.FieldsInfo.iterrows():
                
                # 创建字段
                FieldD = ogr.FieldDefn(D['Field Name'], D['Data Type Code'])
                FieldD.SetPrecision(D['Precision'])
                FieldD.SetWidth(D['Width'])
    
                # 添加字段到 Layer
                OGRLayer.CreateField(FieldD)
            
            OGRLayer.CreateFeature(self._OGRFeature)

        return Layer(OGRLayer)

    @property
    def Fields(self):
        '''Feature attribute table fields. -> dict'''
        return self._OGRFeature.items()
    
    @property
    def FID(self):
        '''Feature ID. -> int'''
        return max([0, self._OGRFeature.GetFID()])

    @property
    def FieldsInfo(self):
        '''Feature attribute table fields info. -> DataFrame'''

        ColumnsDT = {'Field Name':'object', 'Values': 'object', 
                      'Data Type': 'object', 'Data Type Code': 'int64',
                      'Precision': 'int64', 'Width': 'int64'}
        FieldsInfo = pd.DataFrame(columns = ColumnsDT.keys())
        for f in range(self._OGRFeature.GetFieldCount()):
            FDR = self._OGRFeature.GetFieldDefnRef(f)
            FieldsInfo.loc[f, :] = [FDR.GetName(),
                                    self._OGRFeature.GetField(f),
                                    FDR.GetTypeName(),
                                    FDR.GetType(),
                                    FDR.GetPrecision(),
                                    FDR.GetWidth()]
    
        FieldsInfo = FieldsInfo.astype(ColumnsDT)   
        
        return FieldsInfo

    @property
    def Projection(self):
        '''Feature projection. -> str'''
        return self._OSRSpatialReference.ExportToWkt()
    
    @property
    def GeomType(self):
        '''Geometry type name. -> str'''    
        return dtype.OGRToGMADT(self._OGRGeometryRef.GetGeometryName())
    
    @property
    def GeomPoints(self):
        '''Geometric points. -> list'''
        
        GeomJson = self._OGRGeometryRef.ExportToJson()
        if GeomJson is None:
            return []
   
        GeomDict = eval(GeomJson)

        if 'Collection' in GeomDict['type']:
            TPD = GeomDict['geometries']
            Points = []
            for D in TPD:
                Points.append(D['coordinates'])
        else:
            Points = GeomDict['coordinates']
                
        return Points
    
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
        GeomsP = self.GeomPoints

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
            try:
                GeomsP = sum(GeomsP, [])
            except:
                GeomsP = [GP for GP in GeomsP if isinstance(GP, list)]
                
        return GeomsP
    
    @cached_property
    def Points2D(self):
        '''2-dimensional folding point. -> list'''
        GeomsP = self._ELEGeometry()
        P2D = sum(GeomsP, [])
        return P2D
    
    @property
    def Boundary(self):
        '''The left, bottom, right, and top borders of the Feature. -> tuple'''
        Points2D = self.Points2D
        Left, Bottom = np.min(Points2D, axis = 0)[:2]
        Right, Top = np.max(Points2D, axis = 0)[:2]
        return Left, Bottom, Right, Top
        
    @property
    def GeometricCenter(self):
        '''Geometric center of the Feature. -> list'''
        GC = list(np.mean(self.Points2D, axis = 0))
        return GC
    
    def _CreatFeature(self):
        '''创建图层'''
        
        OGRDefnRef = self._OGRFeature.GetDefnRef() 
        FT = ogr.Feature(OGRDefnRef)
        for k, v in self.Fields.items():
            FT.SetField(k, v)

        return FT
    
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
        
        OutSpat = NewSpat._Spat
        FEATSpat = self._OSRSpatialReference
        
        OutSpat.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER) 
        FEATSpat.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)

        Tran = osr.CreateCoordinateTransformation(FEATSpat, OutSpat)

        if OutSpat.IsSame(FEATSpat) == 1:
            return self
        
        NewGeometry = self._OGRGeometryRef.Clone()     
        
        # 坐标转换
        Info = NewGeometry.Transform(Tran)
        
        #############################################################
        # 检查并修复异常结果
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
            JSONP['crs']  = {'type':'name', "properties":{ "name": NewSpat.Export()} }  
            NewGeometry = ogr.CreateGeometryFromJson(str(JSONP))

            if NewGeometry is None:
                NewGeometry = TryCreateFeature(PointNew)
            elif NewGeometry.IsEmpty():
                NewGeometry = TryCreateFeature(PointNew)
            if NewGeometry is None:
                raise RuntimeError('Unable to create input points as Feature!')   
        
        #############################################################

        # 创建输出Feature
        FT = self._CreatFeature()
        FT.SetGeometry(NewGeometry)
        FT.GetGeometryRef().AssignSpatialReference(OutSpat)
        
        return Feature(FT)
    
    def _CheckGMAFeature(self, MFeature):
        
        if isinstance(MFeature, Feature) is False:
            raise RuntimeError(f'{MFeature} is not a GMA Feature!')
        else:
            MFeature = MFeature.Reproject(self.Projection)
            return MFeature      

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

        MFeature = self._CheckGMAFeature(MFeature)

        MFGeom = MFeature._OGRGeometryRef.Clone()
        FGeom = self._OGRGeometryRef.Clone()

        FT = self._CreatFeature()
        
        GEOM = FGeom.Intersection(MFGeom)
        FT.SetGeometry(GEOM)
        FT.GetGeometryRef().AssignSpatialReference(self._OSRSpatialReference)
        
        return Feature(FT)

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

        NewGeometry = self._OGRGeometryRef.Clone()  
    
        NNValid = NewGeometry.Simplify(Tolerance)
                
        FT = self._CreatFeature()
        FT.SetGeometry(NNValid)     
        FT.GetGeometryRef().AssignSpatialReference(self._OSRSpatialReference)
        
        return Feature(FT)
    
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
        MFeature = self._CheckGMAFeature(MFeature)
        
        MFGeom = MFeature._OGRGeometryRef.Clone()
        FGeom = self._OGRGeometryRef.Clone()
    
        NewGEOM = FGeom.Union(MFGeom)
        
        FT = self._CreatFeature()
        FT.SetGeometry(NewGEOM)   
        FT.GetGeometryRef().AssignSpatialReference(self._OSRSpatialReference)
        
        return Feature(FT)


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
        
        MFeature = self._CheckGMAFeature(MFeature)
        
        MFGeom = MFeature._OGRGeometryRef.Clone()
        FGeom = self._OGRGeometryRef.Clone()
    
        NewGEOM = FGeom.SymDifference(MFGeom)
        
        FT = self._CreatFeature()
        FT.SetGeometry(NewGEOM)    
        FT.GetGeometryRef().AssignSpatialReference(self._OSRSpatialReference)
        
        return Feature(FT)   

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
        
        MFeature = self._CheckGMAFeature(MFeature)
        
        MFGeom = MFeature._OGRGeometryRef.Clone()
        FGeom = self._OGRGeometryRef.Clone()
    
        NewGEOM = FGeom.Difference(MFGeom)
        
        FT = self._CreatFeature()
        FT.SetGeometry(NewGEOM)    
        FT.GetGeometryRef().AssignSpatialReference(self._OSRSpatialReference)
        
        return Feature(FT)   

    ###########################          

    @property
    def GeometryCount(self):
        '''The number of geometry. -> int'''
        return self._OGRGeometryRef.GetGeometryCount()
                  
    @property
    def Area(self):
        '''The area of the feature (current coordinate system unit). -> float'''
        GeometryCount =  self._OGRGeometryRef.GetGeometryCount()
        if GeometryCount == 0:
            A = self._OGRGeometryRef.Area()
        elif GeometryCount == 1:
            A = self._OGRGeometryRef.Boundary().Area()
        else: 
            A = sum([self._OGRGeometryRef.GetGeometryRef(i).Area()
                     for i in range(GeometryCount)])       
        return A
    
    @property
    def Length(self):
        '''The length of the feature (current coordinate system unit). -> float'''
        GeometryCount =  self._OGRGeometryRef.GetGeometryCount()
        if GeometryCount == 0:
            L = self._OGRGeometryRef.Length()
        elif GeometryCount == 1:
            BOU = self._OGRGeometryRef.Boundary()
            if BOU is None:
                L = 0
            else:
                L = self._OGRGeometryRef.Boundary().Length()
        else:
            L = sum([self._OGRGeometryRef.GetGeometryRef(i).Boundary().Length()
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
            raise ValueError(f'Please select the type from {MM}!')
        Geom = eval(f'self._OGRGeometryRef.ExportTo{Type}()')

        return Geom


    def TestIntersection(self, MFeature):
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
        
        MFeature = self._CheckGMAFeature(MFeature)
        
        MFGeom = MFeature._OGRGeometryRef
        FGeom = self._OGRGeometryRef
    
        return FGeom.Intersect(MFGeom)

    def TestContains(self, MFeature):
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
        
        MFeature = self._CheckGMAFeature(MFeature)
        
        MFGeom = MFeature._OGRGeometryRef
        FGeom = self._OGRGeometryRef
    
        return FGeom.Contains(MFGeom)

    def TestTouches(self, MFeature):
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
        
        MFeature = self._CheckGMAFeature(MFeature)
        
        MFGeom = MFeature._OGRGeometryRef
        FGeom = self._OGRGeometryRef
    
        return FGeom.Touches(MFGeom)

    def TestValid(self):
        '''
        Test if the feature is valid.

        Returns
        ----------
        Type: bool.
        
        '''
        return self._OGRGeometryRef.IsValid()
    
    def TestRing(self):
        '''
        Test if the feature is a ring.

        Returns
        ----------
        Type: bool.
        
        '''
        return self._OGRGeometryRef.IsRing()

    def TestOverlaps(self, MFeature):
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
        MFeature = self._CheckGMAFeature(MFeature)
        
        MFGeom = MFeature._OGRGeometryRef
        FGeom = self._OGRGeometryRef
        
        return FGeom.Overlaps(MFGeom)

    def Distance(self, MFeature):
        '''
        Compute distance between two features.

        Parameters
        ----------
        MFeature: Feature.
            Another GMA Feature!
  
        Returns
        ----------
        Type: bool.
        
        '''
        
        MFeature = self._CheckGMAFeature(MFeature)
        
        MFGeom = MFeature._OGRGeometryRef
        FGeom = self._OGRGeometryRef
    
        return FGeom.Distance(MFGeom)

