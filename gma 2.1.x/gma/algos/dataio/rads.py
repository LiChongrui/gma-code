# -*- coding: utf-8 -*-
from . import dtype

from .base import (BaseDataSet,  DataSetIONumPy, cached_property, error,
                   pd, np, check, LoadJson, env, GetLastErrorMsg, tools, get)
from .utils import _MEMTempPath, GetResolution
from .spatref import SpatialReference
from .vrt import VRTDataSet

def GMARasterTranslate(Input, Output = None, Format = None, Optional = {},
                       TranType = 'Translate', **kwargs):
    
    from .warp import Warp, Translate

    crsParNames = ['srcSRS', 'dstSRS', 'outputBoundsSRS', 'projWinSRS', 'outputSRS']
    for crsName in crsParNames:
        if crsName in kwargs:
            crs = kwargs[crsName]
            if crs != None:
                spat = SpatialReference(crs)
                kwargs[crsName] = spat.Export()
    
    Input = tools.keep_iterable(Input)
    NumInput = len(Input)
    if NumInput != 1 and TranType == 'Translate':
        raise error.TranslateError('"Translate" does not support multiple '
                                   f'({NumInput}) inputs.')
        
    thisDS = [ds._dataset if isinstance(ds, DataSet) else ds for ds in Input]

    if Format is None:
        Format = env.GeoConfig.get('RaFormat', 'GTiff')
        
    RaFormat = get.GetRasterFormat(Format)
    kwargs['format'] = RaFormat.Name

    if 'creationOptions' not in kwargs:
        kwargs['creationOptions'] = RaFormat.RCOptions
        
    if Output is None:
        Output = _MEMTempPath()
    try:
        if TranType == 'Warp':
            BaseResult = Warp(thisDS, Output, **kwargs)    
        else:
            BaseResult = Translate(thisDS[0], Output, **kwargs)
    except Exception as E:
        raise error.TranslateError(str(E)) from None
        
    if BaseResult is None:   
        raise error.TranslateError()
        
    ReturnResult = Optional.get('ReturnResult', True)
    if not ReturnResult:
        return
  
    return DataSet(BaseResult)

