# -*- coding: utf-8 -*-

from ..core.iplib import ogr
from ..dataio.veds import DataSource
from .utils import VectorPro, CallBack, CallBackData

class GeomPro(VectorPro):
    
    def __init__(self, InFile, MethodFile, Output, Format):
        '''矢量处理'''
        super().__init__([InFile, MethodFile], Output, Format)  
        self.InLayer = self.InVectorInfo.loc[0, 'GDALDataSet'].GetLayer(0)
        self.MethodLayer = self.InVectorInfo.loc[1,  'GDALDataSet'].GetLayer(0)
        self._CreatLayer()
        
    def _CreatLayer(self):
        '''创建图层'''

        Proj = self.InLayer.GetSpatialRef()
        GeoType = self.InLayer.GetGeomType()
        InLayerName = self.InLayer.GetName()

        self.oDS = ogr.GetDriverByName(self.Format).CreateDataSource(self.Output)

        self.oLayer = self.oDS.CreateLayer(InLayerName, srs = Proj,
                                           geom_type = GeoType, 
                                           options = self.VLCOptions)

    def Clip(self):
        '''裁剪'''
        ogr.Layer.Clip(self.InLayer, self.MethodLayer, self.oLayer,
                       options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES'],
                       callback = CallBack,
                       callback_data = CallBackData
                       )
        
        self.oDS.FlushCache()
        
        return DataSource(self.oDS).GetLayer(0)

    def Erase(self):
        '''擦除'''
        ogr.Layer.Erase(self.InLayer, self.MethodLayer, self.oLayer,
                        options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES'],
                        callback = CallBack,
                        callback_data = CallBackData
                       )
        
        self.oDS.FlushCache()
        
        return DataSource(self.oDS).GetLayer(0)

    def Intersection(self):
        '''相交'''
        ogr.Layer.Intersection(self.InLayer, self.MethodLayer, self.oLayer,
                               options = ['SKIP_FAILURES=YES','PROMOTE_TO_MULTI=YES',
                                          'INPUT_PREFIX=L1_','METHOD_PREFIX=L2_'],
                               callback = CallBack,
                               callback_data = CallBackData   
                               )
        
        self.oDS.FlushCache()
        
        return DataSource(self.oDS).GetLayer(0)

    def Union(self):
        '''联合'''
        ogr.Layer.Union(self.InLayer, self.MethodLayer, self.oLayer,
                        options = ['SKIP_FAILURES=YES','PROMOTE_TO_MULTI=YES',
                                   'INPUT_PREFIX=L1_','METHOD_PREFIX=L2_'],
                        callback = CallBack,
                        callback_data = CallBackData
                        )
        
        self.oDS.FlushCache()
        
        return DataSource(self.oDS).GetLayer(0)

    def Update(self):
        '''更新'''
        ogr.Layer.Update(self.InLayer, self.MethodLayer, self.oLayer,
                         options = ['SKIP_FAILURES=YES','PROMOTE_TO_MULTI=YES'],
                         callback = CallBack,
                         callback_data = CallBackData
                         )
        
        self.oDS.FlushCache()
        
        return DataSource(self.oDS).GetLayer(0)

    def SymDifference(self):
        '''交集取反'''
        ogr.Layer.SymDifference(self.InLayer, self.MethodLayer, self.oLayer,
                         options = ['SKIP_FAILURES=YES','PROMOTE_TO_MULTI=YES'],
                         callback = CallBack,
                         callback_data = CallBackData
                         )
        
        self.oDS.FlushCache()
        
        return DataSource(self.oDS).GetLayer(0)
    
    
    
    
        