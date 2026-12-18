# -*- coding: utf-8 -*-
try:
    from .extlib import _gdal, _gdal_array, _ogr, _osr
except:
    try:
        from osgeo import _gdal, _gdal_array, _ogr, _osr
    except:
        raise ImportError('Failed to load gdal kernel!') #from None
    
from ..core import env, check, arrpro
from ..format import get
from ..core import tools, error, data
from ..core.iplib import (os, np, json, io, cached_property, os, 
                          Iterable, pd, lru_cache, ET)

TermProgress_nocb = _gdal.TermProgress_nocb
DataSetIONumPy = _gdal_array.DatasetIONumPy
BandRasterIONumPy = _gdal_array.BandRasterIONumPy
FileFromMemBuffer = _gdal.FileFromMemBuffer
RasterizeLayer = _gdal.RasterizeLayer
Unlink = _gdal.Unlink

GeometryTypeToName = _ogr.GeometryTypeToName
GetDataTypeName = _gdal.GetDataTypeName
OpenNumPyArray = _gdal_array.OpenNumPyArray
FileFromMemBuffer = _gdal.FileFromMemBuffer
GetFieldTypeName = _ogr.GetFieldTypeName
FPolygonize = _gdal.FPolygonize
GetDriverByName = _gdal.GetDriverByName

GetLastErrorMsg = _gdal.GetLastErrorMsg

def VSIFRead(VirtualCSVPath):
    # 以读取的方式打开虚拟文件
    VirtualCSVFile = _gdal.VSIFOpenL(VirtualCSVPath, 'r')
    _gdal.VSIFSeekL(VirtualCSVFile, 0, 2)  # 将文件指针移动到文件末尾
    FileSize = _gdal.VSIFTellL(VirtualCSVFile)  # 获取当前文件指针位置
    _gdal.VSIFSeekL(VirtualCSVFile, 0, 0)  # 将文件指针移动到文件开头

    ATIO = _gdal.VSIFReadL(1, FileSize, VirtualCSVFile)
    _gdal.VSIFCloseL(VirtualCSVFile)
    
    return ATIO

def CreateBaseGeometryFromStr(GeomStr):
    '''从 字符串创建 几何体'''
    CType = ['Wkt', 'Json', 'EsriJson', 'GML', 'Wkb']
    for Type in CType:
        try:
            OGRGeom = eval(f'_ogr.CreateGeometryFrom{Type}')(GeomStr)          
            if OGRGeom is not None:
                if OGRGeom.is_empty() is False:
                    return OGRGeom
        except:
            pass
    
def CreateBaseGeometryFromPoints(Points, GeomType):
    StrPoints = str(Points).replace('(', '[').replace(')', ']')
    for i in range(4):
        JSONP = '{"type":"%s", "coordinates":%s}' % (GeomType, StrPoints)
        OGRGeom = _ogr.CreateGeometryFromJson(JSONP)
  
        if OGRGeom is not None:
            if OGRGeom.is_empty() is False:
                return OGRGeom
        StrPoints = f'[{StrPoints}]'
        
def CreateBaseFeature(feature_defn = None, field_defns = None):
    
    if feature_defn is None:
        feature_defn = BaseFeatureDefn()
        
    if field_defns:
        field_defns = tools.keep_iterable(field_defns)
        for field_defn in field_defns:
            feature_defn.add_field_defn(field_defn)   
        
    OGRFeature = BaseFeature(feature_defn)
    return OGRFeature

def CreateBaseFeatureDefn(field_defns = None):
    
    feature_defn = BaseFeatureDefn()
    if field_defns:    
        field_defns = tools.keep_iterable(field_defns) 
        for field_defn in field_defns:
            feature_defn.add_field_defn(field_defn) 
        
    return feature_defn

def CreateBaseFieldDefn(name, field_type = 0, precision = None, width = None):
    
    oFieldID = BaseFieldDefn(name, field_type)
    if precision:
        oFieldID.set_precision(precision)
    if width:
        oFieldID.set_precision(width)
    
    return oFieldID

def OpenEx(in_put, *args, **kwargs):
    
    opt = env.GeoConfig.get("VeOpenOpt", [])
    if 'open_options' in kwargs:
        opt = opt + kwargs['open_options'] 
        kwargs['open_options'] = opt

    return _gdal.OpenEx(in_put, *args, **kwargs)

