# -*- coding: utf-8 -*-

from .utils import VectorTool

class SingleInPro(VectorTool):
    
    def __init__(self, Inputs, Output, Format = 'ESRI Shapefile'):
        '''简单矢量处理'''
        if isinstance(Inputs, str):
            Inputs = [Inputs]   
            
        super().__init__(*Inputs, Output = Output, Format = Format)
        self._check_single_layer_()
        self.Layer = self.GMALayers[0]
    
    def Reproject(self, Projection):
        '''矢量【重投影】'''

        OutProj = self.GMASpatRef(Projection).Export()
        
        self.GMAVectorTranslate(self.Layer._dataset, self.Output, 
                                format = self.Format,
                                skipFailures = True,
                                makeValid = True,
                                dstSRS = OutProj,
                                layerCreationOptions = self.VLCOptions)

    def ToOtherFormat(self):
        '''矢量【格式转换】。'''
        self.GMAVectorTranslate(self.Layer._dataset, self.Output, 
                                format = self.Format,
                                skipFailures = True,
                                makeValid = True,
                                layerCreationOptions = self.VLCOptions)
        
    def ChangeGeometryType(self, GeomType = 'MultiPolygon'):
        '''几何类型转换'''
        
        GeomType = self.dtype.GMAToOGRDT(GeomType)
        
        self.GMAVectorTranslate(self.Layer._dataset, self.Output, 
                                format = self.Format,
                                skipFailures = True,
                                makeValid = True,
                                geometryType = GeomType,
                                layerCreationOptions = self.VLCOptions)

    def FixGeometry(self):
        '''修复几何'''
        
        self.GMAVectorTranslate(self.Layer._dataset, self.Output, 
                                format = self.Format,
                                skipFailures = True,
                                makeValid = True,
                                accessMode = 'overwrite',
                                layerCreationOptions = self.VLCOptions)
  
    def Simplify(self, Tolerance = 0):
        '''简化几何'''
        Tolerance = self.ValueType(Tolerance, 'ureal')

        self.GMAVectorTranslate(self.Layer._dataset, self.Output, 
                                format = self.Format,
                                skipFailures = True,
                                makeValid = True,
                                simplifyTolerance = Tolerance,
                                layerCreationOptions = self.VLCOptions)
       
        