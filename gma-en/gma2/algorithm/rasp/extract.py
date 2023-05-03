from osgeo import gdal, ogr
import os

from ..core.arraypro import *
from ...relation import initialize
from ..raster import RAProcessing, VEFORProcessing, _Open

from .utils import RasterPro, RasterUpPro, OpenNORRaster, CallBack, CallBackData

class EToVector(VEFORProcessing):
    '''提取分析（到矢量）'''
    def __init__(self, Input, Output, Format):
        
        VEFORProcessing.__init__(self, Format)
        
        
        self.DataSet = _Open(InFile)
        self.OutFile = OutFile
 
    def _DetermineEXTPAR(self, DataSet, Band = 1, **kwargs):
        '''核对参数'''
        Bands = DataSet.Bands
        
        ## 波段
        if isinstance(Band, int) is False:
            raise ValueError('The input band number must be a positive integer no greater than the total number of bands!')
        elif Band < 1 or Band > Bands:
            BandLimit = '～'.join(list(set(['1', str(Bands)])))
            raise ValueError(f'Accepted band serial number: {BandLimit}! Set value: {Band}!')  
                
    def _IIB(self, Interval, Base):
        '''检查等值线参数'''
        if isinstance(Interval, (int, float)) is False:
            raise ValueError(f'The parameter Interval must be a real number! Set value: {Interval}!')
        elif Interval <= 0:
            raise ValueError(f'The parameter Interval must be > 0! Set value: {Interval}!')
            
        if isinstance(Base, (int, float)) is False:
            raise ValueError(f'The parameter Base must be a real number! Set value: {Base}!')
        
    def Isopleth(self, Band = 1, Interval = 50, Base = 0):
        '''
        等值线。从任何支持的栅格生成等值线！
        '''

        self._DetermineEXTPAR(self.DataSet, Band = Band)
        self._IIB(Interval, Base)
        
        DataSet = self.DataSet.GetGDALDataset()
        TranData = DataSet.GetRasterBand(Band)
        NoData = TranData.GetNoDataValue()        

        Proj = DataSet.GetSpatialRef()

        oDS = ogr.GetDriverByName(self.Format).CreateDataSource(self.OutFile)

        oLayer = oDS.CreateLayer(os.path.splitext(self.OutFile)[0], 
                                 srs = Proj,
                                 geom_type = ogr.wkbUnknown,
                                 options = self.VLCOptions)

        CFD = ogr.FieldDefn("ID", ogr.OFTInteger) 
        oLayer.CreateField(CFD) 
        CFD = ogr.FieldDefn("ELEV", ogr.OFTReal)
        oLayer.CreateField(CFD) 

        gdal.ContourGenerate(TranData, Interval, Base, [], 1, NoData, oLayer, 0, 1,
                             callback = CallBack, 
                             callback_data = CallBackData) 
        oDS.SyncToDisk()
        # oDS.Destroy()
        
        
class EToRaster(RAProcessing):
    '''提取分析（到栅格）'''
    def __init__(self, InFile, OutFile, Format):
        
        RAProcessing.__init__(self, Format)
        
        self.DataSet = _Open(InFile)
        initialize.SUPCNFilePath(OutFile, self.Format)
        self.OutFile = OutFile
        self.DataType = self.DataSet.DataType
        self.Projection = self.DataSet.Projection
        self.Transform = self.DataSet.GeoTransform

        self.NoData = self.DataSet.NoData
        self.Bands = self.DataSet.Bands
        self.Rows = self.DataSet.Rows
        self.Columns = self.DataSet.Columns
        
    def _WriteRaster(self, Out):
        '''写出栅格'''
        self.WriteRaster(self.OutFile, Out, 
                         Projection = self.Projection, 
                         Transform = self.Transform,
                         DataType = self.DataType, 
                         NoData = self.NoData)     
        
    def _RemapRange(self, Remap, NoData, Method):
        '''生成分段函数'''
        Remap = ToNumericArray(Remap)
        
        if Remap.ndim != 2 or Remap.shape[1] != 2:
            raise ValueError('The remap object must be a 2-D array (n × 2).')
            
        Remap = Remap[~np.isnan(Remap[:, 0])] 

        if Method == 'Range':
            Remap = np.sort(Remap, axis = 0)
            Symbol = '<='
        elif Method == 'Unique':
            Symbol = '=='
        else:
            raise ValueError(f'Undefined method: {Method}. Please select one from Range, Unique!')
        
        CD = [f'Data=={NoData}'] + [f'Data{Symbol}{i}' if np.isfinite(i) else f'Data{Symbol}np.{str(i)}' 
              for i in Remap[:, 0]]
        CondList = ', '.join(CD) 
        
        V = [str(NoData)] + [str(i) if np.isfinite(i) else f'np.{str(i)}' for i in Remap[:, 1]]
        Values = ', '.join(V)    
        
        return CondList, Values
    
    def Reclassify(self, Remap, Method = 'Range'):
        '''
        重分类（或更改）栅格中的值。
        '''
        
        if self.NoData is None:
            self.NoData = GetDefaultNoDataValue(self.DataType)        
        
        CondList, Values = self._RemapRange(Remap, self.NoData, Method)

        Data = self.DataSet.ToArray()
        
        Data = eval(f'np.select([{CondList}], [{Values}], default = self.NoData)')
        
        self._WriteRaster(Data)
        
        
def ToVector(InFile, OutVector, FieldName = 'Value', TranBand = 1, OutFormat = 'ESRI Shapefile'):
    '''
    【栅格转矢量】。将栅格数据转换为矢量数据。
    '''
    VEFORProcessing(OutFormat)
    initialize.SUPCNFilePath(OutVector, OutFormat)
    initialize.CheckGEOPAR(Variable = FieldName, Bands = TranBand, VectorFormat = OutFormat)
    
    InDataSet = _Open(InFile).GetGDALDataset()
    TranData = InDataSet.GetRasterBand(TranBand)
    NoData = TranData.GetNoDataValue()
    
    # 创建掩膜。
    if NoData is None:
        Mask = None
    else:
        MaskArray = np.ones((InDataSet.RasterYSize, InDataSet.RasterXSize), np.uint8)
        MaskArray[np.where(TranData.ReadAsArray() == NoData)] = 0

        MaskDataSet = gdal_array.OpenArray(MaskArray, prototype_ds = InDataSet)
        Mask = MaskDataSet.GetRasterBand(1)

    Proj = InDataSet.GetSpatialRef()

    oDS = ogr.GetDriverByName(OutFormat).CreateDataSource(OutVector)
    oLayer = oDS.CreateLayer(os.path.splitext(OutVector)[0], srs = Proj,
                             geom_type = ogr.wkbUnknown)

    oFieldID = ogr.FieldDefn(FieldName, ogr.wkbUnknown)
    oLayer.CreateField(oFieldID)

    LCOptions = key.GenVLCOptions(OutFormat)
    gdal.FPolygonize(TranData, Mask, oLayer, 0, callback = CallBack, options = LCOptions)
    oDS.SyncToDisk()        