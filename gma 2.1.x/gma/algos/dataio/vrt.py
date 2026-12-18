# -*- coding: utf-8 -*-

from .base import ET, env, OpenEx, FileFromMemBuffer, error, tools
from . import dtype, utils

def _init_geom_par_(tranOpts, kwargs):
    ### 格式化几何体
    if 'GeometryType' in kwargs: 
        GeomType = dtype.GetWKBGeomTypeName(kwargs['GeometryType'])
        kwargs['GeometryType'] = GeomType

        if 'dim' not in tranOpts:
            _, SDim = dtype.GetTranGeomTypeName(GeomType[3:], True)
            tranOpts['dim'] = SDim
    
    return tranOpts, kwargs

class VRTElements:
    def __init__(self, element):
        self.element = element
        
    def set_SrcSQL(self, SrcSQL, dialect = "sqlite"): 
        self.set_item('SrcSQL', attr = {'dialect': dialect}, text = SrcSQL)
 
    def set_LayerSRS(self, LayerSRS):
        self.set_item('LayerSRS', text = LayerSRS)
        
    def set_OpenOptions(self, OpenOptions = {}): 
        if OpenOptions == {}:
            return
        open_options_ele = ET.SubElement(self.element, 'OpenOptions') 
        for k, v in OpenOptions.items():
            Option = ET.SubElement(open_options_ele, 'OOI')
            Option.set('key', k)
            Option.text = v

    def set_Fields(self, Fields):
        if isinstance(Fields, dict):
            for n, pars in Fields.items():
                if isinstance(pars, str):
                    self.set_item('Field', attr = {'name': pars})
                else:
                    pars['name'] = n
                    self.set_item('Field', attr = pars)
        elif isinstance(Fields, (list, tuple, set)):
            for fn in Fields:
                self.set_item('Field', attr = {'name': fn})
        else:
            self.set_item('Field', attr = {'name': Fields})
            
    def set_SrcRegion(self, SrcRegion, clip = 'TRUE'):
        self.set_item('SrcRegion', attr = {'clip': clip}, text = SrcRegion)

    def set_Extent(self, Extent):
        exts = ['ExtentXMin', 'ExtentYMin', 'ExtentXMax', 'ExtentYMax']
        for i, ext in enumerate(exts):
            self.set_item(ext, text = Extent[i])
            
    def set_item(self, name, attr = {}, text = None):
        item = ET.SubElement(self.element, name)
        if attr:
            item.attrib = attr
        if text:
            item.text = str(text)

