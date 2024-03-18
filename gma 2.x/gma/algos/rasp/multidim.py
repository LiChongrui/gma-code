# -*- coding: utf-8 -*-

from ..core.iplib import gdal
from ..spat.spatref import SpatialReference
from ..core.check import IterOBJ, DirPath
from .utils import MultiRAPro

class ExtractionPro(MultiRAPro):
    
    def __init__(self, Input, Output, Format):
        
        Output = DirPath(Output)
        super().__init__(Input, Output, Format)
        
        self.EXT = self.FormatPro.Extension
      
    def ToNORRaster(self, Variable = None, ExtAllBands = True, Projection = None):
    
        if Projection is not None:
            Projection = SpatialReference(Projection).Export()
            self.DataSetsInfo['Projection'] = Projection 

        def GetBase(D):
            N = D.Name.replace('.', ':').split(':')
            return f'{N[0]}_{N[-1]}' 
            
        if Variable is None:
            ExtInfo = {i: f"{self.Output}/{GetBase(D)}%s{self.EXT}"
                       for i, D in enumerate(self.DataSets)}
        else:
            Variable = IterOBJ(Variable)
            ExtInfo = {i:f"{self.Output}/{GetBase(D)}%s{self.EXT}"
                       for i, D in enumerate(self.DataSets) if D.Name.split(':')[-1] in Variable}

        for idx, OutFileBase in ExtInfo.items():
            GDALDataSet = self.DataSets[idx]._ToGDALDataset()
            
            if ExtAllBands is False:
                BandsInfo = {'': None}
            else:
                BandsInfo = {i:[i+1] for i in range(self.DataSets[idx].Bands)}

            for c, b in BandsInfo.items():
                OutFile = OutFileBase % c

                Options = gdal.TranslateOptions(format = 'GTiff',
                                                creationOptions = self.RCOptions,
                                                bandList = b,
                                                outputSRS = Projection,
                                                **self._kwargs)
    
                gdal.Translate(OutFile, GDALDataSet, options = Options)   
                