def LoadJson(JsonText):
    ''''''
    try:
        JsonDict = eval(JsonText)
    except:
        JsonDict = json.load(io.StringIO(JsonText))
    return JsonDict

GeomTranErrors = {
    _ogr.OGRERR_NONE: "NONE",
    _ogr.OGRERR_NOT_ENOUGH_DATA: "NOT_ENOUGH_DATA",
    _ogr.OGRERR_NOT_ENOUGH_MEMORY: "NOT_ENOUGH_MEMORY",
    _ogr.OGRERR_UNSUPPORTED_GEOMETRY_TYPE: "UNSUPPORTED_GEOMETRY_TYPE",
    _ogr.OGRERR_UNSUPPORTED_OPERATION: "UNSUPPORTED_OPERATION",
    _ogr.OGRERR_CORRUPT_DATA: "CORRUPT_DATA",
    _ogr.OGRERR_FAILURE: "FAILURE",
    _ogr.OGRERR_UNSUPPORTED_SRS: "UNSUPPORTED_SRS",
    _ogr.OGRERR_INVALID_HANDLE: "INVALID_HANDLE"
    }

# _ogr._UseExceptions()
# _gdal._UseExceptions()
# _osr._UseExceptions()

_gdal.SetConfigOption('GTIFF_VIRTUAL_MEM_IO', 'IF_ENOUGH_RAM')
_gdal.SetConfigOption('OGR_ENABLE_PARTIAL_REPROJECTION', 'TRUE')
_gdal.PushErrorHandler('CPLQuietErrorHandler')
_gdal.SetConfigOption('OGR_SQLITE_SYNCHRONOUS', 'OFF')
_gdal.SetConfigOption('SQLITE_USE_OGR_VFS', 'YES')
_gdal.SetConfigOption('GDAL_CONTINUE_ON_ERROR', 'YES')  # 尝试让GDAL在遇到错误时继续执行
_gdal.SetConfigOption('GDAL_VRT_ENABLE_PYTHON', 'YES')
_gdal.SetConfigOption('GDAL_ARRAY_OPEN_BY_FILENAME', 'TRUE')
# _gdal.SetConfigOption('OGR_GPKG_NUM_THREADS', '4')


