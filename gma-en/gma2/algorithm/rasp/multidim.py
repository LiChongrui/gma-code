# -*- coding: utf-8 -*-

from ..core.iplib import gdal
from ..core.spat import SpatialReference
from ..core.check import IterOBJ, DirPath
from ..dataio.rads import DataSet
from .utils import MultiRAPro, CallBack, CallBackData

class ExtractionPro(MultiRAPro):
    
    def __init__(self, Input, Output, Format):
        
        Output = DirPath(Output)
        super().__init__(Input, Output, Format)
        
        self.EXT = self._FormatSet.Extension
      
    def ToNORRaster(self, Variable = None, ExtAllBands = True, Projection = None):
    
        if Projection is not None:
            Projection = SpatialReference(Projection).Export()
            self.DataSetsInfo['Projection'] = Projection 

        def GetBase(D):
            N = D['Name'].replace('.', ':').split(':')
            return f'{N[0]}_{N[-1]}' 
            
        if Variable is None:
            ExtInfo = [(i, f"{self.Output}/{GetBase(D)}%s{self.EXT}" ) 
                       for i, D in self.DataSetsInfo.iterrows()]    
        else:
            Variable = IterOBJ(Variable)
            ExtInfo = [(i, f"{self.Output}/{GetBase(D)}%s{self.EXT}" ) 
                       for i, D in self.DataSetsInfo.iterrows() if D['VarName'] in Variable]
        
        Result = []
        for idx, OutFileBase in ExtInfo:
            GDALDataSet = self.DataSetsInfo.loc[idx, 'GDALDataset']
            
            if ExtAllBands is False:
                BandsInfo = [('', None)]    
            else:
                BandsInfo = [(f'_{i + 1}', [i + 1]) for i in range(self.DataSetsInfo.loc[idx, 'Bands'])]

            for c, b in BandsInfo:
                OutFile = OutFileBase % c

                Options = gdal.TranslateOptions(format = 'GTiff',
                                                creationOptions = self.RCOptions,
                                                bandList = b,
                                                outputSRS = Projection,
                                                callback = CallBack, 
                                                callback_data = CallBackData)
    
                GDALResult = gdal.Translate(OutFile, GDALDataSet, options = Options)   
                
            Result.append(DataSet(GDALResult))
            
        return Result