# -*- coding: utf-8 -*-

from ..core.iplib import (gdal, os, ogr, pd, cached_property, 
                          GDALkwargs, Iterable)
from .tools import GDALWarp, GDALTranslate, CreateLayerMEMDS, _MEMTempPath

from ..core import dtype, check
from ..spat.spatref import SpatialReference
from ..format.driver import RAFORProcessing

class DataSet:
    '''Raster data set.'''
    def __init__(self, RasterTran):
        if isinstance(RasterTran, gdal.Dataset):
            self._RasterTran = RasterTran
        else:
            raise RuntimeError(f'Does not support {RasterTran} to DataSet!')
        
        self._kwargs = GDALkwargs
    
    def _ToGDALDataset(self):
        '''To gdal.GDALDataset.'''
        return self._RasterTran
    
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
            GDALDataSet = GDALTranslate(self._RasterTran, _MEMTempPath(), 
                                        # format = 'MEM',
                                        bandList = Bands,
                                        srcWin = srcWin)
            
            return DataSet(GDALDataSet)
    
    @cached_property
    def Name(self):
        '''Raster Name.--> str'''
        
        Des = self._RasterTran.GetDescription().replace('"', '')
        return os.path.basename(Des)
    
    @cached_property
    def Info(self):
        '''Raster information.--> dict'''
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
        
        try:
            GDALInfo = gdal.Info(self._RasterTran.GetDescription(), format = 'json')
            def _GetCOMP(DictInfo):
                Comp = DictInfo.get('metadata', 
                                    {}).get('IMAGE_STRUCTURE', 
                                            {}).get('COMPRESSION', '')
                return Comp
            
            Comp = _GetCOMP(GDALInfo)
            if Comp == '':
                MDBands = GDALInfo.get('bands', [])
                for bmd in MDBands:
                    Comp = _GetCOMP(bmd)
                    if Comp != '':
                        break
        except:
            Comp = ''
        Info.loc['Compression', 'Value'] = Comp
        
        Info.loc['Boundary', 'Value'] = self.Boundary
        
        Info.loc['Spatial Reference', 'Value'] = self.SpatRef
        
        if self.GetColorTable():
            Info.loc['Color Table', 'Value'] = True
        else:
            Info.loc['Color Table', 'Value'] = False
        
        return Info
    
    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
        return self.Info._repr_html_()

    @cached_property
    def Metadata(self):
        '''Metadata.--> dict'''
        return self._RasterTran.GetMetadata_Dict()

    @cached_property
    def Boundary(self):
        '''Boundary.--> tuple'''
        
        GEOT = self.GeoTransform
        C = self.Columns
        R = self.Rows
        Boundary = (GEOT[0], GEOT[3] + GEOT[-1] * R,
                    GEOT[0] + GEOT[1] * C, GEOT[3])
        
        return Boundary
    
    @cached_property
    def Resolution(self):  
        '''X, Y resolution.--> tuple'''
        GTF = self.GeoTransform
        return GTF[1], abs(GTF[-1])

    @cached_property
    def Bands(self):
        '''The number of raster bands.--> int'''
        return self._RasterTran.RasterCount

    @cached_property
    def Rows(self):
        '''Raster rows (Y).--> int'''
        return self._RasterTran.RasterYSize
    
    @property
    def SpatRef(self):
        '''Spatial Reference. -> SpatialReference'''
        return SpatialReference(self.Projection)

    @cached_property
    def Columns(self):
        '''Raster columns (X).--> int'''
        return self._RasterTran.RasterXSize

    @cached_property
    def Projection(self):
        '''Raster coordinate system/projection.--> str'''
        return self._RasterTran.GetProjection()

    @cached_property
    def GeoTransform(self):
        '''Affine transformation.--> tuple'''
        return self._RasterTran.GetGeoTransform()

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
        Rows = self.Rows
        Columns = self.Columns

        def TestStart(Start, RC):
            '''初始值测试'''
            try:
                Start = round(Start)
                if Start < 0:
                    raise ValueError(f'The start value {Start} must be a non-negative number!') from None
                else:
                    Start = min([Start, RC])
                    return Start
            except:
                raise ValueError(f'The start value {Start} must be a non-negative number!') from None
                    
        def TestSize(Size, RC):
            '''初始值宽度'''
            try:
                Size = round(Size)
                if Size < 0:
                    raise ValueError(f'Width ({Size}) must be non-negative!') from None
                else:
                    if Size > RC:
                        Size = RC
                    return Size
            except:
                raise ValueError(f'Width ({Size}) must be non-negative!') from None            
                          
        TopRow = TestStart(TopRow, Rows)
        LeftColumn = TestStart(LeftColumn, Columns)
        if RowSize is None:
            RowSize = Rows - TopRow
        else:
            RowSize = TestSize(RowSize, Rows)
        if ColumnSize is None:
            ColumnSize = Columns - LeftColumn
        else:
            ColumnSize = TestSize(ColumnSize, Columns)

        ColumnSize = min([ColumnSize, Columns - LeftColumn])
        RowSize = min([RowSize, Rows - TopRow])        
    
        if BandList is None:
            BandListN = None
        else:
            if isinstance(BandList, list) is False:
                BandList = [BandList]
                
            Bands = self._RasterTran.RasterCount
            BandListN = list(set(range(1, Bands + 1)) & set(BandList))
            BandListN.sort(key = BandList.index)
            
            if BandListN == []:
                raise ValueError(f'All values are not in the allowed frequency band 1~{Bands}!')
            
            # BandListN = [B + 1 for B in BandListN]

        return self._RasterTran.ReadAsArray(xoff = LeftColumn, 
                                            yoff = TopRow, 
                                            xsize = ColumnSize, 
                                            ysize = RowSize, 
                                            band_list = BandListN,
                                            **self._kwargs)

    @cached_property
    def DataType(self):
        '''Raster data type.--> str'''
        DT = self._RasterTran.GetRasterBand(1).DataType
        return dtype.GDALCodeToGMA(DT)

    @cached_property
    def NoData(self):
        '''Raster nodata values.--> float'''
        return self._RasterTran.GetRasterBand(1).GetNoDataValue()

    @cached_property
    def Driver(self):
        '''Raster format.--> str'''
        Driver = self._RasterTran.GetDriver().ShortName
        return Driver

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
        from .veds import Layer
        
        FieldName = str(FieldName)
        TranBand = check.ValueType(TranBand, 'pint')
        if TranBand > self.Bands:
            raise ValueError(f'The maximum value of the conversion band is {self.Bands}!')
        
        if GeomType is None:
            GeomType = ogr.wkbUnknown
        else:
            GeomType = dtype.GMAToOGRCode(GeomType)

        GDALDataSet = self._ToGDALDataset()
        TranBand = GDALDataSet.GetRasterBand(TranBand)
 
        MaskBand = TranBand.GetMaskBand()
        Spat = GDALDataSet.GetSpatialRef()
    
        GDALDataSet = CreateLayerMEMDS()
        
        oLayer = GDALDataSet.CreateLayer(f"{self.Name}_{TranBand}", 
                                         srs = Spat, geom_type = GeomType)
    
        oFieldID = ogr.FieldDefn(FieldName, ogr.wkbUnknown)
        oLayer.CreateField(oFieldID)

        gdal.FPolygonize(TranBand, MaskBand, oLayer, 0, **self._kwargs)
        
        return Layer(GDALDataSet)

    def SaveAs(self, Output, Format = 'GTiff'):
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
        RaPro = RAFORProcessing(Format)

        RaPro._CheckBands(self.Bands)
        RaPro._CheckDataType(self.DataType)

        Output = check.ParentPath(Output, RaPro.Format)

        GDALTranslate(self._RasterTran, Output,
                      format = RaPro.Format,
                      creationOptions = RaPro.RCOptions,
                      **self._kwargs)

        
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


        GDALResult = GDALWarp(self._RasterTran, _MEMTempPath(), 
                              # format = 'MEM',
                              dstSRS = OutProj,
                              transformerOptions = TFO,
                              **self._kwargs)
 
        return DataSet(GDALResult)
        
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
        if isinstance(Resolution, (int, float)):
            ResolutionX = ResolutionY = Resolution
        elif isinstance(Resolution, Iterable):
            Resolution = [check.ValueType(R, 'preal') for R in Resolution[:2]]
            L = len(Resolution)

            if L == 0:
                return self
            elif L == 1:
                ResolutionX = ResolutionY = Resolution[0]
            else:
                ResolutionX, ResolutionY = Resolution
  
        RMethods = {'Nearest': 0, 'Bilinear': 1, 'Cubic': 2, 'CubicSpline': 3, 
                    'Lanczos': 4, 'Average': 5, 'RMS': 6, 'Mode': 7}
        
        if Method in RMethods:
            MethodCode = RMethods[Method]
        else:
            raise ValueError(f'Resample method "{Method}" does not supported! Please select on from {list(RMethods)}!')
        
        GDALResult = GDALWarp(self._RasterTran, _MEMTempPath(), 
                              # format = 'MEM',
                              xRes = ResolutionX, yRes = ResolutionY,
                              resampleAlg = MethodCode,
                              **self._kwargs
                              )
        
        return DataSet(GDALResult)

    def GetColorTable(self, Band = 0):
        '''
        Get color table of the band.
    
        **Optional
        ----------
        Band = int. Default 1.
            Number of the element calculation band. Start with 0.
        
        Returns
        ----------
        Type: dict({Value:[R, G, B, A]}).        

        '''

        Band = check.ValueType(Band, 'int')
        
        if Band < 0 or Band >= self.Bands:
            BandLimit = f'0 ~ {self.Bands - 1}'
            raise ValueError(f'Accepted band serial number: {BandLimit}! Set value: {Band}!')   

        CTable = self._RasterTran.GetRasterBand(Band + 1).GetColorTable()
    
        if CTable is not None:
            ColorTable = {i:tuple(CTable.GetColorEntry(i)) for i in range(CTable.GetCount())}
        else:
            ColorTable = {}

        return ColorTable
                
    def ComputeStatistics(self):
        '''
        Calculate statistics.
        
        Includes Max, Min, Mean, and Std Deviation (NoData is not counted).
    
        Returns
        ----------
        Type: DataFrame.        

        '''

        from ..core.iplib import pd

        
        CName = ['Band', 'Min', 'Max', 'Mean', 'Std']
        Stats = pd.DataFrame(columns = CName)

        for i in range(1, self.Bands + 1):

            TempData = self._RasterTran.GetRasterBand(i)
 
            Stats.loc[i - 1, CName] = [f'Band{i}'] + TempData.ComputeStatistics(0)

        return Stats      
        
    def Clip(self, MLayer, FID = None, **kwargs):
        '''
        Clip off areas that are not covered by the method layer.
        
        Parameters
        ----------
        MLayer: Layer.
            An GMA Layer!
               
        **Optional
        ----------    
        FID = list. Default None.
            Feature ID of the mask layer. Default masks all features (None).
  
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
            
        # 要素检查
        if FID is None:
            SQLWhere = None
        else:
            FirstID = MLayer._FirstID
            
            FIDs = [i + FirstID for i in check.IterOBJ(FID)]
            
            FeatureCount = MLayer.FeatureCount
            FeatureIDs = range(FirstID, FeatureCount + FirstID)
            
            FID = tuple(set(FIDs) & set(FeatureIDs))
            if FID == ():
                raise RuntimeError(f'All FeatureID must be between 0 and {FeatureCount - 1}!')
 
            SQLWhere = f"ROWID in ({','.join(map(str, FID))})" 

        GDALResult = GDALWarp(self._RasterTran, _MEMTempPath(), 
                               # format = 'MEM', 
                               dstNodata = NoData,
                               cropToCutline = True,
                               cutlineWhere = SQLWhere,
                               cutlineDSName = MLayer._GDALDataSet.GetDescription(),
                               **kwargs,
                               **self._kwargs                               
                               )     
        
        return DataSet(GDALResult)
    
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
    

