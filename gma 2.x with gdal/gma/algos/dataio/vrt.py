# -*- coding: utf-8 -*-

from .utils import _RandintName, _MEMTempPath
from .base import ET, env, OpenEx, FileFromMemBuffer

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
            NewName = _RandintName()
        OGRVRTLayer.set('name', NewName)
        
        return OGRVRTLayer
          
    def add_file(self, ds_path, SrcSQL = None, NewName = None, BaseElement = None):
        
        ## 0. OGRVRTLayer
        OGRVRTLayer = self._get_VRTLayer_element_(NewName, BaseElement) 
        VRTPars = VRTElements(OGRVRTLayer)
        VRTPars.set_item('SrcDataSource', text = ds_path)
        
        if SrcSQL:
            VRTPars.set_SrcSQL(SrcSQL)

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

        for k, v in kwargs.items():  
             VRTPars.set_item(k, text = v)         
        
        return VRTPars

    def union_layer(self, *GMALayers, NewName = None, PreserveSrcFID = 'OFF', **kwargs):
        ## 0. OGRVRTUnionLayer
        OGRVRTUnionLayer = ET.SubElement(self.Root, 'OGRVRTUnionLayer')
        
        ## 0.1 设置新图层名
        if NewName is None:
            NewName = _RandintName()
        OGRVRTUnionLayer.set('name', NewName)
          
        PreSrcFID = ET.SubElement(OGRVRTUnionLayer, 'PreserveSrcFID')
        PreSrcFID.text = PreserveSrcFID
        
        ## 1.添加图层
        for GMALayer in GMALayers:
            self.add_layer(GMALayer, BaseElement = OGRVRTUnionLayer, **kwargs)
            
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
            output = _MEMTempPath('.vrt')     
        FileFromMemBuffer(output, self.to_str()) 
        
        return output
    
    def load_vrt(self, **kwargs):
        vrt_file = self.to_file()
        BaseDS = OpenEx(vrt_file, **kwargs)     
     
        return BaseDS

    def open_vrt(self, **kwargs):

        BaseDS = self.load_vrt()
        
        if env.VectorAllowVRT is False: 
            from .veds import GMAVectorTranslate
            return GMAVectorTranslate(BaseDS, **kwargs)
        else:
            from .veds import Layer
            return Layer(BaseDS)
        
        # if env.VectorAllowVRT is False:      
        #     NewBaseDS = BaseDS.save_layer(**kwargs)
        #     BaseDS.un_link()
        #     BaseDS = NewBaseDS
            
        # if BaseDS.layer_count == 0:
        #     BaseDS.create_layer(BaseDS.name)
   
        # from .veds import Layer
        # return Layer(BaseDS)

    def __str__(self):
        return self.to_file()
    
    def __repr__(self):
        return self.__str__()
    
def build_vrt_ds(*GMALayers, **kwargs):
    
    vrt_ds = VRTDataSource()
    for i, ly in enumerate(GMALayers):
        vrt_ds.add_layer(ly, NewName = f'layer{i + 1}', **kwargs)

    return vrt_ds.to_file()

def execute_sql(vrt_file, SQLStatement, SrcRegion = None, tranOpts = {}, **kwargs):

    vrt_ds_sql = VRTDataSource()
    VRTPars = vrt_ds_sql.add_file(vrt_file, SQLStatement)

    ## 1.5 图层数据裁剪
    if SrcRegion:
         VRTPars.set_SrcRegion(SrcRegion)
   
    for k, v in kwargs.items():  
         VRTPars.set_item(k, text = v)
    
    NewLayer = vrt_ds_sql.open_vrt(**tranOpts)

    return NewLayer

 