########################################################## 基类
class BaseDataSet: 
    '''Base DataSet.'''

    def __init__(self, *args, **kwargs):
        raise AttributeError("No constructor defined!")

    def add_layer(self, BaseLayer, NewName = None, **kwargs):

        if NewName is None:
            NewName = BaseLayer.name

        NewLayer = _gdal.Dataset_CopyLayer(self, BaseLayer, NewName, **kwargs)
        _ogr.Layer_SyncToDisk(NewLayer)

    @property
    def bands(self):
        return _gdal.Dataset_RasterCount_get(self)

    @property
    def columns(self):
        return _gdal.Dataset_RasterXSize_get(self)
    
    @property
    def rows(self):
        return _gdal.Dataset_RasterYSize_get(self)   
 
    def create_layer(self, name, **kwargs):
        new_layer = _gdal.Dataset_CreateLayer(self, name, **kwargs)
        return new_layer
    
    def delete_layer(self, layer_id = 0):
        _gdal.Dataset_DeleteLayer(self, layer_id)

    @cached_property
    def driver(self):
        Driver = _gdal.Dataset_GetDriver(self)
        return _gdal.Driver_ShortName_get(Driver)
    
    def flush_cache(self):
        _gdal.Dataset_FlushCache(self)    
        
    @property
    def file_list(self):
        return _gdal.Dataset_GetFileList(self)
        
    @property
    def geo_transform(self):
        return _gdal.Dataset_GetGeoTransform(self)
    
    def get_band(self, bid):   
        return _gdal.Dataset_GetRasterBand(self, bid)

    def get_layer(self, layer_id_or_name):

        if isinstance(layer_id_or_name, int):
            layer = _gdal.Dataset_GetLayerByIndex(self, layer_id_or_name)
        else:
            layer = _gdal.Dataset_GetLayerByName(self, layer_id_or_name)
        
        if layer is None:
            raise RuntimeError(f'Cannot get the Layer({layer_id_or_name}).')
        
        return layer
    
    def get_sub_dataset(self, DSIDOrName = 0):

        if isinstance(DSIDOrName, int):
            ds_info = self._dataset_info
            if len(ds_info) > 0:
                FileInfo = list(ds_info.values())[DSIDOrName]
            else:
                FileInfo = ''
        else:
            FileInfo = self._dataset_info[DSIDOrName]
            
        NewDataBase = _gdal.OpenEx(FileInfo)

        return NewDataBase
    
    def get_item(self, i):
        
        if i < self.raster_count:
            return 'DataSet', i, self.get_sub_dataset(i)
        else:
            i1 = i - self.raster_count
            return 'Layer', i1, self.get_layer(i1)
    
    @property
    def info(self):
        '''Source information.'''
        opt = ['-json', '-mdd', 'all']
        MeStr = _gdal.InfoInternal(self, _gdal.new_GDALInfoOptions(opt))
        return MeStr

    @cached_property
    def linked_path(self):
        '''DataSet path link.--> str'''
        path = _gdal.MajorObject_GetDescription(self)
        return path.replace('\\', '/')
    
    @property
    def metadata(self):
        '''DataBase metadata. -> dict'''
        MeDict = LoadJson(self.info)
        return MeDict.get('metadata', {})     
    
    @property
    def name(self):
        '''Raster Name.--> str'''
        Des = self.linked_path.replace('"', '')
        file_name = os.path.basename(Des)
        if ':' in file_name:
            return file_name.split(":")[-1]
        else:
            return os.path.splitext(file_name)[0]
        
    @property
    def ra_data_type(self):
        '''Raster data type.--> str'''
        if self.ra_shape[0] == 0:
            return 'Byte'
        band = _gdal.Dataset_GetRasterBand(self, 1)
        type_code = _gdal.Band_DataType_get(band)
        
        return _gdal.GetDataTypeName(type_code)   
 
    @property
    def ra_shape(self):
        '''The number of raster bands.--> int'''
        return (self.bands, self.rows, self.columns)
    
    def write_array(self, ar, x_off, y_off, band_list = None, **kwargs):
        '''Set array to dataset.'''
        
        if not isinstance(ar, np.ndarray):
            ar = np.array(ar)  
        
        if ar.ndim == 2:
            ar = ar[None, :, :]
     
        band_list = list(range(1, len(ar) + 1)) if band_list is None else band_list
        
        # dcode = 7 if ar.dtype.kind != 'c' else 11
        dcode = _gdal.Band_DataType_get(self.get_band(1))
        
        from .dtype import RasterToNumpyDataType
        npdt = RasterToNumpyDataType(dcode) 
        if npdt != ar.dtype:
            ar = ar.astype(npdt)
        
        y_size, x_size = ar.shape[1:]
        ret = _gdal_array.DatasetIONumPy(self, 1, x_off, y_off, x_size, y_size,
                                         ar, dcode, 0, band_list = band_list, **kwargs)
        
        if ret != 0:
            raise RuntimeError(GetLastErrorMsg())
            
        self.flush_cache()    
        
        return ret

    def save_layer(self, Output = None, Format = None, **kwargs):
        
        from .utils import CreateVectorEx
        from .warp import VectorTranslate

        NewBaseDataSet = CreateVectorEx(Output, Format)
        kwargs.update(dict(skipFailures = True))

        Output = NewBaseDataSet.linked_path
        VectorTranslate(self, Output, **kwargs)
 
        return OpenEx(Output)
   
    def set_geo_transform(self, transform):
        _gdal.Dataset_SetGeoTransform(self, transform)  
        self.flush_cache()

    def set_metadata(self, metadata):
        _gdal.MajorObject_SetMetadata(self, metadata)
        self.flush_cache()
        
    def set_spat_ref(self, spat_ref):
        _gdal.Dataset_SetSpatialRef(self, spat_ref)   
        self.flush_cache()
        
    @property
    def spat_ref(self):
        '''Spatial Reference. -> SpatialReference'''
        return _gdal.Dataset_GetSpatialRef(self)
    
    def un_link(self):
        '''DataSet path link.--> str'''
        
        base_name = os.path.basename(self.linked_path)
        temp_files = _gdal.ReadDir(env.WorkSpace)
        
        for f in temp_files:
            if base_name in f:
                f_path = f'{env.WorkSpace}/{f}'
                Unlink(f_path)

    @property
    def _dataset_info(self):
        '''Data Info.'''
        SDMeta = self.metadata.get('SUBDATASETS', {})

        if SDMeta:
            N, D = [], []
            for k, v in SDMeta.items():
                if k.endswith('_NAME'):
                    N.append(v) 
                if k.endswith('_DESC'):
                    D.append(v.split()[1])  
            SDDict = dict(zip(D, N))    
        else: 
            SDDict = {}
            if (_gdal.Dataset_RasterCount_get(self) != 0):
                Path = self.linked_path.replace('"', '')
                Name = os.path.basename(Path).split('.')[0]
                SDDict[Name] = Path
    
        return SDDict
    
    @property
    def layer_count(self):
        '''The number of layer.'''
        return _gdal.Dataset_GetLayerCount(self)

    @property
    def layer_names(self):
        LayersName = [_ogr.Layer_GetName(self.get_layer(i)) for i in range(self.layer_count)]
        return LayersName
    
    @property
    def raster_count(self):
        '''The number of layer.'''
        return len(self._dataset_info)
    
    @property
    def raster_names(self):
        '''The number of layer.'''
        return list(self._dataset_info)

    # @property
    # def _geom_rec(self):
        
    #     geom_cols, geom_fids = [], []
    #     for ly in self:
    #         geom_cols.append(ly.geom_col)
    #         geom_fids.append(ly.geom_fid)

    #     return geom_cols, geom_fids   
    
    @property
    def _jupyter_info(self):
        
        r_data_type = self.ra_data_type
        r_shape = self.ra_shape
        
        sd_spat = self.spat_ref
        if sd_spat is None:
            spat_ref_name = None
        else:
            spat_ref_name = sd_spat.name
            
        return [r_data_type, "%s (Bands) × %s (Rows) × %s (Columns)" % r_shape,
                spat_ref_name, '', '']
    
    def __iter__(self):
        for i in range(self.raster_count + self.layer_count):
            yield self.get_item(i)

    def __contains__(self, layer):
        for lybase in self:
            if layer == lybase:
                return True
        return False

    def __str__(self):
        return self.linked_path

    def __repr__(self):
        return self.linked_path

    __swig_destroy__ = _gdal.delete_Dataset
    
