from osgeo import gdal, ogr
import os
from ..core.format import VEFORProcessing, _Open
from ...relation import initialize

gdal.SetConfigOption('GTIFF_VIRTUAL_MEM_IO', 'IF_ENOUGH_RAM')
gdal.UseExceptions()

class EToVProcessing(VEFORProcessing):
    '''提取分析（到矢量）'''
    def __init__(self, Format):
        
        VEFORProcessing.__init__(self, Format)
 
    def _DetermineEXTPAR(self, DataSet, Band = 1, **kwargs):
        '''核对参数'''
        Bands = DataSet.Bands
        
        ## 波段
        if isinstance(Band, int) is False:
            raise ValueError('The input band number must be a positive integer no greater than the total number of bands!')
        elif Band < 1 or Band > Bands:
            BandLimit = '～'.join(list(set(['1', str(Bands)])))
            raise ValueError(f'Accepted band serial number: {BandLimit}! Set value: {Band}!')  
                
    def _IIB(Interval, Base):
        '''检查等值线参数'''
        if isinstance(Interval, (int, float)) is False:
            raise ValueError(f'The parameter Interval must be a real number! Set value: {Interval}!')
        elif Interval <= 0:
            raise ValueError(f'The parameter Interval must be > 0! Set value: {Interval}!')
            
        if isinstance(Base, (int, float)) is False:
            raise ValueError(f'The parameter Base must be a real number! Set value: {Base}!')
        
    def Isopleth(self, InFile, OutFile, Band = 1, Interval = 50, Base = 0):
        '''
        等值线。从任何支持的栅格生成等值线！
        '''
        initialize.SUPCNFilePath(OutFile)
        
        DataSet = _Open(InFile)
        EToVProcessing._DetermineEXTPAR(self, DataSet, Band = Band)
        EToVProcessing._IIB(Interval, Base)
        
        DataSet = DataSet.GetGDALDataset()
        TranData = DataSet.GetRasterBand(Band)
        NoData = TranData.GetNoDataValue()        

        Proj = DataSet.GetSpatialRef()

        oDS = ogr.GetDriverByName(self.Format).CreateDataSource(OutFile)

        oLayer = oDS.CreateLayer(os.path.splitext(OutFile)[0], srs = Proj,
                                 geom_type = ogr.wkbUnknown,
                                 options = self.VLCOptions)

        CFD = ogr.FieldDefn("ID", ogr.OFTInteger) 
        oLayer.CreateField(CFD) 
        CFD = ogr.FieldDefn("ELEV", ogr.OFTReal)
        oLayer.CreateField(CFD) 

        gdal.ContourGenerate(TranData, Interval, Base, [], 1, NoData, oLayer, 0, 1,
                             callback = gdal.TermProgress_nocb) 
        oDS.SyncToDisk()
        # oDS.Destroy()