class VRTDataSource:
    
    def __init__(self):
        self.Root = ET.Element('OGRVRTDataSource') 
        
    def _get_VRTLayer_element_(self, NewName = None, BaseElement = None):
        
        ## 0. OGRVRTLayer
        if BaseElement is None:
            OGRVRTLayer = ET.SubElement(self.Root, 'OGRVRTLayer')
        else:
            OGRVRTLayer = ET.SubElement(BaseElement, 'OGRVRTLayer') 

        ### 0.1 设置新图层名
        if NewName is None:
            NewName = utils._RandintName()
        
        OGRVRTLayer.set('name', NewName)

        return OGRVRTLayer
          
    def add_file(self, ds_path, NewName = None, BaseElement = None, **kwargs):
        
        ## 0. OGRVRTLayer
        OGRVRTLayer = self._get_VRTLayer_element_(NewName, BaseElement) 

        VRTPars = VRTElements(OGRVRTLayer)
        VRTPars.set_item('SrcDataSource', text = ds_path)

        for k, v in kwargs.items():
             VRTPars.set_item(k, text = v)

        return VRTPars
    
    def add_layer(self, GMALayer, NewName = None, SrcSQL = None, LayerSRS = None, Fields = {}, 
                  SrcRegion = None, Extent = None, OpenOptions = {}, BaseElement = None, **kwargs
                  ):
        
        ## 0. OGRVRTLayer
        OGRVRTLayer = self._get_VRTLayer_element_(NewName, BaseElement)
        
        ## 1.设置参数
        ### 1.0 数据源
        SrcDataSource = ET.SubElement(OGRVRTLayer, 'SrcDataSource')
        SrcDataSource.text = GMALayer._dataset_link    
        
        ### 1.1 设置其他参数
        VRTPars = VRTElements(OGRVRTLayer)
        
        ## 1.2 数据源中的图层
        if SrcSQL is None:
            ### 1.2.1 使用 gma 图层定义
            SrcLayer = ET.SubElement(OGRVRTLayer, 'SrcLayer')
            SrcLayer.text = GMALayer.Name 
            kwargs['FeatureCount'] = len(GMALayer)
        else:
            ## 1.2.1 使用 SrcSQL 语法筛选
            VRTPars.set_SrcSQL(SrcSQL)
            
        ## 1.3 数据源中 坐标系 
        if LayerSRS:
            VRTPars.set_LayerSRS(LayerSRS)

        ## 1.4 数据图层字段筛选
        VRTPars.set_Fields(Fields)
        
        ## 1.5 图层数据裁剪
        if SrcRegion is None:
            spatial_filter = GMALayer._layer.get_spatial_filter()
            if spatial_filter:
                SrcRegion = spatial_filter.export()
        if SrcRegion:
            VRTPars.set_SrcRegion(SrcRegion)

        ## 1.6 图层数据边界
        if Extent:
            VRTPars.set_Extent(Extent)
  
        ## 1.7 其他打开选项
        VRTPars.set_OpenOptions(OpenOptions)  

        ## n 其他参数
        for k, v in kwargs.items():  
             VRTPars.set_item(k, text = v)         
        
        return VRTPars

    def union_layer(self, *GMALayers, NewName = None, PreserveSrcFID = 'OFF', **kwargs):
        ## 0. OGRVRTUnionLayer
        OGRVRTUnionLayer = ET.SubElement(self.Root, 'OGRVRTUnionLayer')
        
        ## 0.1 设置新图层名
        if NewName is None:
            NewName = utils._RandintName()
        OGRVRTUnionLayer.set('name', NewName)
          
        PreSrcFID = ET.SubElement(OGRVRTUnionLayer, 'PreserveSrcFID')
        PreSrcFID.text = PreserveSrcFID
        
        ## 1.添加图层
        GeomTypes = []
        for GMALayer in GMALayers:
            self.add_layer(GMALayer, BaseElement = OGRVRTUnionLayer, **kwargs)
            
            GeomType = GMALayer.GeomType
            if GeomType not in GeomTypes:
                GeomTypes.append(GeomType)
        
        ## 2.整理几何形状 
        if len(GeomTypes) > 1:
            GeomTypeStr = ''.join(GeomTypes).lower()
            if sum(['point' in GeomTypeStr, 'polygon' in GeomTypeStr, 'line' in GeomTypeStr]) > 1:
                GeometryType = ET.SubElement(OGRVRTUnionLayer, 'GeometryType')
                GeometryType.text = 'wkbGeometryCollection'
        
        return OGRVRTUnionLayer

    def warp_layer(self, *GMALayers, TargetSRS = 'EPSG:4326', SrcSRS = None, **kwargs):
        ## 0. OGRVRTUnionLayer
        OGRVRTWarpedLayer = ET.SubElement(self.Root, 'OGRVRTWarpedLayer')

        ## 1. 添加图层
        for GMALayer in GMALayers:
            self.add_layer(GMALayer, BaseElement = OGRVRTWarpedLayer, **kwargs)
            
        ## 3. 定义投影
        if SrcSRS:
            ly_SRS = ET.SubElement(OGRVRTWarpedLayer, 'SrcSRS')
            ly_SRS.text = SrcSRS

        ## 3. 定义新的投影
        TarSRS = ET.SubElement(OGRVRTWarpedLayer, 'TargetSRS')
        TarSRS.text = TargetSRS
        
        return OGRVRTWarpedLayer

    def to_str(self):
        return ET.tostring(self.Root,encoding = 'utf-8').decode()

    def to_file(self, output = None):
        if output is None:
            output = utils._MEMTempPath('.vrt')     
        FileFromMemBuffer(output, self.to_str()) 
        
        return output
    
    def load_vrt(self, **kwargs):
        vrt_file = self.to_file()
        BaseDS = OpenEx(vrt_file, **kwargs)     
     
        return BaseDS

    def open_vrt(self, **kwargs):

        BaseDS = self.load_vrt()
        from .veds import GMAVectorTranslate
        NewLayer = GMAVectorTranslate(BaseDS, **kwargs)
        BaseDS.un_link() 

        if not env.SQLAllowResultEmpty:
            if len(NewLayer) == 0:
                raise error.TranslateError('Result is empty!')
        
        return NewLayer

    def __str__(self):
        return self.to_str()
    
    def __repr__(self):
        return self.__str__()
    
