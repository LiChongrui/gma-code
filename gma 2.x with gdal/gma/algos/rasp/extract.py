# -*- coding: utf-8 -*-
from .utils import VectorTool, RasterTool

class ExtractToVector(VectorTool):
    
    def __init__(self, Inputs, Output = None, Format = 'ESRI Shapefile'):
        
        super().__init__(Inputs, Output = Output, Format = Format)
        self._check_single_dataset_()
   
    def ToVector(self, FieldName = 'Value', GeomType = 'MultiPolygon', Band = 1):
        '''
        【栅格转矢量】。将栅格数据转换为矢量数据。
        
        '''
        
        BaseBand = self._gdal.Dataset_GetRasterBand(self.GMADataSets[0]._dataset, 
                                                    Band)
        
        GMAResult = self.GMACreateLayer(Name = f"{self.GMADataSets[0].Name}", 
                                        Output = self.Output,
                                        Proj = self.GMADataSets[0].SpatRef,
                                        GeomType = GeomType,
                                        Format = self.Driver)  

        MaskBand = self._gdal.Band_GetMaskBand(BaseBand)
        
        FieldName = str(FieldName)
        oFieldID = self.GMABaseFieldDefn(FieldName, 0) 
        self._ogr.Layer_CreateField(GMAResult._layer, oFieldID)

        self._gdal.FPolygonize(BaseBand, MaskBand, GMAResult._layer, 0, 
                               callback = self.env.CallBack)


    def Isopleth(self, Interval = 50, Base = 0, Band = 1):
        '''
        等值线。从任何支持的栅格生成等值线！
        '''
        Interval = self.ValueType(Interval, 'ureal')
        Base = self.ValueType(Base, 'real')
        
        BaseBand = self._gdal.Dataset_GetRasterBand(self.GMADataSets[0]._dataset, 
                                                    Band)
        
        GMAResult = self.GMACreateLayer(Name = f"{self.GMADataSets[0].Name}", 
                                        Output = self.Output,
                                        Proj = self.GMADataSets[0].SpatRef,
                                        GeomType = 'UNKNOWN',
                                        Format = self.Driver)  

        CFD = self.GMABaseFieldDefn("ID", 0) 
        self._ogr.Layer_CreateField(GMAResult._layer, CFD)
        CFD = self.GMABaseFieldDefn("ELEV", 2)
        self._ogr.Layer_CreateField(GMAResult._layer, CFD)
        
        NoData = self.GMADataSets[0].NoData
        if NoData is None:
            from ..dataio.dtype import GetDefaultNoDataValue
            NoData = GetDefaultNoDataValue(self.GMADataSets[0].DataType)

        self._gdal.ContourGenerate(BaseBand, Interval, Base, [], 1, 
                                   NoData, GMAResult._layer,
                                   0, 1, callback = self.env.CallBack) 

class ExtractToRaster(RasterTool):
    '''提取分析（到栅格）'''
    def __init__(self, Inputs, Output = None, Format = 'GTiff'):

        super().__init__(Inputs, Output = Output, Format = Format)
        self._check_single_dataset_()
        
    def _remap_range_(self, Remap, NoData, Method):
        '''生成分段函数'''

        try:
            Remap = self.np.array(Remap)[:, :2]
        except:
            raise ValueError('The remap object must be a 2-D array (n × 2).')

        Remap = Remap[~self.np.isnan(Remap[:, 0])] 

        if Method == 'Range':
            Remap = self.np.sort(Remap, axis = 0)
            Symbol = '<='
        elif Method == 'Unique':
            Symbol = '=='
        else:
            raise ValueError(f'Undefined method: {Method}. Please select one from [Range, Unique]!')
        
        CD = [f'Data=={NoData}'] + [f'Data{Symbol}{i}' if self.np.isfinite(i) else 
                                    f'Data{Symbol}self.np.{str(i)}' 
              for i in Remap[:, 0]]
        CondList = ', '.join(CD) 
        
        V = [str(NoData)] + [str(i) if self.np.isfinite(i) else f'self.np.{str(i)}' 
                             for i in Remap[:, 1]]
        Values = ', '.join(V)    
        
        return CondList, Values
    
    def Reclassify(self, Remap, Method = 'Range'):
        '''
        重分类（或更改）栅格中的值。
        '''      
        
        CondList, Values = self._remap_range_(Remap, self.GMADataSets[0].NoData, 
                                              Method)

        Data = self.GMADataSets[0].ToArray()
        
        Data = eval(f'self.np.select([{CondList}], [{Values}], '
                    'default = self.GMADataSets[0].NoData)')
        
        self.GMACreateDataSet(Data, self.Output,
                              Projection = self.GMADataSets[0].Projection,
                              Transform = self.GMADataSets[0].GeoTransform,
                              DataType = self.GMADataSets[0].DataType,
                              NoData = self.GMADataSets[0].NoData, 
                              Format = self.Format)

   