class DataSet: 
    '''Raster data set.'''

    def __init__(self, GMADataSet):
        
        if isinstance(GMADataSet, DataSet):
            self._dataset = GMADataSet._dataset
        elif isinstance(GMADataSet, BaseDataSet):
            self._dataset = GMADataSet
        else:
            raise RuntimeError(f'Does not support {GMADataSet} to DataSet!')
        
    def AlgebraicCalculus(self, AggFun, Block = (None, 256, 256), SelBands = None, 
                          OutNoData = None, **kwargs):
        '''
        Perform algebraic operations on DataSet.
        
        AggFun: def.
            Calculate functions. For Example:
                
            def calFun(in_ar):
                return in_ar[0] * 2.1
                
            AggFun = calFun
            
            in_ar: Input NumPy arrays with block`s shape.
            
        **Optional
        ----------
        Block = tuple. Default (None, 256, 256).
            Block sizes for bands, rows, and columns. Use None to represent all.
            
        SelBands = list or None. Default None.
           Extract band numbers. Selecting a subset of bands can reduce memory usage. 
           The default (None) is all bands.
           
        OutNoData = float. Default None.
            Output nodata value. The default is not specified (None).
            
        **kwargs:
            Other parameters passed to algos.dataio.utils.CreateRasterEx.

        Returns
        ----------
        Type: DataSet.        
        '''

        # vds = VRTDataSet() 
        # vds.add_VRTDerivedRasterBand(AggFun, [self, SelBands], dataType = DataType)
        # NewDataSet = vds.open_vrt(**kwargs)
        
        ### 标准化计算函数
        def ajdAggFun(ar):
            res = AggFun(ar)
            if not isinstance(res, np.ndarray):
                res = np.array(res)   
            ndim = res.ndim
            if ndim not in (0, 2, 3):
                raise RuntimeError(f'Calculation result must be 0, 2, or 3 dimensional! Current result is {ndim}.')
            elif ndim == 0:
                res = np.atleast_3d(res)
            elif ndim == 2:
                res = res[None, :, :]     
            return res
    
        ### 初始化参数
        if SelBands is None:
            SelBands = range(1, self.Bands + 1)
        else:
            SelBands = [b for b in tools.keep_iterable(SelBands) if (0 < b <= self.Bands)]
            
        NoData = None if OutNoData is None else check.ValueType(OutNoData, 'real')
        
        BlockB, BlockR, BlockC = tools.resize_items(Block, 3)
        BlockB = len(SelBands) if BlockB is None else int(BlockB)
        BlockR = self.Rows if BlockR is None else int(BlockR)
        BlockC = self.Columns if BlockC is None else int(BlockC)
    
        ### 生成分组表  
        slB = [SelBands[b:b + BlockB] for b in range(0, len(SelBands), BlockB)]
        slR = list(range(0, self.Rows, BlockR))
        slC = list(range(0, self.Columns, BlockC))
    
        ## 模版，用来推测生成结果的大小
        slB0, slR0, slC0 = slB[0], slR[0], slC[0]
        ar = self.ToArray(slR0, slC0, BlockR, BlockC, BandList = slB0)
        res0 = ajdAggFun(ar)
    
        b, r, c = ar.shape
        b0, r0, c0 = res0.shape
    
        if r == r0 and c == c0:
            NewGeoT = self.GeoTransform
        else:
            NewGeoT = list(self.GeoTransform)
            NewGeoT[1] = NewGeoT[1] * c0 / c
            NewGeoT[-1] = NewGeoT[-1] * r0 / r
            
        if b == b0:
            ResB = [list(range(b, b + BlockB)) for b in range(1, len(SelBands) + 1, BlockB)]
            resBandSize = len(SelBands)
        else:
            ResB = [list(range(tb, tb + b0)) for tb in range(1, len(slB) + 1)]  
            resBandSize = b0 * len(slB)
            
        if r == r0:
            ResR, resRSize = slR, self.Rows
        else:
            ResR = [i * r0 for i in range(len(slR))]
            resRSize = ResR[-1] + ResR[-1] - ResR[-2]
    
        if c == c0:
            ResC, resCSize = slC, self.Columns
        else:
            ResC = [i * c0 for i in range(len(slC))]
            resCSize = ResC[-1] + ResC[-1] - ResC[-2]

        kwargs['DataType'] = dtype.GetRasterDataTypeName(res0.dtype.name)
        from .utils import CreateRasterEx
        newDS = CreateRasterEx((resBandSize, resRSize, resCSize), **kwargs)
        newDS.write_array(res0, ResC[0], ResR[0], band_list = ResB[0])
    
        import itertools
        
        for b, r, c in itertools.product(range(len(slB)), range(len(slR)), range(len(slC))):
            if b == r == c == 0:
                continue
            inBandList, resBandList = slB[b], ResB[b]
            ir, rr = slR[r], ResR[r]
            ic, rc = slC[c], ResC[c]
            ar = self.ToArray(ir, ic, BlockR, BlockC, BandList = inBandList)
            res = ajdAggFun(ar)
            newDS.write_array(res, rc, rr, band_list = resBandList)
    
        NewDataSet = self.__class__(newDS)
        NewDataSet.Set(NoData = NoData, Projection = self.Projection, GeoTransform = NewGeoT)
            
        return NewDataSet
    
    @property
    def Bands(self):
        '''The number of raster bands.--> int'''
        return self._dataset.bands
    
    @property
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
            A GMA Layer!
            
        **kwargs:
            Other parameters passed to algos.dataio.rads.GMARasterTranslate.
               
        Returns
        ----------
        Type: DataSet.  

        '''
        from .veds import Layer, Feature
        if isinstance(MLayer, Layer):
            pass
        elif isinstance(MLayer, Feature):
            MLayer = MLayer.ToLayer()
        else:    
            try:
                from .create import CreateFeature
                MLayer = CreateFeature(MLayer, Proj = self.SpatRef).ToLayer()
            except:
                raise RuntimeError(f'{MLayer} is not a GMA Layer!')# from None
        
        if self.NoData is not None:
            NoData = check.ValueType(self.NoData, 'real')
        else:
            NoData = dtype.GetDefaultNoDataValue(self.DataType)
        
        NewResult = GMARasterTranslate(self, TranType = 'Warp', 
                                       dstNodata = NoData,
                                       cropToCutline = True,
                                       cutlineDSName = MLayer._dataset_link,
                                       cutlineLayer = MLayer.Name, 
                                       **kwargs)
        
        return NewResult

    @property
    def Columns(self):
        '''Raster columns (X).--> int'''
        return self._dataset.columns
    
    def ComputeStatistics(self):
        '''
        Calculate statistics.
        
        Includes Max, Min, Mean, and Std Deviation (NoData is not counted).
    
        Returns
        ----------
        Type: DataFrame.        

        '''
        CName = ['Min', 'Max', 'Mean', 'Std']

        index, Statistics = [], []
        for b in range(1, self.Bands + 1): 
            Band = self._dataset.get_band(b)
            Statistics.append(Band.get_statistics(False))
            index.append(f'Band_{b}')
            
        Stats = pd.DataFrame(Statistics, index = index, columns = CName)

        return Stats     
    
    @property
    def DataType(self):
        '''Raster data type.--> str'''
        if self.Bands == 0:
            return 'Byte'
        Band = self._dataset.get_band(1)
        return Band.datatype
    
    @property
    def Driver(self):
        '''Raster format.--> str'''
        return self._dataset.driver

    @property
    def GeoTransform(self):
        '''Affine transformation.--> tuple'''
        return self._dataset.geo_transform
    
    def GenLonLat(self):
        '''
        Generate latitude and longitude raster. 
        
        *Band 1 is longitude, Band 2 is latitude.
        
        Returns
        ----------
        Type: DataSet. 
        '''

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
        
        NewDataSet = DataSet(BaseDataSet)

        return NewDataSet
    
    def GenMaskLayer(self, IgnoreNoData = True, Band = 1, **kwargs):
        '''
        Generate raster mask layer. 
        
        **Optional
        ----------
        IgnoreNoData = bool. Default True.
            Whether to ignore NoData values.
            
        Band = int. Default 1.
            Number of the element calculation band. Start with 1.
            
        **kwargs:
            Other parameters passed to io.CreateLayer.
            
        Returns
        ----------
        Type: Layer. 
        
        '''
        if IgnoreNoData or self.NoData is None:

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
            
            MaskLayer = ExtentFT.ToLayer(**kwargs)
        else:
            
            Result = self.ToArray(BandList = Band) 
            if np.isfinite(self.NoData):
                Result = np.where(Result == self.NoData, 0, 1)
            else:
                Result = np.where(np.isfinite(Result), 1, 0)
            Result = Result.astype(np.int8)
            from .base import OpenNumPyArray
        
            BaseDataSet = OpenNumPyArray(Result, True) 
            BaseDataSet.set_spat_ref(self.SpatRef._spat_ref)
            BaseDataSet.set_geo_transform(self.GeoTransform)
            BaseBand = BaseDataSet.get_band(1)
            BaseBand.set_nodata(0) 
            MaskDataSet = DataSet(BaseDataSet)
            MaskLayer = MaskDataSet.ToLayer(**kwargs)

        return MaskLayer
    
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
            Band = int(Band.flatten()[0])
    
        BandShaw = self._dataset.get_band(Band)
        
        ColorTable = BandShaw.get_color_table()

        return ColorTable
    
    @property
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
        Info.loc['DataType', 'Value'] = self.DataType
        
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

        Info.loc['SpatRef', 'Value'] = self.SpatRef.Name
        
        if self.GetColorTable():
            Info.loc['ColorTable', 'Value'] = True
        else:
            Info.loc['ColorTable', 'Value'] = False
        
        return Info
    
    @property
    def Metadata(self):
        '''Metadata.--> dict'''
        return self._dataset.metadata

    @property
    def Name(self):
        '''Raster Name.--> str'''
        return self._dataset.name
    
    @property
    def NoData(self):
        '''Raster nodata values.--> float'''
        if self.Bands == 0:
            return dtype.GetDefaultNoDataValue(self.DataType)
        
        Band = self._dataset.get_band(1)

        return Band.nodata
    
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

        MapF = plot.MapFrame()#BaseMapProj = self.SpatRef)

        PD = MapF.AddDataSetDiscrete(self, OnlyForPreview = True, **kwargs)
        
        return PD    
    
    @property
    def Projection(self):
        '''Raster coordinate system/projection.--> str'''
        return self.SpatRef.Export() 
    
    def Reproject(self, NewProj, **kwargs):   
        '''
        Reproject to another coordinate system.
        
        Parameters
        ----------
        NewProj: str or int.
            The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters.
               
        **Optional
        ----------
        **kwargs:
            Other parameters passed to algos.dataio.rads.GMARasterTranslate.

        Returns
        ----------
        Type: DataSet.
        
        '''     

        if self.Projection == '':
            TFO = ['SRC_METHOD=NO_GEOTRANSFORM']
        else:
            TFO = []
            
        outFormat = 'MEM' if self.Driver in ['NUMPY', 'MEM'] else None
        NewResult = GMARasterTranslate(self, Format = outFormat, TranType = 'Warp', 
                                       dstSRS = NewProj,
                                       transformerOptions = TFO, **kwargs)
            
        return NewResult
    
    def Resample(self, Resolution, Method = 'Nearest', **kwargs):       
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
            
        **kwargs:
            Other parameters passed to algos.dataio.rads.GMARasterTranslate.
    
        Returns
        ----------
        Type: DataSet.        

        '''

        ResolutionX, ResolutionY = GetResolution(Resolution)
        Method = dtype.GetResampleMethodName(Method)
        NewResult = GMARasterTranslate(self, xRes = ResolutionX, yRes = ResolutionY,
                                       resampleAlg = Method, **kwargs)
        
        return NewResult
    
    @property
    def Resolution(self):  
        '''X, Y resolution.--> tuple'''
        GTF = self.GeoTransform
        return GTF[1], abs(GTF[-1])
    
    @property
    def Rows(self):
        '''Raster rows (Y).--> int'''
        return self._dataset.rows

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
            Output file format. For other formats, see gft.RasterSummary().CreatableFormats.    
            
        **kwargs:
            Other parameters passed to algos.dataio.rads.GMARasterTranslate.

        '''
        
        GMARasterTranslate(self, Output, Format = Format, Optional = {'ReturnResult': False}, 
                           **kwargs)
    
    
    def Set(self, Projection = None, GeoTransform = None, NoData = None, ComputeStatistics = False, 
            Metadata = {}):
        '''
        Set basic information to the dataset!
        
        **Warining: This method will modify the original data.
        
        **Optional
        ----------
        Projection = str, int or None. Default None.
            The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters. The default is no coordinate system!
            
        GeoTransform = tuple. Default None.
            Affine transformation of the output raster. The affine transformation is not 
            specified by default (None).        
              
        DataType = str or None. Default None.
            A code or string tag for the output raster data type. The default (None) is determined 
            according to the data type of the written array. For other types, see rasp.ChangeDataType.
        
        NoData = float. Default None.
            Invalid value for output raster. The default is not specified (None).
            
        ComputeStatistics = bool. Default True.
            Whether to calculate statistics.
            
        Metadata = dict. Default {}.
            Metadata to be added. 
        '''

        if Projection is not None:
            Spat = SpatialReference(Projection)
            self._dataset.set_spat_ref(Spat._spat_ref) 
            
        if GeoTransform:    
            self._dataset.set_geo_transform(GeoTransform)  
        
        if isinstance(Metadata, dict):
            self._dataset.set_metadata(Metadata)
    
        for i in range(self.Bands):
            BaseBand = self._dataset.get_band(i + 1)
            if ComputeStatistics:
                Statistics = BaseBand.get_statistics(False)
                BaseBand.set_statistics(*Statistics)
                
            if NoData:
                BaseBand.set_nodata(NoData)  

    def Shift(self, Distance = 1):
        '''
        Shift a distance of the dataset.
        
        **Warining: This method will modify the original data.
        
        Parameters
        ----------
        Distance = float or list. Default 1.
            X, Y shift distance. If a single value is provided, it is assumed that X = Y.
            
        Returns
        ----------
        Type: DataSet.
        '''
        
        DistanceX, DistanceY = tools.resize_items(Distance, 2)

        GeoT = list(self.GeoTransform)
        GeoT[0] = GeoT[0] + DistanceX
        GeoT[3] = GeoT[3] + DistanceY
        
        self._dataset.set_geo_transform(tuple(GeoT))

        return self      
 
    @property
    def SpatRef(self):
        '''Spatial Reference. -> SpatialReference'''

        return SpatialReference(self._dataset.spat_ref)
    

    def ToArray(self, TopRow = 0, LeftColumn = 0, RowSize = None, ColumnSize = None, BandList = None):
        '''
        Reads the raster dataset as a 3-ndim Numpy array.
        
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
            BandList = tools.keep_iterable(BandList) 
            BandListN = [b for b in BandList if (1 <= b <= self.Bands)]
            if BandListN == []:
                raise ValueError(f'All values are not in the allowed '
                                 f'frequency band 1~{self.Bands}!')
                     
        if (len(BandListN) <= 0) or (RowSize <= 0) or (ColumnSize <= 0):
            raise RuntimeError('NumPy array size is 0!')
                        
        NumPyDT = dtype.RasterToNumpyDataType(self.DataType)
        BufArray = np.empty((len(BandListN), RowSize, ColumnSize), dtype = NumPyDT)

        BufType = dtype.GetRasterDataTypeCode(self.DataType)
        
        if DataSetIONumPy(self._dataset, 0, LeftColumn, TopRow, ColumnSize, 
                          RowSize, BufArray, BufType, 0, band_list = BandListN) != 0:
            
            raise RuntimeError(GetLastErrorMsg())
       
        return BufArray
                
    def ToLayer(self, FieldName = 'Value', TranBand = 1, GeomType = None, **kwargs):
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
            
        **kwargs:
            Other parameters passed to io.CreateLayer.
        
        Returns
        ----------
        Type: Layer.          

        '''
        from .create import CreateLayer
        from .base import BaseFieldDefn, FPolygonize
        
        FieldName = str(FieldName)

        if TranBand > self.Bands:
            raise ValueError(f'The maximum value of the conversion band is {self.Bands}!')

        oDS = CreateLayer(Proj = self.SpatRef, GeomType = GeomType, **kwargs)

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

    @property
    def _dataset_link(self):
        '''DataSet path link.--> str'''
        return self._dataset.linked_path
    
    def _unlink_(self):
        self._dataset.un_link()

    @property        
    def _shape(self):
        '''Shape of DataSet!'''
        
        return (self.Bands, self.Rows, self.Columns)
        
    def _norm_mdataset_(self, MDataSet):
        '''Normalize the MDataSet array by referencing the self.'''
        
        if isinstance(MDataSet, DataSet) is False:
            raise RuntimeError(f'{MDataSet} is not a gma DataSet!')
    
        #############################################################
        # NUMPY 驱动 Warp 函数异常！！
        GmaDataSetNew, MDataSetNew = self, MDataSet
        #############################################################       
        MNoData = MDataSet.NoData
        if MNoData is None:
            MNoData = dtype.GetDefaultNoDataValue(MDataSet.DataType)
            
        NoData = GmaDataSetNew.NoData
        if NoData is None:
            NoData = dtype.GetDefaultNoDataValue(GmaDataSetNew.DataType) 

        if (GmaDataSetNew.SpatRef != MDataSetNew.SpatRef):
            MDataSetNew_Temp = MDataSetNew.Reproject(self.Projection)         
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
            GmaDataSet = GMARasterTranslate(GmaDataSetNew, TranType = 'Warp', **GmaWarpOpts)
        else:
            GmaDataSet = GmaDataSetNew
            
        if MWarpOpts:
            MWarpOpts['dstNodata'] = MNoData
            MDataSet = GMARasterTranslate(MDataSetNew, TranType = 'Warp', **MWarpOpts)
        else:
            MDataSet = MDataSetNew

        return (GmaDataSet, MDataSet)
    
    def _math_(self, MDataSet, Method = '+',  **kwargs):
        '''math exp.'''

        vds = VRTDataSet() 
        def calFunAr(in_ar):
            return eval(f'in_ar[0] {Method} {MDataSet}')
        def calFunDs(in_ar):
            return eval(f'in_ar[0] {Method} in_ar[1]')
        
        if isinstance(MDataSet, (int, float, np.ndarray)): 
            dty = 'Float32'
            if isinstance(MDataSet, int):
                dty = self.DataType
            elif isinstance(MDataSet, np.ndarray):
                tn = MDataSet.__name__ 
                if 'int' in tn or 'bool' in tn:
                    dty = self.DataType
            for b in range(1, len(self) + 1):
                vds.add_VRTDerivedRasterBand(calFunAr, [self, b], dataType = dty)
        
        else:
            dty = self.DataType
            GmaDataSet, MDataSet = self._norm_mdataset_(MDataSet)
            lband = max([len(GmaDataSet), len(MDataSet)])
            for b in range(1, lband + 1):
                vds.add_VRTDerivedRasterBand(calFunDs, [GmaDataSet, b], [MDataSet, b], 
                                             dataType = dty) 
        NewDataSet = vds.open_vrt(**kwargs)
        
        return NewDataSet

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
            Bands = np.arange(1, self.Bands + 1) 
            BandsList = tools.keep_iterable(Bands[Ind].tolist())
            return BandsList
            
        def _GetRowOrColumnInd(Ind, MaxNum):
            '''获取 行切片'''
            if isinstance(Ind, slice) is False:
                raise TypeError(r'{Ind} must be slice!')

            ST = Ind.start
            EN = Ind.stop
            Start = 0 if ST is None else min([ST, MaxNum])
            Stop = MaxNum if EN is None else min([EN, MaxNum])
            Width = Stop - Start
            
            if Width == 0 or Ind.step not in (1, None):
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
            NewDataSet = GMARasterTranslate(self, bandList = Bands, srcWin = srcWin)
            return NewDataSet
        else:
            raise TypeError('The output is empty!')
            
    def __setitem__(self, indices, value):
        '''Update [Bands, Rows, Columns] DataSet. -> DataSet'''

        indices = list(tools.keep_iterable(indices))

        ### 波段
        sliceB = indices[0]
        Bands = np.arange(1, self.Bands + 1) 
        BandsList = tools.keep_iterable(Bands[sliceB].tolist())
        if len(BandsList) == 0:
            raise ValueError('No valid bands are available.')
 
        for ind in indices[1:]:
            if not isinstance(ind, slice):
                raise TypeError(r'{ind} must be slice.')
            elif ind.step not in (1, None):
                raise ValueError(r'Slice`s step must be 1.')
        
        l = len(indices)
        if l >= 2: # 行
            r_ind = indices[1]
            y_off = r_ind.start 
            y_off = y_off if y_off else 0
            r_size = r_ind.stop - y_off
        else:
            y_off = 0
            r_size = self.Rows
            
        if l >= 3: # 列
            c_ind = indices[2]
            x_off = c_ind.start
            x_off = x_off if x_off else 0
            c_size = c_ind.stop - x_off
        else:
            x_off = 0
            c_size = self.Columns
            
        if not isinstance(value, np.ndarray):
            value = np.array(value)
        if value.ndim == 2:
            value = value[None, :, :]
        elif value.ndim <= 1:
            value = np.full((len(BandsList), r_size, c_size), value.flatten()[0], dtype = value.dtype)
        elif value.ndim > 3:
            raise ValueError(r'Too many dimensions({value.ndim}). The maximum allowed is 3.')
        
        if value.shape != (len(BandsList), r_size, c_size):
            vt = np.zeros((len(BandsList), r_size, c_size), dtype = value.dtype)
            value = vt + value            

        self._dataset.write_array(value, x_off, y_off, band_list = BandsList) 

    def __str__(self):  
        return f'<DataSet:{self.Name}>'
    
    def __repr__(self):
        return f'<DataSet:{self.Name}>'  
      
    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
        
        repr_html = self.Info.to_html()
        
        return repr_html 
    
    def __del__(self):
        '''del dataset.'''
        if env.WorkSpace.lower() in self._dataset_link.lower():
            self._unlink_()

        del self._dataset.this#  = None
        del self._dataset
    
    @property
    def _source_information(self):
        '''Source information.'''
        MeDict = LoadJson(self._dataset.info)        
        return MeDict
    
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        del self
        
#     @property    
#     def ar(self):
#         return GmaArray(self.ToArray())

# class GmaArray(np.ndarray):
#     def __new__(cls, array, info = None):
#         if isinstance(array, np.ndarray):
#             obj = array.view(cls)  
#         else:
#             obj = np.asarray(array).view(cls)
#         obj.info = info   
#         return obj
            
        
        
        
        
    
    