def build_vrt_ds(*GMALayers, **kwargs):
    
    vrt_ds = VRTDataSource()
    for i, ly in enumerate(GMALayers):
        vrt_ds.add_layer(ly, NewName = f'layer{i + 1}', **kwargs)

    return vrt_ds.to_file()

def execute_sql(vrt_file, SQLStatement, SrcRegion = None, tranOpts = {}, **kwargs):

    tranOpts, kwargs = _init_geom_par_(tranOpts, kwargs)
                
    vrt_ds_sql = VRTDataSource()
    VRTPars = vrt_ds_sql.add_file(vrt_file, **kwargs)
    VRTPars.set_SrcSQL(SQLStatement)

    ## 1.5 图层数据裁剪
    if SrcRegion:
         VRTPars.set_SrcRegion(SrcRegion)

    NewLayer = vrt_ds_sql.open_vrt(**tranOpts)

    return NewLayer

class VRTDataSet(VRTElements):
    
    def __init__(self, **kwargs):
        
        self.Root = ET.Element('VRTDataSet') 
        super().__init__(self.Root)
        self.bands = 0

    def _set_prop_from_ds_(self, ds):

        if self.bands > 1:
            return
            
        attr = {'rasterXSize': str(ds.Columns), 'rasterYSize': str(ds.Rows)}
        self.Root.attrib = attr
        
        SRS = ds.Projection
        if ds.Projection:
            self.set_item('SRS', text = SRS) 

        GeoTransform = ds.GeoTransform 
        if GeoTransform:
            self.set_item('GeoTransform', text = str(GeoTransform)[1:-1])  
     
    def add_VRTDerivedRasterBand(self, fun, *rads, dataType = "Byte", **kwargs):
        
        self.der_element = ET.SubElement(self.Root, 'VRTRasterBand')
        
        ####### 数据
        def add_simpleBandSource(ds_info):
            
            if isinstance(ds_info, (list, tuple)):
                ds, bands = ds_info if len(ds_info) == 2 else (ds_info[0], None)
            else:
                ds, bands = ds_info, None
                
            sel = list(range(1, len(ds) + 1))
            if bands is not None:
                sel = [i for i in tools.keep_iterable(bands) if i in sel]
            
            for b in sel:
                simpleSource = ET.SubElement(self.der_element, 'SimpleSource')
                simpleSource.attrib['relativeToVRT'] = "1"
                sourc_fn = ET.SubElement(simpleSource, 'SourceFilename')
                sourc_fn.text = ds._dataset_link
                sourc_b = ET.SubElement(simpleSource, 'SourceBand')
                sourc_b.text = str(b)
                
        for ds_info in rads:
            add_simpleBandSource(ds_info)
            
        ####### 重建数据集信息
        nor_par = rads[0]
        self._nor_ds = nor_par[0] if isinstance(nor_par, (list, tuple)) else nor_par
        self._set_prop_from_ds_(self._nor_ds)   
        
        self.bands += 1
        self.der_element.attrib = {'dataType': dtype.GetRasterDataTypeName(dataType), 
                                   "band": str(self.bands), 
                                   'subClass':"VRTDerivedRasterBand"}
        
        der = VRTElements(self.der_element)   
        utils.calFun = fun  
        der.set_item('PixelFunctionType', text = 'gma.algos.dataio.utils.vrtRasterFun')
        der.set_item('PixelFunctionLanguage', text = 'Python')
        
        noData = self._nor_ds.NoData
        if noData:
            self.der_element.attrib['NoDataValue'] = str(noData)
            der.set_item('PixelFunctionArguments', attr = {'nodata': str(noData)})
        return der

    def to_str(self):
        return ET.tostring(self.Root, encoding = 'utf-8').decode()

    def to_file(self, output = None):
        if output is None:
            output = utils._MEMTempPath('.vrt')     
        FileFromMemBuffer(output, self.to_str()) 
        return output
    
    def load_vrt(self, **kwargs):
        vrt_file = self.to_file()
        BaseDS = OpenEx(vrt_file, **kwargs)
        return BaseDS

    def open_vrt(self, **kwargs):

        BaseDS = self.load_vrt()
        from gma.algos.dataio.rads import GMARasterTranslate   
        NewDataSet = GMARasterTranslate(BaseDS, **kwargs)
        BaseDS.un_link() 
        
        return NewDataSet
        
    def __str__(self):
        return self.to_str()
        
    def __repr__(self):
        return self.__str__()




 