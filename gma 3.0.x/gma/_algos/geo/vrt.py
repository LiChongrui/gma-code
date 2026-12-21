# -*- coding: utf-8 -*-

'''虚拟数据集：内存中的栅格镶嵌与多图层查询。'''

from . import (xet, env, error, tools, dtypes)
from .base import (randint_name, mem_temp_path, write_bstr)

class VRTElements:
    def __init__(self, element):
        self._element = element

    def set_src_sql(self, sql, dialect = "sqlite"):
        self.set_item('SrcSQL', attr = {'dialect': dialect}, text = sql)

    def set_layer_crs(self, crs):
        self.set_item('LayerSRS', text = crs)

    def set_open_options(self, options = None):
        options = {} if options is None else options
        if options == {}:
            return
        open_options_ele = xet.SubElement(self._element, 'OpenOptions')
        for k, v in options.items():
            option = xet.SubElement(open_options_ele, 'OOI')
            option.set('key', k)
            option.text = v

    def set_fields(self, fields):
        if isinstance(fields, dict):
            for n, pars in fields.items():
                if isinstance(pars, str):
                    self.set_item('Field', attr = {'name': pars})
                else:
                    pars['name'] = n
                    self.set_item('Field', attr = pars)

        elif isinstance(fields, (list, tuple, set)):
            for fn in fields:
                self.set_item('Field', attr = {'name': fn})
        else:
            self.set_item('Field', attr = {'name': fields})

    def set_src_region(self, region, clip = 'true'):
        self.set_item('SrcRegion', attr = {'clip': clip}, text = region)

    def set_extent(self, extent):
        exts = ['ExtentXMin', 'ExtentYMin', 'ExtentXMax', 'ExtentYMax']
        for i, ext in enumerate(exts):
            self.set_item(ext, text = extent[i])

    def set_item(self, name, attr = None, text = None):
        attr = {} if attr is None else attr
        item = xet.SubElement(self._element, name)
        if attr:
            item.attrib = attr
        if text:
            item.text = str(text)

    def add_sub_element(self, name):
        sub = xet.SubElement(self._element, name)
        return sub