class BaseLayer: 
    '''Base Layer.'''

    def __init__(self, *args, **kwargs):
        raise AttributeError("No constructor defined!")
    
    ######################################################
    def clip(self, MLayer, OutPutLayer, **kwargs):    
        _ogr.Layer_Clip(self, MLayer, OutPutLayer, **kwargs)   
        
    def erase(self, MLayer, OutPutLayer, **kwargs):    
        _ogr.Layer_Erase(self, MLayer, OutPutLayer, **kwargs) 
        
    def identity(self, MLayer, OutPutLayer, **kwargs):    
        _ogr.Layer_Identity(self, MLayer, OutPutLayer, **kwargs)    
        
    def intersection(self, MLayer, OutPutLayer, **kwargs):    
        _ogr.Layer_Intersection(self, MLayer, OutPutLayer, **kwargs)
        
    def sym_difference(self, MLayer, OutPutLayer, **kwargs):    
        _ogr.Layer_SymDifference(self, MLayer, OutPutLayer, **kwargs)     
        
    def union(self, MLayer, OutPutLayer, **kwargs):    
        _ogr.Layer_Union(self, MLayer, OutPutLayer, **kwargs)          
        
    def update(self, MLayer, OutPutLayer, **kwargs):    
        _ogr.Layer_Update(self, MLayer, OutPutLayer, **kwargs)   
        
    #######################################################
    
    def create_new_field(self, name, ftype, *args):
        FieldD = BaseFieldDefn(name, ftype) 
        if args:
            FieldD.set_precision(args[0])
            FieldD.set_width(args[1])
        try:
            self.set_field(FieldD)
        except:
            pass
        
    @property
    def extent(self):    
        return _ogr.Layer_GetExtent(self)        
        
    @property
    def feature_count(self):
        '''The number of feature. -> int'''
        return _ogr.Layer_GetFeatureCount(self)
    
    @property    
    def feature_defn(self):
        return _ogr.Layer_GetLayerDefn(self) 

    @property
    def fid_col(self):
        _fid_c = _ogr.Layer_GetFIDColumn(self)
        if _fid_c == '':
            _fid_c = 'ROWID' 
        return _fid_c
    
    @property
    def field_count(self):
        '''Field names. -> list''' 
        return self.feature_defn.field_count   
    
    @property
    def field_names(self):
        '''Field names. -> list''' 
        return [fdn.name for fdn in self.feature_defn]
    
    @property
    def first_fid(self):
        _ogr.Layer_ResetReading(self)
        ft = _ogr.Layer_GetNextFeature(self)
        return ft.fid
    
    @property    
    def geom_col(self):    
        _geom_c = _ogr.Layer_GetGeometryColumn(self)
        if _geom_c == '':
            if self.geom_type is not None:
               _geom_c = 'geometry'   
        return _geom_c
    
    @property
    def geom_type(self):

        geom_code = _ogr.Layer_GetGeomType(self)
        
        gt = GeometryTypeToName(geom_code).replace(' ', '').split('(')[0]
        if gt.lower() == 'none':
            gt = None
        elif 'unrecognized' in gt.lower():
            gt = None

        return gt    
    
    def get_feature(self, fid):        
        return _ogr.Layer_GetFeature(self, fid)   

    def set_field(self, BaseFieldDefn):
        _ogr.Layer_CreateField(self, BaseFieldDefn)
    
    def get_spatial_filter(self):
        return _ogr.Layer_GetSpatialFilter(self)    
    
    def get_BaseDataSet(self):
        return _ogr.Layer_GetDataSet(self)
    
    @property
    def _jupyter_info(self):
        g_type = self.geom_type
        ft_count = self.feature_count
        fd_count = self.field_count
        geom_col = self.geom_col
        fid_col = self.fid_col
        
        ly_spat = self.spat_ref
        if ly_spat is None:
            spat_ref_name = ''
        else:
            spat_ref_name = ly_spat.name
            
        if g_type:
            geom_name = 'Geometries'
        else:
            geom_name = 'Rows'      
            g_type = ''

        return [g_type, f"{ft_count} ({geom_name}) × {fd_count} (Fields)",
                spat_ref_name, geom_col, fid_col]

    @property
    def name(self):
        return _ogr.Layer_GetName(self)

    def re_reading(self):    
        _ogr.Layer_ResetReading(self)
        
    def rename(self, new_name):  
        _ogr.Layer_Rename(self, new_name)
        
    def save(self, Output = None, Format = None, **kwargs):

        from .utils import CreateVectorEx
        NewBaseDataSet = CreateVectorEx(Output, Format)
        NewBaseDataSet.add_layer(self, self.name)
        
        return NewBaseDataSet
    
    def set_feature(self, NewBaseFeature):
        SetTypes = ['Upsert', 'Create', 'Set']
        for st in SetTypes:
            try:
                eval(f'_ogr.Layer_{st}Feature')(self, NewBaseFeature)
                return
            except:
                pass
            
    def set_spatial_filter(self, geom):
        _ogr.Layer_SetSpatialFilter(self, geom)
                  
    @property
    def spat_ref(self):
        '''Spatial Reference. -> SpatialReference'''
        return _ogr.Layer_GetSpatialRef(self)
    
    def to_dataset(self):
        return _ogr.Layer_GetDataSet(self)
  
    def __iter__(self):
        _ogr.Layer_ResetReading(self)
        while True:
            base_ft = _ogr.Layer_GetNextFeature(self)
            if not base_ft:
                break
            yield base_ft

    def __str__(self):
        return self.name

    def __repr__(self):
        return self.name
           
