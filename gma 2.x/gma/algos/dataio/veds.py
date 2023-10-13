# -*- coding: utf-8 -*-

from ..core.iplib import (ogr, osr, gdal, pd, np, io, dt,
                          cached_property, lru_cache)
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
        
    @cached_property
    def Metadata(self):
        '''Vector metadata.'''
        return self._VectorTran.GetMetadata_Dict()
            
    @cached_property
    def Driver(self):
        '''Vector format.'''
        return self._VectorTran.GetDriver().ShortName
    
    @cached_property
    def LayerCount(self):
        '''The number of layer.'''
        return self._VectorTran.GetLayerCount()
    
    @cached_property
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
                                                   format = 'GPKG') 
            OGRLayer = GDALDataSet.GetLayer(0)      
        else:
            raise RuntimeError(f'Does not support {OGRLayer} to Layer!')   
            
        self._GDALDataSet = GDALDataSet    
        self._LayeriNFO = {}

        self._LayeriNFO['Metadata'] = OGRLayer.GetMetadata_Dict()
        self._LayeriNFO['GeomType'] = dtype.OGRToGMADT(OGRLayer.GetGeomType())
        self._LayeriNFO['FeatureCount'] = OGRLayer.GetFeatureCount()
        self._LayeriNFO['Name'] = OGRLayer.GetName()

        SpatRef = OGRLayer.GetSpatialRef()
        if SpatRef is None:
            Projection = ''
        else:
            Projection = SpatRef.ExportToWkt() 
        self._LayeriNFO['Projection'] = Projection     

        self._Encoding = 'UTF-8'
            
    def _ToGDALDataSet(self):
        '''To GDAL DataSet.''' 
        return gdal.VectorTranslate(self._MEMTempPath, 
                                    self._GDALDataSet,
                                    format = 'GPKG') 
        
    # def _ToOGRDataSource(self):
    #     '''To OGR DataSource.'''
    #     _OGRDataSource = ogr.GetDriverByName('Memory').CreateDataSource('')
    #     _OGRDataSource.CopyLayer(self._GDALDataSet.GetLayer(0), self.Name)
        
    #     return _OGRDataSource
    
    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
        return self.AttributeTable._repr_html_()
    
    @property
    def _MEMTempPath(self):
        '''OGR Features. -> list'''
        return f'/vsimem/{dt.datetime.now().timestamp()}.gpkg'
    
    @cached_property
    def _OGRFeatures(self):
        '''OGR Features. -> list'''
        return list(self._GDALDataSet.GetLayer(0))

    @cached_property    
    def AttributeTable(self):
        '''Get layer attribute table. -> DataFrame'''

        # 写入属性表信息到内存（二进制）
        VirtualCSVPath = f'/vsimem/{dt.datetime.now().timestamp()}.csv'
        # VirtualCSVFile = gdal.VSIFOpenL(VirtualCSVPath, 'w')

        ## 将属性表写入虚拟文件
        gdal.VectorTranslate(VirtualCSVPath, self._GDALDataSet, format = "CSV")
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
        except:
            AT = pd.DataFrame()

        return AT
     
    def ToDataSource(self):
        '''To GMA DataSource. -> DataSource'''
        return DataSource(self._ToOGRDataSource())
  
    @cached_property
    def Name(self):
        '''Layer name. -> str'''
        return self._LayeriNFO['Name']
    
    @cached_property
    def _FieldNames(self):
        '''Layer name. -> str'''
        return list(map(str, self.FieldsInfo['Field Name']))
                
    @cached_property
    def Metadata(self):
        '''Layer metadata. -> dict'''
        return self._LayeriNFO['Metadata']
    
    @cached_property
    def GeomType(self):
        '''Geometry type. -> str'''
        return self._LayeriNFO['GeomType']
        
    @cached_property
    def FeatureCount(self):
        '''The number of feature. -> int'''
        return self._LayeriNFO['FeatureCount']
    
    @cached_property
    def Projection(self):
        '''Layer coordinate system/projection. -> str'''
        return self._LayeriNFO['Projection']
    
    @cached_property
    def Boundary(self):
        '''The left, bottom, right, and top borders of the layer. -> tuple'''
        return self._LayeriNFO['Boundary']

    @cached_property
    def FieldsInfo(self):
        '''The name, data type, precision, and width of each field. -> DataFrame'''
        
        FT = self.GetFeature(0)
       
        FieldsInfo = FT.FieldsInfo
        FieldsInfo = FieldsInfo.drop('Values', axis = 1)
        
        return FieldsInfo

    def Dissolve(self, FieldName = None):
        '''
        Dissolve features based on field values.

        Parameters
        ----------
        FieldName: str, list or None.
            The field name(s) used to merge Features! If it's None, then dissolve all features.
  
        Returns
        ----------
        Type: Layer.

        '''
        ATNames = set(self.FieldsInfo['Field Name'])
        KeepField = '","'.join(ATNames) 
        
        if FieldName is None:
            Group = ''
        else:
            FieldName = set([FieldName]) if isinstance(FieldName, str) else set(FieldName)
    
            if FieldName.issubset(ATNames) is False:
                
                raise ValueError(f'{list(FieldName - ATNames)} are not attribute table field names.')
    
            SQLField =  '","'.join(FieldName)
            Group = f'GROUP BY "{SQLField}"'
        
        MDSQL = 'ST_Union(geom)'
        SQLStatement = f'''SELECT {MDSQL} AS geom, "{KeepField}" FROM "{self.Name}" {Group}'''

        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult)
    
    def _ExecuteSQLITE(self, SQLStatement = None, GDALDataSet = None, **kwargs):
        '''gdal.DataSet -> gdal.DataSet'''
        
        GDALDataSet = self._GDALDataSet if GDALDataSet is None else GDALDataSet

        if self.Projection == '':
            Proj = None
        else:
            Proj = self.Projection
            
        Options = gdal.VectorTranslateOptions(format = 'GPKG',
                                              srcSRS = Proj, 
                                              dstSRS = Proj, 
                                              skipFailures = True,
                                              SQLDialect = "SQLITE",
                                              SQLStatement = SQLStatement,
                                              layerName = self.Name,
                                              **kwargs
                                              )

        GDALResult = gdal.VectorTranslate(self._MEMTempPath, 
                                          GDALDataSet, options = Options)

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
    
    def UpdateAttributeTable(self, NewTable):
        '''
        Update attribute table.

        Parameters
        ----------
        NewTable: DataFrame.
            New attribute table!
  
        Returns
        ----------
        Type: Layer.

        '''
        
        from .create import ReadDataFrameAsLayer
        PDGDALDataSet = ReadDataFrameAsLayer(NewTable)._GDALDataSet
        PDLayer = PDGDALDataSet.GetLayer(0)
        Name2 = PDLayer.GetName()
        
        Name1 = self.Name
        PDGDALDataSet.CopyLayer(self._GDALDataSet.GetLayer(0), Name1)
        
        SQLStatement = f'''SELECT a.geom, b.* FROM {Name1} a JOIN {Name2} b ON a.ROWID = b.ROWID'''
        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement, 
                                          GDALDataSet = PDGDALDataSet)

        return Layer(GDALResult)
            

    # def UpdateAttributeTable(self, NewTable):
    #     '''
    #     Update attribute table.

    #     Parameters
    #     ----------
    #     NewTable: DataFrame.
    #         New attribute table!
  
    #     Returns
    #     ----------
    #     Type: Layer.

    #     '''
    #     if isinstance(NewTable, pd.DataFrame) is False:
    #         raise ValueError('Please enter a pandas DataFrame!')
        
    #     NewTable = NewTable.loc[NewTable.index < self.FeatureCount].sort_index()
        
    #     RowID = ','.join([str(i) for i in NewTable.index])
    #     SQLStatement = f"""SELECT geom FROM "{self.Name}" WHERE ROWID IN ({RowID})"""
    #     SelectGDALDataSet = self._ExecuteSQLITE(SQLStatement = SQLStatement)        

    #     UpdateLayer = SelectGDALDataSet.GetLayer(0) 
    #     NewTable.reset_index(drop = True, inplace = True)
        
    #     # 为新 Layer 创建字段
    #     for n, DT in NewTable.dtypes.items():
    #         FieldDefn = ogr.FieldDefn(n, dtype.PandasToFieldDTCode(DT))
    #         UpdateLayer.CreateField(FieldDefn)

    #     # 为新 Layer 添加要素和值
    #     for i, D in NewTable.iterrows():
    #         Feature = UpdateLayer.GetFeature(i+1)
    #         for n, v in D.items():
    #             Feature.SetField(n, v)
    #         UpdateLayer.SetFeature(Feature)

    #     return Layer(UpdateLayer)
    
    @lru_cache
    def CalculateGeometry(self, Length = True, Area = True, NumPoints = True,
                          NumGeometries = True, Centroid = False, GeomCenter = False):
        '''
        Calculate geometry attribute. 

        **Optional
        ----------
        Length = bool. Default True.
            Whether to calculate the length of a line or the perimeter of a polygon.
            
        Area = bool. Default True.
            Whether to calculate the area of the polygon.
            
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
            Columns.append('Length')
            
        if Area is True:
            Select += '''ST_Area(geom) AS Area,'''  
            Columns.append('Area')
            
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
                         
        SQLStatement = f'''SELECT {Select[:-1]} FROM {self.Name}'''    

        try:
            GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
            GeometryAttribute = Layer(GDALResult).AttributeTable
        except:
            GeometryAttribute = pd.DataFrame(index = range(self.FeatureCount),
                                             columns = Columns)

        return GeometryAttribute                          

    @lru_cache
    def ToDataFrame(self, AttributeTable = True, GeometryAttribute = True, WKTGeometry = True): 
        '''
        Read vector information into a DataFrame.

        **Optional
        ----------
        AttributeTable = bool. Default True.
            Whether to export the attribute table!
            
        GeometryAttribute = bool. Default True.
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
        # self._oDS = ogr.GetDriverByName('GPKG').CreateDataSource(self._MEMTempPath)
        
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
        OGRDS = self._CheckGMALayer(MLayer)._GDALDataSet
        MLayer = OGRDS.GetLayer(0)
        
        L0 = self._GDALDataSet.GetLayer(0)
        self._CreatLayer()
        
        L0.Intersection(MLayer, self._oLayer,
                        options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES']
                        )

        return Layer(self._oDS)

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
        OGRDS = self._CheckGMALayer(MLayer)._GDALDataSet
        MLayer = OGRDS.GetLayer(0)
        
        L0 = self._GDALDataSet.GetLayer(0)
        self._CreatLayer()
        
        L0.Union(MLayer, self._oLayer,
                 options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES']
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
        OGRDS = self._CheckGMALayer(MLayer)._GDALDataSet
        MLayer = OGRDS.GetLayer(0)
        
        L0 = self._GDALDataSet.GetLayer(0)
        self._CreatLayer()
        
        L0.SymDifference(MLayer, self._oLayer,
                         options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES']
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

        F1Count = self.FeatureCount
        F2Count = MLayer.FeatureCount

        IntFeatures = []

        for r in range(F1Count):
            F1 = self.GetFeature(r)

            for n in range(F2Count):
                F2 = MLayer.GetFeature(n) 
                if F2.TestIntersection(F1):
                    IntFeatures.append(F1)
                    break

        from .create import CreateLayer
  
        NewLayer = CreateLayer(*IntFeatures,
                               Projection = self.Projection,
                               GeomType = self.GeomType)
         
        return NewLayer
    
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
                                              layerCreationOptions = VePro.VLCOptions)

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
            
        SQLStatement = f'SELECT {MDSQL} AS geom,* FROM "{self.Name}"'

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
        SH = Resolution * 0.5
        
        # 2.1 计算 X, Y 分辨率，并配置仿射变换
        if Boundary is None:
            XMin, YMin, XMax, Ymax = self.Boundary
            Transform = (XMin - SH, Resolution, 0, Ymax + SH, 0, -Resolution)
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
                                              accessMode = 'overwrite',
                                              skipFailures = True,
                                              makeValid = True)

        GDALResult = gdal.VectorTranslate(self._MEMTempPath, self._GDALDataSet, options = Options)
        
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
    
        GDALResult = gdal.VectorTranslate(self._MEMTempPath, self._GDALDataSet, options = Options)
        
        return Layer(GDALResult)    
    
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
        
        ATNames = '","'.join(self._FieldNames)
        
        SQLStatement = f'SELECT ST_Simplify(geom, {Tolerance}) AS geom, "{ATNames}" FROM "{self.Name}"'        
        
        GDALResult = self._ExecuteSQLITE(SQLStatement = SQLStatement)
        
        return Layer(GDALResult)
    
    def GetFeature(self, FID = 0):
        '''
        Get a feature.

        FID = int. Default 0.
            Feature ID. Default first feature.
            
        Returns
        ----------
        Type: Feature.  

        '''
        try:
            FT = self._OGRFeatures[FID]
        except:
            raise RuntimeError(f'Unable to read {int(FID)} feature!') from None            
    
        if FT is None:
            raise RuntimeError(f'Unable to read {int(FID)} feature!')
 
        return Feature(FT) 
        
