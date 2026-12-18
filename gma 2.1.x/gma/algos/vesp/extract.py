# -*- coding: utf-8 -*-

from .utils import VectorTool, RasterTool

class ExtractToVector(VectorTool):
    
    def __init__(self, Inputs, Output, Format = 'ESRI Shapefile'):
        '''简单矢量处理'''
        if isinstance(Inputs, str):
            Inputs = [Inputs]   
            
        super().__init__(*Inputs, Output = Output, Format = Format)
        self._check_single_layer_()
        self._make_output_dir_()
        
        self.Layer = self.GMALayers[0]
                    
    def SplitFeature(self, FieldName = None, Connector = ''):
        '''将矢量文件中的每个要素【拆分】为单个矢量文件。'''
        
        def _get_field_names_(FieldName):
            if isinstance(FieldName, str):
                FieldName = [FieldName]
            else:
                try:
                    FieldName = list(FieldName)
                except:
                    FieldName = [FieldName]
            for f in FieldName:
                if f not in self.Layer._field_names:
                    raise ValueError(f'Field name "{f}" does not exist!')
            return FieldName
        if FieldName is not None:
            FieldName = _get_field_names_(FieldName)
        Connector = str(Connector)
        
        for ft in self.Layer:

            if FieldName is not None:
                Fields = {k:v for k, v in ft._iter_field_()}
                AddName = [str(Fields.get(n)) for n in FieldName]
            else:
                AddName = [str(ft.FID)]
            
            AddName = Connector.join(AddName)
            Output = self.os.path.join(self.Output, AddName + self.Driver.Extension)

            self.GMACreateLayer(ft, Name = self.Layer.Name, 
                                Proj = self.Layer.SpatRef, 
                                GeomType = self.Layer.GeomType, 
                                Output = Output, 
                                Format = self.Driver)

class ExtractToRaster(RasterTool):
    
    def __init__(self, Inputs, Output, Format = 'GTiff'):
        '''简单矢量处理'''
        if isinstance(Inputs, str):
            Inputs = [Inputs]   
            
        super().__init__(*Inputs, Output = Output, Format = Format)
        self._check_single_layer_()
        self.Layer = self.GMALayers[0]
    
    def ToRaster(self, Resolution = 1, Boundary = None, Attribute = None, NoData = None):
        '''矢量【转栅格】。'''

        ResolutionX, ResolutionY = self.GMAGetXYRes(Resolution)

        # 1 计算 X, Y 分辨率，并配置仿射变换
        if Boundary is None:
            XMin, YMin, XMax, Ymax = self.Layer.Boundary
        else:
            XMin, YMin, XMax, Ymax = self.INITBoundary(Boundary)
        
        if self.env.PixOffset == 1:
            HRX = ResolutionX * 0.5
            HRY = ResolutionY * 0.5
        else:
            HRX = HRY = 0
        
        XMin, YMin, XMax, Ymax = XMin - HRX, YMin + HRY, XMax - HRX, Ymax + HRY
            
        Transform = (XMin, ResolutionX, 0, Ymax, 0, -ResolutionY)

        XLON = int(self.np.ceil((XMax - XMin) / ResolutionX))
        YLAT = int(self.np.ceil((Ymax - YMin) / ResolutionY))
        
        FieldsInfo = self.Layer.FieldsInfo
        # 2 构建转换参数
        if Attribute is None:
            Options = {'burn_values': [1]}
            GMADT = 'Byte'
            GDALDTCode = 1        
        elif Attribute in self.Layer._field_names:
            OGRFDT = FieldsInfo.loc[FieldsInfo['Field Name'] == Attribute, 
                                    'Data Type'].to_list()[0]
            GDALDTCode = self.dtype.OGRFieldDTToGDALCode(OGRFDT)
            
            GMADT = self.dtype.GDALCodeToGMA(GDALDTCode)
            Options = {'options': [f'ATTRIBUTE={Attribute}']}  
        else:
            raise TypeError(f'Attribute name "{Attribute}" does not exist, '
                            f'please choose one from {list(FieldsInfo["Field Name"])}!') 
            
        if NoData is None:   
            NoData = self.dtype.GetDefaultNoDataValue(GMADT)
        else:
            NoData = self.ValueType(NoData, 'real')
        
        # 2.3 创建栅格数据集
        Driver = self._gdal.GetDriverByName(self.Format)
        NewBaseDataSet = self._gdal.Driver_Create(Driver, self.Output, XLON, YLAT, 1, GDALDTCode)
        
        self._gdal.Dataset_SetSpatialRef(NewBaseDataSet, self.Layer.SpatRef._spat_ref)
        self._gdal.Dataset_SetGeoTransform(NewBaseDataSet, Transform) 
        
        BaseBand = self._gdal.Dataset_GetRasterBand(NewBaseDataSet, 1)
        self._gdal.Band_SetNoDataValue(BaseBand, NoData)

        # 3. 转换
        self._gdal.RasterizeLayer(NewBaseDataSet, [1], self.Layer._layer, **Options) 
        
        