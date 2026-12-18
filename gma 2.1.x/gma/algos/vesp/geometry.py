# -*- coding: utf-8 -*-

from .utils import VectorTool

class GeometryPro(VectorTool):
    
    def __init__(self, InFile, MethodFile, Output, Format = 'ESRI Shapefile'):
        '''矢量处理'''

        super().__init__(InFile, MethodFile, Output = Output, Format = Format)

        self.InLayer = self.GMALayers[0]
        self.MethodLayer = self.GMALayers[1]
        self.oLayer = self._create_layer_(self.Output, self.InLayer.Name)
        
    def Clip(self):
        '''裁剪'''

        self._ogr.Layer_Clip(self.InLayer._layer, 
                             self.MethodLayer._layer, 
                             self.oLayer._layer,
                             options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES'],
                             callback = self.env.CallBack)
        self._gdal.Dataset_FlushCache(self.oLayer._dataset)
 
    def Erase(self):
        '''擦除'''
        
        self._ogr.Layer_Erase(self.InLayer._layer, 
                              self.MethodLayer._layer, 
                              self.oLayer._layer,
                              options = ['SKIP_FAILURES=YES', 'PROMOTE_TO_MULTI=YES'],
                              callback = self.env.CallBack)
        self._gdal.Dataset_FlushCache(self.oLayer._dataset)

    def Intersection(self):
        '''相交'''
        self._ogr.Layer_Intersection(self.InLayer._layer, 
                                     self.MethodLayer._layer, 
                                     self.oLayer._layer,
                                     options = ['SKIP_FAILURES=YES','PROMOTE_TO_MULTI=YES',
                                                'INPUT_PREFIX=L1_','METHOD_PREFIX=L2_'],
                                     callback = self.env.CallBack)
        self._gdal.Dataset_FlushCache(self.oLayer._dataset)

    def Union(self):
        '''联合'''
        self._ogr.Layer_Union(self.InLayer._layer, 
                              self.MethodLayer._layer, 
                              self.oLayer._layer,
                              options = ['SKIP_FAILURES=YES','PROMOTE_TO_MULTI=YES',
                                         'INPUT_PREFIX=L1_','METHOD_PREFIX=L2_'],
                              callback = self.env.CallBack)
        self._gdal.Dataset_FlushCache(self.oLayer._dataset)
        
    def Update(self):
        '''更新'''
        self._ogr.Layer_Update(self.InLayer._layer, 
                               self.MethodLayer._layer, 
                               self.oLayer._layer,
                               options = ['SKIP_FAILURES=YES','PROMOTE_TO_MULTI=YES'],
                               callback = self.env.CallBack)
        self._gdal.Dataset_FlushCache(self.oLayer._dataset)
        
    def SymDifference(self):
        '''交集取反'''
        self._ogr.Layer_SymDifference(self.InLayer._layer, 
                                      self.MethodLayer._layer, 
                                      self.oLayer._layer,
                                      options = ['SKIP_FAILURES=YES','PROMOTE_TO_MULTI=YES'],
                                      callback = self.env.CallBack)
        self._gdal.Dataset_FlushCache(self.oLayer._dataset)

    def Identity(self):
        '''标识'''
        self._ogr.Layer_Identity(self.InLayer._layer, 
                                 self.MethodLayer._layer, 
                                 self.oLayer._layer,
                                 options = ['SKIP_FAILURES=YES','PROMOTE_TO_MULTI=YES'],
                                 callback = self.env.CallBack)
        self._gdal.Dataset_FlushCache(self.oLayer._dataset)
        