class BaseFeature: 
    '''Base Feature.'''
    def __init__(self, *args, **kwargs):
        '''FeatureDefn'''
        _ogr.Feature_swiginit(self, _ogr.new_Feature(*args, **kwargs))
        
    def copy(self):
        
        new_ft = self.empty()
        new_ft.set_from(self)

        return new_ft
    
    def empty(self):
        return BaseFeature(self.feature_defn)     
    
    @property
    def feature_defn(self):
        return _ogr.Feature_GetDefnRef(self)  
    
    @property
    def fid(self):
        return _ogr.Feature_GetFID(self)
    
    @property    
    def geom(self):
        return _ogr.Feature_GetGeometryRef(self)    

    def set_fid(self, fid):
        _ogr.Feature_SetFID(self, fid)
        
    def set_field(self, name_or_id, *args):
        _ogr.Feature_SetField(self, name_or_id, *args)
        
    def set_from(self, new_ft):
        _ogr.Feature_SetFrom(self, new_ft)
        
    def set_geom(self, geom):
        _ogr.Feature_SetGeometry(self, geom) 

    def get_field_defn(self, i):
        return _ogr.Feature_GetFieldDefnRef(self, i)

    def _get_field_value_(self, fdn, i):
        
        data_type = fdn.data_type
        if data_type == 12:
            value = _ogr.Feature_GetFieldAsInteger64(self, i)
        elif data_type == 2:
            value = _ogr.Feature_GetFieldAsDouble(self, i)
        elif data_type == 5:
            value = _ogr.Feature_GetFieldAsStringLis(self, i)
        elif data_type == [1, 13]:
            value = _ogr.Feature_GetFieldAsInteger64List(self, i)
        elif data_type == 3:
            value = _ogr.Feature_GetFieldAsDoubleList(self, i)
        else:
            try:
                value = _ogr.Feature_GetFieldAsString(self, i)
            except:
                value = _ogr.Feature_GetFieldAsBinary(self, i)  
                
        return value

    __swig_destroy__ = _ogr.delete_Feature
    
