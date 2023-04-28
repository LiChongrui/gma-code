# -*- coding: utf-8 -*-

from ..core.iplib import gdal
from ..core.dtype import GDALCodeToGMA

class SubDataSet:
    '''Raster subdataset.'''
    def __init__(self, RasterTran):
        if isinstance(RasterTran, gdal.Dataset):
            self._RasterTran = RasterTran
            self._SubInfo = self._RasterTran.GetSubDatasets()
            if self._SubInfo == []:
                raise RuntimeError(f'{RasterTran} dot not have SubDataSet!')
        else:
            raise RuntimeError(f'Does not support {RasterTran} to SubDataSet!')
            
    @property        
    def SubInfo(self):
        '''Sub dataset information.'''
        return self._SubInfo
    
    def GetSubDataSet(self, SUBID = 0):
        '''Read a SubDataSet as gma DataSet!
        
        **Optional
        ----------
        SUBID = int. Default 0.
            The ID of the sub dataset to read.
        
        '''
        
        try:
            DSet = gdal.Open(self._SubInfo[SUBID][0])
        except:
            raise RuntimeError(f'Unable to get {SUBID} SubDataSet!') from None    
        
        return DataSet(DSet)
    
class DataSet:
    '''Raster dataset.'''
    def __init__(self, RasterTran):
        if isinstance(RasterTran, gdal.Dataset):
            self._RasterTran = RasterTran
        else:
            raise RuntimeError(f'Does not support {RasterTran} to DataSet!')

    def GetGDALDataset(self):
        '''To gdal.GDALDataset.'''
        return self._RasterTran
    
    @property
    def Info(self):
        '''Raster information.'''
        return gdal.Info(self._RasterTran.GetDescription(), format = 'json')
    
    @property
    def Metadata(self):
        '''Metadata.'''
        return self._RasterTran.GetMetadata_Dict()

    @property
    def Boundary(self):
        '''Boundary.'''
        
        GEOT = self.GeoTransform
        C = self.Columns
        R = self.Rows
        Boundary = [GEOT[0], GEOT[3] + GEOT[-1] * R,
                    GEOT[0] + GEOT[1] * C, GEOT[3]]
        
        return Boundary

    @property
    def Bands(self):
        '''The number of raster bands.'''
        return self._RasterTran.RasterCount

    @property
    def Rows(self):
        '''Raster rows (Y).'''
        return self._RasterTran.RasterYSize

    @property
    def Columns(self):
        '''Raster columns (X).'''
        return self._RasterTran.RasterXSize

    @property
    def Projection(self):
        '''Raster coordinate system/projection.'''
        return self._RasterTran.GetProjection()

    @property
    def GeoTransform(self):
        '''Affine transformation.'''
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
            BandListN = list(set(range(Bands)) & set(BandList))
            BandListN.sort(key = BandList.index)         
            if BandListN == []:
                raise ValueError(f'All values are not in the allowed frequency band 0~{Bands - 1}!')
            BandListN = [B + 1 for B in BandListN]

        return self._RasterTran.ReadAsArray(xoff = LeftColumn, 
                                            yoff = TopRow, 
                                            xsize = ColumnSize, 
                                            ysize= RowSize, 
                                            band_list = BandListN)

    @property
    def DataType(self):
        '''Raster data type.'''
        DT = self._RasterTran.GetRasterBand(1).DataType
        return GDALCodeToGMA(DT)

    @property
    def NoData(self):
        '''Raster nodata values.'''
        return self._RasterTran.GetRasterBand(1).GetNoDataValue()

    @property
    def Driver(self):
        '''Raster format.'''
        Driver = self._RasterTran.GetDriver().ShortName
        return Driver
