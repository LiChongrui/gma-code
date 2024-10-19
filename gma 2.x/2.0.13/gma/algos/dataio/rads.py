# -*- coding: utf-8 -*-
from . import dtype

from .warp import Warp, Translate
from .base import (_gdal, BaseDataSet,  DatasetIONumPy, cached_property, Iterable, 
                   pd, np, check, LoadJson)
from .utils import _MEMTempPath, GetResolution
from .spatref import SpatialReference

class DataSet: 
    '''Raster data set.'''

    def __init__(self, GMADataSet):
        
        if isinstance(GMADataSet, DataSet):
            self._dataset = GMADataSet._dataset
        elif isinstance(GMADataSet, BaseDataSet):
            self._dataset = GMADataSet
        else:
            raise RuntimeError(f'Does not support {GMADataSet} to DataSet!')
        
        self._numpy_data = None
        
        ### 这两个驱动在转换时有问题！！
        # if self.Driver in ['NUMPY', 'MEM']:
        #     self._to_gtiff_dataset_(True)
         
    def AlgebraicCalculus(self, AggFunOrExp = 'np.int32(GDS)'):
        '''
        Perform algebraic operations on DataSet.
            
        **Optional
        ----------
        AggFunOrExp = str||def. Default 'np.int32(GDS)'.

            Calculate functions or expressions. Among them:
                
            GDS: The entire raster dataset;
            GBi: The band, i is the band number, starting from 1.
            
            Supports all NumPy functions.

        Returns
        ----------
        Type: DataSet.        
        '''
        return self._expression_(AggFunOrExp)  
    
    @cached_property
    def Bands(self):
        '''The number of raster bands.--> int'''
        return _gdal.Dataset_RasterCount_get(self._dataset)
    
    @cached_property
    def Boundary(self):
        '''Boundary.--> tuple'''
        
        GEOT = self.GeoTransform
        C = self.Columns
        R = self.Rows
        Boundary = (GEOT[0], GEOT[3] + GEOT[-1] * R,
                    GEOT[0] + GEOT[1] * C, GEOT[3])
        
        return Boundary
    
    def Clip(self, MLayer, **kwargs):
        '''
        Clip off areas that are not covered by the method layer.
        
        Parameters
        ----------
        MLayer: Layer.
            An GMA Layer!
               
        Returns
        ----------
        Type: DataSet.  

        '''
        from .veds import Layer

        if isinstance(MLayer, Layer) is False:
            raise RuntimeError(f'{MLayer} is not a GMA Layer!')
        
        if self.NoData is not None:
            NoData = check.ValueType(self.NoData, 'real')
        else:
            NoData = dtype.GetDefaultNoDataValue(self.DataType)
            
        if self.Driver in ['NUMPY', 'MEM']:
            self._to_gtiff_dataset_(True)

        BaseResult = Warp(self._dataset, _MEMTempPath(), 
                          dstNodata = NoData,
                          cropToCutline = True,
                          cutlineDSName = MLayer._dataset_link,
                          cutlineLayer = MLayer.Name, 
                          **kwargs)     
        
        return DataSet(BaseResult)

    @cached_property
    def Columns(self):
        '''Raster columns (X).--> int'''
        return _gdal.Dataset_RasterXSize_get(self._dataset)
    
    def ComputeStatistics(self):
        '''
        Calculate statistics.
        
        Includes Max, Min, Mean, and Std Deviation (NoData is not counted).
    
        Returns
        ----------
        Type: DataFrame.        

        '''
        CName = ['Min', 'Max', 'Mean', 'Std']
        Stats = pd.DataFrame(columns = CName)

        for b in range(1, self.Bands + 1):
            
            Band = _gdal.Dataset_GetRasterBand(self._dataset, b)
            Statistics = _gdal.Band_ComputeStatistics(Band, False)

            Stats.loc[f'Band_{b}', CName] = Statistics

        return Stats     
    
    @cached_property
    def DataType(self):
        '''Raster data type.--> str'''
        if self.Bands == 0:
            return 'Byte'
        Band = self._dataset.get_band(1)
        return Band.datatype
    
    @cached_property
    def Driver(self):
        '''Raster format.--> str'''
        Driver = _gdal.Dataset_GetDriver(self._dataset)
        return _gdal.Driver_ShortName_get(Driver)
    
    @property
    def Extent(self):
        '''Extent Layer.--> Layer'''
        Left, Bottom, Right, Top = self.Boundary
        PNumber = 500
        Bou = np.linspace([[Left, Top], [Left, Bottom], [Right, Bottom], [Right, Top]], 
                          [[Left, Bottom], [Right, Bottom], [Right, Top], [Left, Top]], 
                          PNumber, 
                          endpoint = False, axis = 1)
        
        from .create import CreateFeature
        ExtentFT = CreateFeature(np.concatenate(Bou).tolist(),
                                 GeomType = 'Polygon',
                                 Proj = self.SpatRef)
        
        return ExtentFT.ToLayer()
    
    @cached_property
    def GeoTransform(self):
        '''Affine transformation.--> tuple'''
        return _gdal.Dataset_GetGeoTransform(self._dataset)
    
    def GenLonLat(self):
        GeoT = self.GeoTransform
        Rows, Columns = self.Rows, self.Columns
    
        Result = np.zeros((2, Rows, Columns), dtype = np.float32)
        Result[0] = np.atleast_2d(np.arange(Columns) * GeoT[1] + GeoT[0]).repeat(Rows, axis = 0)
        Result[1] = np.atleast_2d(np.arange(Rows) * GeoT[5] + GeoT[3]).T.repeat(Columns, axis = 1)
        
        from .spatref import CoordinateTransformation
        from .base import OpenNumPyArray
        
        if self.SpatRef.Type == 'Geographic':
            pass
        else: # 进行坐标转换
            Result = Result.reshape(2, (Rows * Columns)).T
            Tran = CoordinateTransformation(self.SpatRef, 'WGS84')
            Result = np.array(Tran.TransformPoints(Result))[:, :2]
            Result = Result.T.reshape(2, Rows, Columns)
    
        BaseDataSet = OpenNumPyArray(Result, True) 
        
        BaseDataSet.set_spat_ref(self.SpatRef._spat_ref)
        BaseDataSet.set_geo_transform(GeoT)

        return DataSet(BaseDataSet)
    
    def GetColorTable(self, Band = 1):
        '''
        Get color table of the band.
    
        **Optional
        ----------
        Band = int. Default 1.
            Number of the element calculation band. Start with 1.
        
        Returns
        ----------
        Type: dict({Value:[R, G, B, A]}).        

        '''
        if self.Bands == 0:
            return {}
        
        if isinstance(Band, np.ndarray):
            if Band.size == 1:
                Band = int(Band)
    
        # Band = check.ValueType(Band, 'int')
        
        # if Band < 1 or Band > self.Bands:
        #     BandLimit = f'1 ~ {self.Bands}'
        #     raise ValueError(f'Accepted band serial number: {BandLimit}! Set value: {Band}!')   

        BandShaw = _gdal.Dataset_GetRasterBand(self._dataset, Band)
        
        CTable = _gdal.Band_GetColorTable(BandShaw)
        if CTable is None:
            return {}
        
        Count = _gdal.ColorTable_GetCount(CTable)
        
        ColorTable = {i:tuple(_gdal.ColorTable_GetColorEntry(CTable, i)) for i in range(Count)}

        return ColorTable
    
    @cached_property
    def Info(self):
        '''Raster information.--> DataFrame'''
        Info = pd.DataFrame()
        Info.columns.name = 'Item'

        # Base
        Info.loc['Name', 'Value'] = self.Name
        
        # Raster
        Info.loc['Bands', 'Value'] = self.Bands
        Info.loc['Rows', 'Value'] = self.Rows
        Info.loc['Columns', 'Value'] = self.Columns 
        Info.loc['Resolution', 'Value'] = self.Resolution
        Info.loc['GeoTransform', 'Value'] = self.GeoTransform
        
        Info.loc['Driver', 'Value'] = self.Driver
        Info.loc['Data Type', 'Value'] = self.DataType
        
        Info.loc['NoData', 'Value'] = self.NoData

        GDALInfo = self.Metadata
        def _GetCOMP(DictInfo):
            Comp = DictInfo.get('IMAGE_STRUCTURE', 
                                {}).get('COMPRESSION', '')
            return Comp
        Comp = _GetCOMP(GDALInfo)
        if Comp == '':
            MDBands = GDALInfo.get('bands', [])
            for bmd in MDBands:
                Comp = _GetCOMP(bmd)
                if Comp != '':
                    break
        Info.loc['Compression', 'Value'] = Comp

        Info.loc['Boundary', 'Value'] = self.Boundary

        Info.loc['Spatial Reference', 'Value'] = self.SpatRef.Name
        
        if self.GetColorTable():
            Info.loc['Color Table', 'Value'] = True
        else:
            Info.loc['Color Table', 'Value'] = False
        
        return Info
    
    @cached_property
    def Metadata(self):
        '''Metadata.--> dict'''
        return self._dataset.metadata

    @cached_property
    def Name(self):
        '''Raster Name.--> str'''
        return self._dataset.name
    
    @cached_property
    def NoData(self):
        '''Raster nodata values.--> float'''
        if self.Bands == 0:
            return dtype.GetDefaultNoDataValue(self.DataType)
        
        Band = _gdal.Dataset_GetRasterBand(self._dataset, 1)

        return _gdal.Band_GetNoDataValue(Band)
    
    def Preview(self, **kwargs):
        '''
        Preview DataSet.
        
        **Optional
        ----------    
        **kwargs:
            Optional parameter inherited from gma.map.plot.MapFrame.AddDataSetDiscrete.
        
        Returns
        ----------
        Type: <gma.map.dataset.PlotDataSet>.         
        
        '''
        
        from ...map import plot

        MapF = plot.MapFrame(BaseMapProj = self.SpatRef)

        PD = MapF.AddDataSetDiscrete(self, **kwargs)
        
        return PD    
    
    @cached_property
    def Projection(self):
        '''Raster coordinate system/projection.--> str'''
        return _gdal.Dataset_GetProjection(self._dataset) 
    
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
        Type: DataSet.
        
        '''     
        OutProj = SpatialReference(NewProj).Export()   
        
        if self.Projection == '':
            TFO = ['SRC_METHOD=NO_GEOTRANSFORM']
        else:
            TFO = []
            
        if self.Driver in ['NUMPY', 'MEM']:
            self._to_gtiff_dataset_(True)

        BaseResult = Warp(self._dataset, _MEMTempPath(), 
                          dstSRS = OutProj,
                          transformerOptions = TFO)
            
        return DataSet(BaseResult)
    
    def Resample(self, Resolution, Method = 'Nearest'):       
        '''
        Change the spatial resolution of the DataSet.

        Parameters
        ----------
        Resolution: float or list.
            Resampling resolution(X, Y).
    
        **Optional
        ----------
        Method = str. Default 'Nearest'.
            Resampling method. Supported resampling methods include: 
                
            'Nearest', 'Bilinear', 'Cubic', 'CubicSpline', 'Lanczos',
            'Average', 'RMS', 'Mode'.       
        
        Returns
        ----------
        Type: Layer.        

        '''

        ResolutionX, ResolutionY = GetResolution(Resolution)
  
        Method = dtype.ResampleMethod[Method]
        
        # if self.Driver in ['NUMPY', 'MEM']:
        #     self._to_gtiff_dataset_(True)

        BaseResult = Translate(self._dataset, _MEMTempPath(), 
                              xRes = ResolutionX, yRes = ResolutionY,
                              resampleAlg = Method)
        
        return DataSet(BaseResult)
    
    @cached_property
    def Resolution(self):  
        '''X, Y resolution.--> tuple'''
        GTF = self.GeoTransform
        return GTF[1], abs(GTF[-1])
    
    @cached_property
    def Rows(self):
        '''Raster rows (Y).--> int'''
        return _gdal.Dataset_RasterYSize_get(self._dataset)    
    
    def SaveAs(self, Output, Format = 'GTiff', **kwargs):
        '''
        Save DataSet as a raster file.

        Parameters
        ----------
        Output: str.
            The output raster file path.
            
        **Optional
        ----------
        Format = str. Default 'GTiff'.
            Output file format. For other formats, see rasp.ToOtherFormat.    

        '''
        from ..format.get import GetRasterFormat
        RaFormat = GetRasterFormat(Format)
        # Output = check.ParentPath(Output, RaFormat.Format)
        
        if 'format' in kwargs:
            kwargs.pop('format')
           
        if 'creationOptions' in kwargs:
            kwargs.pop('creationOptions')    

        Translate(self._dataset, Output, format = RaFormat.Format,
                  creationOptions = RaFormat.RCOptions,
                  **kwargs
                  )
        
    @property
    def SpatRef(self):
        '''Spatial Reference. -> SpatialReference'''

        return SpatialReference(_gdal.Dataset_GetSpatialRef(self._dataset))
    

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
        
        if (TopRow == LeftColumn == 0) and (RowSize == ColumnSize == BandList == None) and \
            (self._numpy_data is not None): 
                BufArray = self._numpy_data
        else:
            BufArray = self._get_numpy_array_(TopRow, LeftColumn, RowSize, ColumnSize, BandList)
            if self._numpy_data is None:
                self._numpy_data = BufArray
                
        ## 为了使单波段时返回二维数组    
        # if BufArray.ndim == 3 and BufArray.shape[0] == 1:
        #     BufArray = BufArray[0]

        return BufArray
        
    def ToLayer(self, FieldName = 'Value', TranBand = 1, GeomType = None):
        '''
        Translate DataSet to Layer!
        
        **Optional
        ----------
        FieldName = str. Default 'Value'.
            The name of the output vector field.
    
        TranBand = int. Default 1.
            Number of the element calculation band. Start with 1.
            
        GeomType = str. Default None.
            Geometry type! Can be 'Point', 'MultiPoint', 'Line', 'MultiLine', 
            'MultiPolygon' or 'Polygon'. The default (None) is the automatic geometry type.
        
        Returns
        ----------
        Type: Layer.          

        '''
        from .create import CreateLayer
        from .base import BaseFieldDefn, FPolygonize
        
        FieldName = str(FieldName)

        if TranBand > self.Bands:
            raise ValueError(f'The maximum value of the conversion band is {self.Bands}!')
        
        oDS = CreateLayer(Name = f"{self.Name}_{TranBand}", 
                          Proj = self.SpatRef,
                          GeomType = GeomType)

        TranB = self._dataset.get_band(TranBand)
        MaskBand = TranB.get_mask_band()
        
        f_tc = dtype.GetFieldDataTypeCode(self.DataType)
        oFieldID = BaseFieldDefn(FieldName, f_tc) 
        oDS._layer.set_field(oFieldID)

        FPolygonize(TranB, MaskBand, oDS._layer, 0)
        
        return oDS
    
    def _clear_caches_(self):
        '''Clear cache results.'''
        
        for attr_name, attr_value in self.__class__.__dict__.items():
            if isinstance(attr_value, cached_property):
                if hasattr(self, attr_name):
                    delattr(self, attr_name)

    @cached_property
    def _dataset_link(self):
        '''DataSet path link.--> str'''

        return _gdal.MajorObject_GetDescription(self._dataset)
    
    def _get_numpy_array_(self, TopRow = 0, LeftColumn = 0, RowSize = None, ColumnSize = None, BandList = None):
        '''Get NumPy array.'''
        
        Rows = self.Rows
        Columns = self.Columns
        
        TopRow = min([check.ValueType(TopRow, 'int'), Rows])
        LeftColumn = min([check.ValueType(LeftColumn, 'int'), Columns])
        
        if RowSize is None:
            RowSize = Rows - TopRow
        else:
            RowSize = check.ValueType(RowSize, 'pint')
        RowSize = min([RowSize, Rows - TopRow])  
            
        if ColumnSize is None:
            ColumnSize = Columns - LeftColumn
        else:
            ColumnSize = check.ValueType(ColumnSize, 'pint')
        ColumnSize = min([ColumnSize, Columns - LeftColumn])
               
        if BandList is None:
            BandListN = list(range(1, self.Bands + 1))
        else:
            if isinstance(BandList, Iterable) is False:
                BandList = [BandList]
                
            Bands = list(range(1, self.Bands + 1))
            
            BandListN = [b for b in BandList if b in Bands]
            
            if BandListN == []:
                raise ValueError(f'All values are not in the allowed '
                                 f'frequency band 1~{self.Bands}!')
                     
        if (len(BandListN) <= 0) or (RowSize <= 0) or (ColumnSize <= 0):
            raise RuntimeError('NumPy array size is 0!')
                        
        NumPyDT = dtype.RasterToNumpyDataType(self.DataType)
        BufArray = np.empty((len(BandListN), RowSize, ColumnSize), dtype = NumPyDT)

        BufType = dtype.GetRasterDataTypeCode(self.DataType)

        if DatasetIONumPy(self._dataset, 0, LeftColumn, TopRow, ColumnSize, 
                          RowSize, BufArray, BufType, 0, band_list = BandListN) != 0:
            
            raise RuntimeError(_gdal.GetLastErrorMsg())
       
        return BufArray
    
    def _to_numpy_dataset_(self, Inplace = False):
        '''Change DataSet to NUMPY driver!'''
 
        from .create import CreateDataSetBase
        
        NumPyArray = self.ToArray()
        
        GmaDataSetBase = CreateDataSetBase(NumPyArray, 
                                           Projection = self.Projection, 
                                           Transform = self.GeoTransform,
                                           NoData = self.NoData, 
                                           DataType = self.DataType, 
                                           ComputeStatistics = False,
                                           Metadata = self.Metadata)
        
        if Inplace:
            self.__del__()
            
            ## 更新结果
            self._dataset = GmaDataSetBase
            self._clear_caches_()  
            self._numpy_data = NumPyArray
            return self
        else:
            return DataSet(GmaDataSetBase)        
  
    def _to_gtiff_dataset_(self, Inplace = False):        
        '''Change DataSet to GTiff driver!'''
        GmaDataSetBase = Translate(self._dataset, _MEMTempPath())
        if Inplace:
            self.__del__()
            ## 更新结果
            self._dataset = GmaDataSetBase
            self._clear_caches_()  
            return self 
        else: 
            return DataSet(GmaDataSetBase)

    @cached_property        
    def _shape(self):
        '''Shape of DataSet!'''
        
        return (self.Bands, self.Rows, self.Columns)
        
    def _norm_mdataset_(self, MDataSet):
        '''Normalize the MDataSet array by referencing the self.'''
        
        if isinstance(MDataSet, DataSet) is False:
            raise RuntimeError(f'{MDataSet} is not a gma DataSet!')
    
        #############################################################
        # NUMPY 驱动 Warp 函数异常！！
        if self.Driver in ['NUMPY', 'MEM']:
            GmaDataSetNew = self._to_gtiff_dataset_()
        else:
            GmaDataSetNew = self
            
        if MDataSet.Driver in ['NUMPY', 'MEM']:
            MDataSetNew = MDataSet._to_gtiff_dataset_()
        else:
            MDataSetNew = MDataSet 
        #############################################################       
        MNoData = MDataSet.NoData
        if MNoData is None:
            MNoData = dtype.GetDefaultNoDataValue(MDataSet.DataType)
            
        NoData = GmaDataSetNew.NoData
        if NoData is None:
            NoData = dtype.GetDefaultNoDataValue(GmaDataSetNew.DataType) 

        if (GmaDataSetNew.SpatRef != MDataSetNew.SpatRef):
            MDataSetNew_Temp = MDataSetNew.Reproject(self.Projection)
            if id(MDataSetNew_Temp) != id(MDataSet):
                del MDataSetNew            
            MDataSetNew = MDataSetNew_Temp

        GmaWarpOpts = {}   
        MWarpOpts = {}       
        Resolution = GmaDataSetNew.Resolution
        if (GmaDataSetNew.SpatRef != MDataSetNew.SpatRef) or \
            (MDataSetNew.Resolution != GmaDataSetNew.Resolution):  
            MWarpOpts['xRes'] = Resolution[0]
            MWarpOpts['yRes'] = Resolution[1]

        ### 用两组栅格的最大范围重建数据   
        MBoundary = MDataSetNew.Boundary
        Boundary = GmaDataSetNew.Boundary
        
        if MBoundary != Boundary:
            outputBounds = [max(MBoundary[0], Boundary[0]),
                            max(MBoundary[1], Boundary[1]),
                            min(MBoundary[2], Boundary[2]),
                            min(MBoundary[3], Boundary[3])]
            # 处理MDataSet 
            if outputBounds != list(MBoundary):
                MWarpOpts['outputBounds'] = outputBounds
            # 处理 self    
            if outputBounds != list(Boundary):
                GmaWarpOpts['outputBounds'] = outputBounds
        
        if GmaWarpOpts:
            GmaWarpOpts['dstNodata'] = NoData
            GmaDataSetBase = Warp(GmaDataSetNew._dataset, _MEMTempPath(), **GmaWarpOpts)
            GmaDataSet = DataSet(GmaDataSetBase)
        else:
            GmaDataSet = GmaDataSetNew
            
        if MWarpOpts:
            MWarpOpts['dstNodata'] = MNoData
            MDataSetBase = Warp(MDataSetNew._dataset, _MEMTempPath(), **MWarpOpts)
            MDataSet = DataSet(MDataSetBase)
        else:
            MDataSet = MDataSetNew                

        if id(GmaDataSet) != id(GmaDataSetNew):
            del GmaDataSetNew
        if id(MDataSet) != id(MDataSetNew):
            del MDataSetNew

        return (GmaDataSet, MDataSet)
    
    def _math_(self, MDataSet, Method = '+'):
        '''math exp.'''
        from .create import CreateDataSet
        
        if isinstance(MDataSet, (int, float, np.ndarray)):
            m_np_array = MDataSet
            self_np_array = self.ToArray()    
                
            MNoData = None
            NoData = self.NoData
            GeoTransform = self.GeoTransform
            DataType = self.DataType
        else:
            id0 = id(MDataSet)
            GmaDataSet, MDataSet = self._norm_mdataset_(MDataSet)

            m_np_array = MDataSet.ToArray()
            self_np_array = GmaDataSet.ToArray()

            if m_np_array.shape != self_np_array.shape:
                _, row_min, col_min = np.min([m_np_array.shape, self_np_array.shape], axis = 0)
                m_np_array = m_np_array[:, :row_min, :col_min]
                self_np_array = self_np_array[:, :row_min, :col_min]

            MNoData = MDataSet.NoData
            NoData = GmaDataSet.NoData
            DataType = GmaDataSet.DataType
            GeoTransform = GmaDataSet.GeoTransform
            
            ## 销毁中间数据
            if id(self) != id(GmaDataSet):
                del GmaDataSet
            if id(MDataSet) != id0:
                del MDataSet

        if Method == '**' and DataType in ['UInt16', 'Int16', 'UInt32', 'Int32']:
            self_np_array = self_np_array.astype(np.float32)
            
        result = eval(f'self_np_array {Method} m_np_array')
        
        if Method in ['<', '<=', '>', '>=', '==', '!=']:
            result = result.astype(np.int8)
            NoData = 0 

        # 处理 NoData
        OutNoData = NoData if NoData is not None else MNoData if MNoData is not None else None
        if OutNoData is not None:
            nodata_loc = (self_np_array == NoData) | (m_np_array == MNoData)
            result[nodata_loc] = OutNoData

        NewDataset = CreateDataSet(result, 
                                   Projection = self.Projection, 
                                   Transform = GeoTransform,
                                   NoData = OutNoData, 
                                   Format = None,
                                   ComputeStatistics = False)

        return NewDataset
    
    def _expression_(self, AggFunOrExp = 'np.int(GDS)'):
        '''Calculate data using expressions. -> DataSet'''
        
        from .create import CreateDataSet

        UsePars = {}
        if isinstance(AggFunOrExp, str) is False:
            AggFunPars = AggFunOrExp.__code__.co_varnames
            if 'GDS' in AggFunPars:
                GDS = self.ToArray()                  
                UsePars['GDS'] = GDS
                
            for i in range(1, self.Bands + 1):
                GBi = f'GB{i}'
                if GBi in AggFunPars:
                    UsePars[GBi] = self.ToArray(BandList = [i])
            result = AggFunOrExp(**UsePars)  
        else:
            if 'GDS' in AggFunOrExp:
                GDS = self.ToArray()   
                UsePars['GDS'] = GDS
 
            for i in range(1, self.Bands + 1):
                GBi = f'GB{i}'
                if GBi in AggFunOrExp:
                    UsePars[GBi] = self.ToArray(BandList=[i])
            result = eval(AggFunOrExp)
            
        ## 掩膜 NoData   
        if self.NoData is not None:         
            if 'GDS' in UsePars:
                result[UsePars['GDS'] == self.NoData] = self.NoData
            else:    
                for i in range(1, self.Bands + 1):
                    GBi = UsePars.get(f'GB{i}')
                    if isinstance(GBi, np.ndarray):
                        result[GBi == self.NoData] = self.NoData
                        break

        NewDataset = CreateDataSet(result, 
                                   Projection = self.Projection, 
                                   Transform = self.GeoTransform,
                                   NoData = self.NoData, 
                                   Format = None,
                                   ComputeStatistics = False)
        
        return NewDataset        
        
    def __add__(self, MDataSet):
        '''DataSet + MDataSet. -> DataSet'''  
        return self._math_(MDataSet, Method = '+')
    
    def __sub__(self, MDataSet):
        '''DataSet - MDataSet. -> DataSet'''
        return self._math_(MDataSet, Method = '-')
    
    def __mul__(self, MDataSet):
        '''DataSet * MDataSet. -> DataSet'''
        return self._math_(MDataSet, Method = '*')
    
    def __truediv__(self, MDataSet):
        '''DataSet / MDataSet. -> DataSet'''
        return self._math_(MDataSet, Method = '/')   
    
    def __floordiv__(self, MDataSet):
        '''DataSet // MDataSet. -> DataSet'''
        return self._math_(MDataSet, Method = '//')        

    def __mod__(self, MDataSet):
        '''DataSet % MDataSet. -> DataSet'''
        return self._math_(MDataSet, Method = '%')  

    def __pow__(self, MDataSet):
        '''DataSet ** MDataSet. -> DataSet'''
        return self._math_(MDataSet, Method = '**')  
    
    def __lshift__(self, MDataSet):
        '''DataSet << MDataSet. -> DataSet'''
        return self._math_(MDataSet, Method = '<<')  

    def __rshift__(self, MDataSet):
        '''DataSet >> MDataSet. -> DataSet'''
        return self._math_(MDataSet, Method = '>>')      

    def __and__(self, MDataSet):
        '''DataSet & MDataSet. -> DataSet'''
        return self._math_(MDataSet, Method = '&')  
    
    def __xor__(self, MDataSet):
        '''DataSet ^ MDataSet. -> DataSet'''
        return self._math_(MDataSet, Method = '^')  
    
    def __or__(self, MDataSet):
        '''DataSet | MDataSet. -> DataSet'''
        return self._math_(MDataSet, Method = '|')  

    def __lt__(self, MDataSet):
        '''DataSet < MDataSet. -> DataSet'''
        return self._math_(MDataSet, Method = '<')  
    
    def __le__(self, MDataSet):
        '''DataSet <= MDataSet. -> DataSet'''
        return self._math_(MDataSet, Method = '<=')  

    def __eq__(self, MDataSet):
        '''DataSet == MDataSet. -> DataSet'''
        return self._math_(MDataSet, Method = '==')  
    
    def __ne__(self, MDataSet):
        '''DataSet != MDataSet. -> DataSet'''
        return self._math_(MDataSet, Method = '!=')  
    
    def __gt__(self, MDataSet):
        '''DataSet > MDataSet. -> DataSet'''
        return self._math_(MDataSet, Method = '>')  
    
    def __ge__(self, MDataSet):
        '''DataSet >= MDataSet. -> DataSet'''
        return self._math_(MDataSet, Method = '>=')  
    
    def __iter__(self):
        for i in range(self.Bands):
            yield self[i]
            
    def __len__(self):
        '''Len of DataSet. -> int'''
        return self.Bands
    
    def __getitem__(self, Indices):
        '''Sclice[Bands, Rows, Columns] DataSet. -> DataSet'''
        
        def _GetBandInd(Ind):
            '''获取 波段切片'''
            BandsList = list(range(self.Bands))
            if isinstance(Ind, slice):
                Ind = BandsList[Ind]
            elif isinstance(Ind, Iterable):
                Ind = list(Ind)
            else:
                Ind = [Ind]
            Bands = [B + 1 for B in Ind if B in BandsList]
            return Bands
            
        def _GetRowOrColumnInd(Ind, MaxNum):
            '''获取 行切片'''
            if isinstance(Ind, slice) is False:
                raise TypeError(r'{Ind} must be slice!')

            ST = Ind.start
            EN = Ind.stop
            Start = 0 if ST is None else min([ST, MaxNum])
            Stop = MaxNum if EN is None else min([EN, MaxNum])
            Width = Stop - Start
            
            if Width == 0:
                raise TypeError('The output is empty!')
            
            return Start, Width

        if isinstance(Indices, tuple) is False:
            Bands = _GetBandInd(Indices)
            srcWin = None
        else:
            Bands = _GetBandInd(Indices[0])
            if len(Indices) == 2:
                top_y, height = _GetRowOrColumnInd(Indices[1], self.Rows)
                left_x, width = _GetRowOrColumnInd(slice(None, None), self.Columns)
            else:
                top_y, height = _GetRowOrColumnInd(Indices[1], self.Rows)
                left_x, width = _GetRowOrColumnInd(Indices[2], self.Columns)
            srcWin = [left_x, top_y, width, height]

        if Bands:
            BaseResult = Translate(self._dataset, _MEMTempPath(), 
                                   bandList = Bands,
                                   srcWin = srcWin)
            
            return DataSet(BaseResult)
        else:
            raise TypeError('The output is empty!')

    def __str__(self):  
        return f'<DataSet:{self.Name}>'
    
    def __repr__(self):
        return f'<DataSet:{self.Name}>'  
      
    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
        return self.Info._repr_html_()
    
    def __del__(self):
        '''del dataset.'''

        try:
            _gdal.Unlink(self._dataset_link)
        except:
            pass
        self._numpy_data = None
        
        del self._dataset.this#  = None
        del self._dataset
    
    @cached_property
    def _source_information(self):
        '''Source information.'''
        opt = ['-json', '-mdd', 'all']
        MeStr = _gdal.InfoInternal(self._dataset, _gdal.new_GDALInfoOptions(opt))
        MeDict = LoadJson(MeStr)        
        return MeDict 
    
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        del self
        
#     @cached_property    
#     def ar(self):
#         return GmaArray(self.ToArray())

# class GmaArray(np.ndarray):
#     def __new__(cls, array, info = None):  
#         obj = np.asarray(array).view(cls)  
#         obj.info = info   
#         return obj 
            
        
        
        
        
    
    