class BaseGeometry:
    '''Base Geometry.'''
    def __init__(self, *args, **kwargs):
        '''type=wkbUnknown, wkt=None, wkb=0, gml=None'''
        _ogr.Geometry_swiginit(self, _ogr.new_Geometry(*args, **kwargs))
        
    def add_geometry(self, *args):
        return _ogr.Geometry_AddGeometry(self, *args)
    
    def add_point(self, *args, **kwargs):
        return _ogr.Geometry_AddPoint(self, *args, **kwargs)        
        
    @property
    def area(self, *args):
        return _ogr.Geometry_GetArea(self, *args)

    @property
    def centroid(self, *args):
        return _ogr.Geometry_Centroid(self, *args).get_points()

    def close_rings(self, *args):
        return _ogr.Geometry_CloseRings(self, *args)

    def copy(self):
        return _ogr.Geometry_Clone(self)

    def export(self, Type = 'IsoWkt'):

        MM = ['GML', 'IsoWkb', 'IsoWkt', 'Json', 'KML', 'Wkb', 'Wkt']
        if Type not in MM:
            raise ValueError(f'Please select the type from {MM}!')
        ex_geom = eval(f'_ogr.Geometry_ExportTo{Type}(self)')
        return ex_geom
    
    @property
    def extent(self):
        return _ogr.Geometry_GetEnvelope(self)    
    
    @property    
    def geom_count(self):
        count = _ogr.Geometry_GetGeometryCount(self)
        return count
    
    def geom_test(self, MGeom = None, method = 'Contains', **kwargs):
        
        md = eval(f'_ogr.Geometry_{method}')
        
        if MGeom is None:
            return md(self, **kwargs)
        else:
            return md(self, MGeom, **kwargs)    
    
    @property
    def geom_type(self):
        geom_code = _ogr.Geometry_GetGeometryType(self)
        
        gt = GeometryTypeToName(geom_code).replace(' ', '').split('(')[0]
        if gt.lower() == 'none':
            gt = None
        elif 'unrecognized' in gt.lower():
            gt = None

        return gt
    
    def get_points(self, ndim = 2):
        
        if self.is_empty():
            return [[]]
        return _ogr.Geometry_GetPoints(self, ndim)
    
    def get_sub_geom(self, i):
    
        return _ogr.Geometry_GetGeometryRef(self, i)

    def goverlay(self, MGeom, method = 'Difference', **kwargs):
        ''' '''
        md = eval(f'_ogr.Geometry_{method}')
        return md(self, MGeom, **kwargs)

    # def goverlay_test(self, MGeom, method = 'Difference', **kwargs):
    #     ''' '''
    #     md = eval(f'_ogr.Geometry_{method}')
    #     return md(self, MGeom, **kwargs)
    
    def is_empty(self):
        return _ogr.Geometry_IsEmpty(self)   
    
    @property
    def length(self, *args):
        return _ogr.Geometry_Length(self, *args)
    
    @property
    def point_on_surface(self, *args):
        return _ogr.Geometry_PointOnSurface(self, *args).get_points()
    
    def self_tran(self, *args, method = 'Simplify', **kwargs):  
        md = eval(f'_ogr.Geometry_{method}')
        return md(self, *args, **kwargs)
    
    # def self_test(self, *args, method = 'Simplify', **kwargs):  
    #     md = eval(f'_ogr.Geometry_{method}')
    #     return md(self, *args, **kwargs)

    def set_spat_ref(self, BaseSpatialReference):
        return _ogr.Geometry_AssignSpatialReference(self, BaseSpatialReference)

    @property
    def spat_ref(self):
        return _ogr.Geometry_GetSpatialReference(self)

    def transform(self, GeomTran):
        return _ogr.Geometry_Transform(self, GeomTran)    
    
    def __iter__(self):
        ''''''
        NumGeom = self.geom_count
        if NumGeom >= 1:
            for i in range(NumGeom):
                geom = _ogr.Geometry_GetGeometryRef(self, i)
                if geom.is_empty() == False:
                    yield geom
        else:
            yield self
            
    def __getitem__(self, gid):
        return _ogr.Geometry_GetGeometryRef(self, gid)

    __swig_destroy__ = _ogr.delete_Geometry
    
