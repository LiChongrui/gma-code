# -*- coding: utf-8 -*-

'''栅格综合'''

from osgeo import gdal
from gma.algorithm.core.format import RAFORProcessing
from gma.relation import initialize
from gma.algorithm.core import dataio 

gdal.SetConfigOption('GTIFF_VIRTUAL_MEM_IO', 'IF_ENOUGH_RAM')
gdal.UseExceptions()

class RASProcessing(RAFORProcessing):
    
    
    def __init__(self, Format):
        
        RAFORProcessing.__init__(self, Format)
        
    def Roughness(self, InFile, OutFile, ComputeEdges = True, Band = 1):
        '''
        粗糙度。从任何支持的 DEM 栅格文件计算粗糙度！
        '''
        initialize.SUPCNFilePath(OutFile)
        
        DataSet = dataio.Open(InFile)