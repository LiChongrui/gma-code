from osgeo import gdal, ogr
import os
from gma.algorithm.core.format import VEFORProcessing, _Open
from gma.relation import initialize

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
            raise ValueError('输入波段序号必须为不大于波段总数的正整数！')
        elif Band < 1 or Band > Bands:
            BandLimit = '～'.join(list(set(['1', str(Bands)])))
            raise ValueError(f'接受的波段序号：{BandLimit}！设置值：{Band}！')  
                
    def _IIB(Interval, Base):
        '''检查等值线参数'''
        if isinstance(Interval, (int, float)) is False:
            raise ValueError(f'参数 Interval 必须为实数！设置值：{Interval}！')
        elif Interval <= 0:
            raise ValueError(f'参数 Interval 必须 > 0！设置值：{Interval}！')
            
        if isinstance(Base, (int, float)) is False:
            raise ValueError(f'参数 Base 必须为实数！设置值：{Base}！')
        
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