class BaseDriver:
    '''Base Driver.'''
    def __init__(self, *args, **kwargs):
        raise AttributeError("No constructor defined")
        
    def create(self, path, xsize, ysize, bands = 1, dtype = 0, options = []):
        return _gdal.Driver_Create(self, path, xsize, ysize, bands, dtype, options)
        
# class BaseDataSource:
#     '''Base DataSource.'''
#     def __init__(self, *args, **kwargs):
#         raise AttributeError("No constructor defined")

#     __swig_destroy__ = _ogr.delete_DataSource
    
class BaseFeatureDefn:
    '''Base Feature Defn.'''
    def __init__(self, *args, **kwargs):
        '''name_null_ok=None'''
        _ogr.FeatureDefn_swiginit(self, _ogr.new_FeatureDefn(*args, **kwargs))
        
    def add_field_defn(self, FieldDefn):
        _ogr.FeatureDefn_AddFieldDefn(self, FieldDefn)
        
    @property
    def field_count(self):
        '''Field names. -> list'''
        return _ogr.FeatureDefn_GetFieldCount(self)  
        
    @property
    def field_names(self):
        '''Field names. -> list''' 
        return [fdn.name for fdn in self]

    def _get_field_id_(self, field_name):
        '''Get the field id by the name. -> int''' 
        for i, fdn in enumerate(self):
            if fdn.name == field_name:
                return i
        return -1
    
    def _get_fdn_by_idx_(self, idx):
        return _ogr.FeatureDefn_GetFieldDefn(self, idx)
    
    def __iter__(self):
        for i in range(self.field_count):
            yield self._get_fdn_by_idx_(i)
            
    def __iter_field_info__(self):
        '''Field names. -> list''' 
        for fdn in self:
            yield {fdn.name: [fdn.data_type_name, fdn.precision, fdn.width]}
                               
    __swig_destroy__ = _ogr.delete_FeatureDefn    
    
class BaseInfoOptions:
    '''Base Info.'''
    def __init__(self, *args):
        '''char ** options'''
        _gdal.GDALInfoOptions_swiginit(self, _gdal.new_GDALInfoOptions(*args))
        
    __swig_destroy__ = _gdal.delete_GDALInfoOptions
    
class BaseAreaOfUse:
    '''Base AreaOfUse.'''
    def __init__(self, *args):
        '''west_lon_degree,south_lat_degree, east_lon_degree,north_lat_degree, name'''
        _osr.AreaOfUse_swiginit(self, _osr.new_AreaOfUse(*args))
        
    __swig_destroy__ = _osr.delete_AreaOfUse
    
class BaseFieldDefn:
    '''Base Field Defn.'''

    def __init__(self, *args, **kwargs):
        '''name_null_ok="unnamed", field_type=OFTString'''
        _ogr.FieldDefn_swiginit(self, _ogr.new_FieldDefn(*args, **kwargs))
        
    @property
    def data_type(self, *args):
        return _ogr.FieldDefn_GetType(self, *args)
    
    @property
    def data_type_name(self, *args):
        return _ogr.FieldDefn_GetTypeName(self, *args)
    
    @property    
    def name(self, *args):
        return _ogr.FieldDefn_GetName(self, *args)
    
    @property
    def precision(self, *args):
        return _ogr.FieldDefn_GetPrecision(self, *args)

    def set_precision(self, precision, *args):
        _ogr.FieldDefn_SetPrecision(self, precision, *args)

    def set_width(self, width, *args):
        _ogr.FieldDefn_SetWidth(self, width, *args)
        
    @property
    def width(self, *args):
        return _ogr.FieldDefn_GetWidth(self, *args)
 
    __swig_destroy__ = _ogr.delete_FieldDefn
    