class Feature:
    
    def __init__(self, GMAFeature):
        
        if isinstance(GMAFeature, ogr.Feature) is False:
            raise RuntimeError(f'Does not support {GMAFeature} to Feature!')  
        else:
            self._OGRFeature = GMAFeature
  
            self._OGRGeometryRef = self._OGRFeature.GetGeometryRef()
            
            if self._OGRGeometryRef is not None:
                
                if self._OGRGeometryRef.IsValid() is False: 
        
                    if 'polygon' in self.GeomType.lower():
                        self._OGRGeometryRef.CloseRings()
                    ValidGeom = self._OGRGeometryRef.MakeValid()
                    if isinstance(ValidGeom, ogr.Geometry):
                        self._OGRGeometryRef = ValidGeom 
            try:
                self._OSRSpatialReference = self._OGRGeometryRef.GetSpatialReference()
            except:
                self._OSRSpatialReference = osr.SpatialReference()
            
    def ToLayer(self):
        '''To GMA Layer!'''
        Driver = ogr.GetDriverByName('Memory')
        oDS = Driver.CreateDataSource('')
 
        OGTD = dtype.GMAToOGRCode(self.GeomType)
        OGRLayer = oDS.CreateLayer("", srs = self._OSRSpatialReference,
                                 geom_type = OGTD)
        
        for i, D in self.FieldsInfo.iterrows():
            
            # 创建字段
            FieldD = ogr.FieldDefn(D['Field Name'], D['Data Type Code'])
            FieldD.SetPrecision(D['Precision'])
            FieldD.SetWidth(D['Width'])

            # 添加字段到 Layer
            OGRLayer.CreateField(FieldD)
            
        OGRLayer.CreateFeature(self._OGRFeature)

        return Layer(OGRLayer)

    @cached_property
    def Fields(self):
        '''Feature attribute table fields.'''
        return self._OGRFeature.items()
    
    @cached_property
    def FID(self):
        '''Feature ID.'''
        return max([0, self._OGRFeature.GetFID()])

    @cached_property
    def FieldsInfo(self):
        '''Feature attribute table fields info.'''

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

    @cached_property
    def Projection(self):
        '''Feature projection.'''
        return self._OSRSpatialReference.ExportToWkt()
    
    @cached_property
    def GeomType(self):
        '''Geometry type name.'''    
        return dtype.OGRToGMADT(self._OGRGeometryRef.GetGeometryName())
    
    @cached_property
    def GeomPoints(self):
        '''Geometric points.'''
        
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
        '''2-dimensional folding point.'''
        GeomsP = self._ELEGeometry()
        P2D = sum(GeomsP, [])
        return P2D
    
    @cached_property
    def Boundary(self):
        '''The left, bottom, right, and top borders of the Feature.'''
        Points2D = self.Points2D
        Left, Bottom = np.min(Points2D, axis = 0)[:2]
        Right, Top = np.max(Points2D, axis = 0)[:2]
        return Left, Bottom, Right, Top
        
    @cached_property
    def GeometricCenter(self):
        '''Geometric center of the Feature.'''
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
        
        Parameters
        ----------
        NewProj: str or int.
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

    @cached_property
    def GeometryCount(self):
        '''The number of geometry.'''
        return self._OGRGeometryRef.GetGeometryCount()
                  
    @cached_property
    def Area(self):
        '''The area of the feature (current coordinate system unit).'''
        GeometryCount =  self._OGRGeometryRef.GetGeometryCount()
        if GeometryCount == 0:
            A = self._OGRGeometryRef.Area()
        elif GeometryCount == 1:
            A = self._OGRGeometryRef.Boundary().Area()
        else: 
            A = sum([self._OGRGeometryRef.GetGeometryRef(i).Area()
                     for i in range(GeometryCount)])       
        return A
    
    @cached_property
    def Length(self):
        '''The length of the feature (current coordinate system unit).'''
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

