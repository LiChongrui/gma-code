# -*- coding: utf-8 -*-

from ..core.iplib import ogr, osr, gdal, pd, np, io
from ..core import dtype, check
from ..spat.spatref import SpatialReference
from ..format.driver import VEFORProcessing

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

        self._ATableChangeInfo = None
        
    def GetAttributeTable(self, Encoding = 'UTF-8'):
        '''Get layer attribute table.'''

        ## 读取属性表信息到内存（二进制）
        VirtualCSVPath = "/vsimem/output.csv"
        VirtualCSVFile = gdal.VSIFOpenL(VirtualCSVPath, 'w')

        # 使用GDAL将矢量数据写入虚拟CSV文件
        gdal.VectorTranslate(VirtualCSVPath, self._ToGDALDataSet(), format = "CSV")
        gdal.VSIFCloseL(VirtualCSVFile)
        # 关闭第一次转换内容

        # 重新读取
        VirtualCSVFile = gdal.VSIFOpenL(VirtualCSVPath, 'r')
        gdal.VSIFSeekL(VirtualCSVFile, 0, 2)  # 将文件指针移动到文件末尾
        FileSize = gdal.VSIFTellL(VirtualCSVFile)  # 获取当前文件指针位置
        gdal.VSIFSeekL(VirtualCSVFile, 0, 0)  # 将文件指针移动到文件开头
        
        ATIO = gdal.VSIFReadL(1, FileSize, VirtualCSVFile)
        DataBytes = bytes(ATIO).decode(Encoding)
        gdal.VSIFCloseL(VirtualCSVFile)
        
        # 使用Pandas读取bytes数据
        self._AT = pd.read_csv(io.StringIO(DataBytes))

        return self._AT
     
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
    
    @property
    def AttributeTable(self):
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
            
        self._AT = AT.astype(FieldsTypes)

        self._ATableChangeInfo = pd.DataFrame(np.zeros(self._AT.shape, dtype = bool),
                                              columns = self._AT.columns,
                                              index = self._AT.index)
        
        return self._AT

    def MergeBy(self, FieldName):
        '''
        Merge features based on field values.

        Parameters
        ----------
        FieldName: str or list.
            The field name(s) used to merge Features!
  
        Returns
        ----------
        Type: Layer.

        '''
        AttributeTable = self.AttributeTable

        GroupBy = AttributeTable.groupby(FieldName)
        Groups = [list(v) for v in GroupBy.groups.values()]

        # 添加 NaN 行
        NaN = [list(set(range(len(AttributeTable))) - set(sum(Groups,[])))]
        if NaN != [[]]:
            Groups = Groups + NaN

        Features = []

        for IDs in Groups:
            
            NewFT = self.GetFeature(IDs[0])
            for i in IDs[1:]:
                NewFT = NewFT.Union(self.GetFeature(i))

            Features.append(NewFT)
            
        from .create import CreateLayer
  
        NewLayer = CreateLayer(*Features,
                               Projection = self.Projection,
                               GeomType = self.GeomType)
         
        return NewLayer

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
        if isinstance(NewTable, pd.DataFrame) is False:
            raise ValueError('Please enter a pandas DataFrame!')
        
        # 需要更新的 ogr 图层
        UpdateLayer = self._OGRDataSource.GetLayer(0)

        # 保证 DataFrame 和 Layer 同行
        NewTable = NewTable[:min([self.FeatureCount, len(NewTable)])]
        NewTable.reset_index(drop = True, inplace = True)

        # 删除所有字段
        LayerDefn = UpdateLayer.GetLayerDefn()
        FieldsCount = LayerDefn.GetFieldCount()
        for i in range(FieldsCount-1, -1, -1):
            UpdateLayer.DeleteField(i)

        # 为新 Layer 创建字段
        DTypes = [dtype.PandasToFieldDTCode(dt) for dt in NewTable.dtypes]
        for i, n in enumerate(NewTable.columns):
            
            FieldDefn = ogr.FieldDefn(n, DTypes[i])
            
            UpdateLayer.CreateField(FieldDefn)

        # 为新 Layer 添加要素和值
        for i, D in NewTable.iterrows():

            Feature = UpdateLayer.GetFeature(i)

            for n, v in D.items():
                Feature.SetField(n, v)

            UpdateLayer.SetFeature(Feature)        

        return Layer(UpdateLayer)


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
        
        MLayer = self._CheckGMALayer(MLayer) # ._OGRDataSource.GetLayer(0)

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

        oDS = ogr.GetDriverByName(VePro.Format).CreateDataSource(Output)
        
        SaveLayer = self._OGRDataSource.GetLayer(0) 
  
        oDS.CopyLayer(SaveLayer, self.Name)
        
        del oDS
        
    def ToDataSet(self, Resolution = 1, Attribute = None, Boundary = None, NoData = None):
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
        OGRLayer = self._OGRDataSource.GetLayer(0)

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
        '''
        Get a feature.

        FID = int. Default 0.
            Feature ID. Default first feature.
            
        Returns
        ----------
        Type: Feature.  

        '''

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

    @property
    def Fields(self):
        '''Feature attribute table fields.'''
        return self._OGRFeature.items()
    
    @property
    def FID(self):
        '''Feature ID.'''
        return max([0, self._OGRFeature.GetFID()])

    @property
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

    @property
    def Projection(self):
        '''Feature projection.'''
        return self._OSRSpatialReference.ExportToWkt()
    
    @property
    def GeomType(self):
        '''Geometry type name.'''    
        return dtype.OGRToGMADT(self._OGRGeometryRef.GetGeometryName())
    
    @property
    def GeomPoints(self):
        '''Geometric points.'''
        
        GeomJson = self._OGRGeometryRef.ExportToJson()
        if GeomJson is None:
            return []
   
        GeomDict = eval(self._OGRGeometryRef.ExportToJson())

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

    @property
    def GeometryCount(self):
        '''The number of geometry.'''
        return self._OGRGeometryRef.GetGeometryCount()
                  
    @property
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
    
    @property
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

