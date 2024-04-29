# -*- coding: utf-8 -*-

from .utils import RasterTool

class MultiExtractToSingle(RasterTool):
    
    def __init__(self, Inputs, Output = None, Format = 'GTiff'):
        if isinstance(Inputs, str):
            Inputs = [Inputs]
        super().__init__(*Inputs, Output = Output, Format = Format)
        
        self._make_output_dir_()
      
    def ToNORRaster(self, Projection = None):
        
        if Projection is not None:
            Projection = self.GMASpatRef(Projection).Export()
            
        for DataSet in self.GMADataSets:
            OutFile = self.os.path.join(self.Output, f'{DataSet.Name}'
                                        f'{self.Driver.Extension}')
            self.GMATranslate(DataSet._dataset, OutFile, 
                              format = self.Format,
                              outputSRS = Projection, 
                              creationOptions = self.RCOptions
                              )
                