class BaseCoordinateTransformation(object):
    '''Base Coordinate Transformation.'''

    def __init__(self, *args):
        """SpatialReference src, SpatialReference dst, 
        CoordinateTransformationOptions options
        """
        _osr.CoordinateTransformation_swiginit(self, _osr.new_CoordinateTransformation(*args))
    __swig_destroy__ = _osr.delete_CoordinateTransformation
    
    def TransformPoints(self, *args):
        return _osr.CoordinateTransformation_TransformPoints(self, *args)
    
class BaseColorTable:
    r"""Base Color Table."""

    def __init__(self, *args, **kwargs):
        r"""GDALPaletteInterp palette=GPI_RGB"""
        _gdal.ColorTable_swiginit(self, _gdal.new_ColorTable(*args, **kwargs))
    __swig_destroy__ = _gdal.delete_ColorTable

    def GetCount(self, *args):
        return _gdal.ColorTable_GetCount(self, *args)

    def GetColorEntry(self, *args):
        return _gdal.ColorTable_GetColorEntry(self, *args)

    def SetColorEntry(self, *args):
        return _gdal.ColorTable_SetColorEntry(self, *args)

    def CreateColorRamp(self, *args):
        return _gdal.ColorTable_CreateColorRamp(self, *args)
    
class BaseSpatialReference: 
    '''Base Spatial Reference.'''
    def __init__(self, *args, **kwargs):
        this = _osr.new_SpatialReference(*args, **kwargs)
        _osr.SpatialReference_swiginit(self, this)
        
    __swig_destroy__ = _osr.delete_SpatialReference
    
    def to_wkt(self):
        return _osr.SpatialReference_ExportToWkt(self)
    
    @property
    def name(self):      
        return _osr.SpatialReference_GetName(self)

class BaseBand:

    def __init__(self, *args, **kwargs):
        raise AttributeError("No constructor defined")

    @property    
    def datatype(self):
        code = _gdal.Band_DataType_get(self)
        return _gdal.GetDataTypeName(code)
    
    @property    
    def nodata(self):
        return _gdal.Band_GetNoDataValue(self) 

    def get_statistics(self, *args):           
        return _gdal.Band_ComputeStatistics(self, *args)   
    
    def get_mask_band(self, *args):           
        return _gdal.Band_GetMaskBand(self, *args)  
    
    def get_color_table(self, *args):
    
        CTable = _gdal.Band_GetColorTable(self)
        if CTable is None:
            return {}
        
        Count = _gdal.ColorTable_GetCount(CTable)
        
        ColorTable = {i:tuple(_gdal.ColorTable_GetColorEntry(CTable, i)) for i in range(Count)}

        return ColorTable
        
    def set_nodata(self, nodata):   
        _gdal.Band_SetNoDataValue(self, nodata)    
        
    def set_statistics(self, *args):           
        _gdal.Band_SetStatistics(self, *args)
        

## 注册 GDAL 功能
#### gdal
_gdal.Dataset_swigregister(BaseDataSet)
_gdal.Driver_swigregister(BaseDriver)
_gdal.GDALInfoOptions_swigregister(BaseInfoOptions)
_gdal.ColorTable_swigregister(BaseColorTable)
_gdal.Band_swigregister(BaseBand)

#### osr
_osr.SpatialReference_swigregister(BaseSpatialReference)
_osr.AreaOfUse_swigregister(BaseAreaOfUse)
_osr.CoordinateTransformation_swigregister(BaseCoordinateTransformation)

#### ogr
_ogr.Layer_swigregister(BaseLayer)
_ogr.Feature_swigregister(BaseFeature)
_ogr.Geometry_swigregister(BaseGeometry)
# _ogr.Driver_swigregister(BaseDriver)
# _ogr.DataSource_swigregister(BaseDataSource)
_ogr.FeatureDefn_swigregister(BaseFeatureDefn)
_ogr.FieldDefn_swigregister(BaseFieldDefn)