class VRTGeoDatabase:

    def __init__(self):
        self._root = xet.Element('OGRVRTDataSource')

    def _set_layer_element_(self, new_name = None, base_element = None):

        ## 0. OGRVRTLayer
        if base_element is None:
            layer_ele = xet.SubElement(self._root, 'OGRVRTLayer')
        else:
            layer_ele = xet.SubElement(base_element, 'OGRVRTLayer')

        ### 0.1 设置新图层名
        if new_name is None:
            new_name = randint_name()

        layer_ele.set('name', new_name)

        return layer_ele

    def add_file(self, ds_path, select_name = None, new_name = None,
        base_element = None, gtype = None, **kwargs):

        ## 0. OGRVRTLayer
        layer_ele = self._set_layer_element_(new_name, base_element)

        pars_ele = VRTElements(layer_ele)
        pars_ele.set_item('SrcDataSource', text = ds_path)

        if gtype:
            pars_ele.set_item('GeometryType', text = gtype)

        if select_name:
            pars_ele.set_item('SrcLayer', text = select_name)

        ## n 其他参数
        for k, v in kwargs.items():
             pars_ele.set_item(k, text = v)

        return pars_ele

    def add_layer(self, layer, new_name = None, src_sql = None, layer_crs = None,
        fields = None, src_region = None, extent = None, open_options = None,
        base_element = None, gtype = None, **kwargs):

        ## 0. OGRVRTLayer
        fields = {} if fields is None else fields
        open_options = {} if open_options is None else open_options
        layer_ele = self._set_layer_element_(new_name, base_element)

        ## 1.设置参数
        ### 1.0 数据源
        source_ele = xet.SubElement(layer_ele, 'SrcDataSource')
        source_ele.text = layer.link

        ### 1.1 设置其他参数
        pars_ele = VRTElements(layer_ele)

        ## 1.2 数据源中的图层
        if src_sql is None:
            ### 1.2.1 使用 gma 图层定义
            src_layer = xet.SubElement(layer_ele, 'SrcLayer')
            src_layer.text = layer.name
            kwargs['FeatureCount'] = len(layer)
        else:
            ## 1.2.1 使用 SrcSQL 语法筛选
            pars_ele.set_src_sql(src_sql)

        ## 1.3 数据源中 坐标系
        if layer_crs:
            pars_ele.set_layer_crs(layer_crs)

        ## 1.4 数据图层字段筛选
        pars_ele.set_fields(fields)

        ## 1.5 图层数据裁剪
        if src_region is None:
            spatial_filter = layer.spatial_filter
            if spatial_filter:
                src_region = spatial_filter.to_str()
        if src_region:
            gtype = None  # 与 gtype 参数冲突，只能留一个
            pars_ele.set_src_region(src_region)

        ## 1.6 图层数据边界
        if extent:
            pars_ele.set_extent(extent)

        ## 1.7 其他打开选项
        pars_ele.set_open_options(open_options)

        if gtype:
            if 'Unknown' != gtype:
                pars_ele.set_item('GeometryType', text = gtype)

        ## n 其他参数
        for k, v in kwargs.items():
             pars_ele.set_item(k, text = v)

        return pars_ele

    def union_layer(self, *layers, new_name = None, preserve_src_fid = 'OFF',
        layer_opts = None, **kwargs):
        ## 0. OGRVRTUnionLayer
        layer_opts = [] if layer_opts is None else layer_opts
        layer_ele = xet.SubElement(self._root, 'OGRVRTUnionLayer')

        ## 0.1 设置新图层名
        if new_name is None:
            new_name = randint_name()
        layer_ele.set('name', new_name)

        ## 0.2 设置 PreserveSrcFID
        if preserve_src_fid.upper() in ['ON', True]:
            preserve_src_fid = 'ON'
        else:
            preserve_src_fid = 'OFF'

        ps_fid = xet.SubElement(layer_ele, 'PreserveSrcFID')
        ps_fid.text = preserve_src_fid

        ## 1.添加图层
        gtypes = []
        if layer_opts:
            layer_opts = tools.resize_items(layer_opts, len(layers))
        else:
            layer_opts = [{}] * len(layers)

        for layer, opt in zip(layers, layer_opts):
            opt.update(kwargs)
            self.add_layer(layer, base_element = layer_ele, **opt)
            gtype = layer.gtype
            if gtype not in gtypes:
                gtypes.append(gtype)

        ## 2.整理几何形状
        if len(gtypes) > 1:
            gtypes_str = ''.join(gtypes).lower()
            if sum(
                ['point' in gtypes_str, 'polygon' in gtypes_str, 'line'
                in gtypes_str]) > 1:
                gtype_ele = xet.SubElement(layer_ele, 'GeometryType')
                gtype_ele.text = 'wkbGeometryCollection'

        return layer_ele

    def warp_layer(self, *layers, target_crs = 'EPSG:4326', src_crs = None, **kwargs):
        ## 0. OGRVRTUnionLayer
        layer_ele = xet.SubElement(self._root, 'OGRVRTWarpedLayer')

        ## 1. 添加图层
        for layer in layers:
            self.add_layer(layer, base_element = layer_ele, **kwargs)

        ## 3. 定义投影
        if src_crs:
            src_ele = xet.SubElement(layer_ele, 'SrcSRS')
            src_ele.text = src_crs

        ## 3. 定义新的投影
        tar_ele = xet.SubElement(layer_ele, 'TargetSRS')
        tar_ele.text = target_crs

        return layer_ele

    def to_str(self):
        # xet.indent(self._root, space = "  ", level = 0)
        return xet.tostring(self._root, encoding = 'utf-8') #.decode()

    def to_file(self, output = None):
        if output is None:
            output = mem_temp_path('.vrt')
        write_bstr(output, self.to_str())
        return output

    def open_vrt(self, **kwargs):
        vrt_file = self.to_file()
        from .geodatabase import open_file
        gdb = open_file(vrt_file, **kwargs)
        return gdb

    def open_vector(self, name_or_id = 0, copy = True, **kwargs):
        gdb = self.open_vrt()
        glayer = gdb.get_layer(name_or_id)
        glayer._flush_()

        if not env.SQLAllowResultEmpty:
            if len(glayer) == 0:
                raise error.DriverError('Result is empty!')

        if copy:
            return glayer.copy(**kwargs)
        else:
            return glayer

    def __str__(self):
        return self.to_str()

    def __repr__(self):
        return self.__str__()

def build_vrt_ds(*layers, **kwargs):

    vrt_ds = VRTGeoDatabase()
    for i, ly in enumerate(layers):
        vrt_ds.add_layer(ly, new_name = f'layer{i}', **kwargs)

    return vrt_ds.to_file()

def _init_geom_par_(tran_opts, kwargs):
    ### 格式化几何体
    if 'gtype' in kwargs:

        gtype = dtypes.get_gtype(kwargs['gtype'])
        if 'dim' not in tran_opts:
            tran_opts['dim'] = gtype.dim

        kwargs['gtype'] = gtype.to_sql_wkb()

    return tran_opts, kwargs

def execute_sql(vrt_file, sql, src_region = None, tran_opts = None, **kwargs):

    tran_opts = {} if tran_opts is None else dict(tran_opts)

    tran_opts, kwargs = _init_geom_par_(tran_opts, kwargs)

    vrt_ds_sql = VRTGeoDatabase()

    pars_ele = vrt_ds_sql.add_file(vrt_file, **kwargs)
    pars_ele.set_src_sql(sql)

    ## 1.5 图层数据裁剪
    if src_region:
         pars_ele.set_src_region(src_region)

    glayer = vrt_ds_sql.open_vector(**tran_opts)

    return glayer
