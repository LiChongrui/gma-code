# gma GDAL 引用分层 设计 v4：一族一层

> **本文件只作设计过程留档，不再维护。** 落地后的真实形态、族名、通道名与职责边界
> 见 [design-v5.md](design-v5.md)，下文的方法清单与代码摘录均以 v5 为准。

> v1 让业务层统一写 `self._call_`，只是换了个位置；
> v2 给 274 个 C 函数各写一个单行转发，是机械复制；
> v3 用一个泛型 `Ffi` 加 `__getattr__` 动态解析，族混在一起。
>
> v4 按族切开：一族一个薄层类，共同继承 `FfiBase`，族内方法转发列在类下；
> 业务对象在 `__init__` 里挂一个族层实例，不继承。

## 一、结构

`_ffi.py` 保持单文件，文件内按族分段，每段一个类：

```
_ffi.py
├── 通道        call / call_handle / call_ogre
├── 码表        geom_error_info / vector_tranlate_info
├── 错误状态    get_last_error_msg / get_last_error_code / error_reset
├── 句柄        _HANDLE_KINDS / _handle_error_ / to_handle
├── 基类        FfiBase
├── 族：Driver           DriverFfi
├── 族：ColorTable       ColorTableFfi
├── 族：FeatureDefn      FeatureDefnFfi
├── 族：GCP              GcpFfi
├── 族：Band             BandFfi
├── 族：Dataset          DatasetFfi
├── 族：Feature          FeatureFfi
├── 族：FieldDefn        FieldDefnFfi
├── 族：Layer            LayerFfi
├── 族：SpatialReference SrsFfi
├── 族：Geometry         GeometryFfi
├── 族：Config           ConfigFfi
├── 族：VSI              VsiFfi
└── 族：应用级           AppFfi
```

15 个族类，261 个方法，覆盖当前全部 C 调用点。

## 二、基类

只做一件事：把手上的数据换成该族句柄，收好。

```python
class FfiBase:

    '''Base of the family forwarding layers.'''

    __slots__ = ('_h_',)

    _kind_ = ''

    def __init__(self, data, exact = False):
        self._h_ = to_handle(data, self._kind_, exact)
```

- `data` 必填，句柄在构造时一次换好；没有空壳实例，也不需要哨兵值；
- `exact = True` 时非法输入抛该族异常，`False` 时静默给 `None`；
- 不依赖句柄的入口（取驱动、数驱动）做成静态方法，见下一节。

## 三、族类写法

### DriverFfi — 已落地

```python
class DriverFfi(FfiBase):

    '''Forwarding layer of the driver family.'''

    __slots__ = ()

    _kind_ = 'driver'

    def __init__(self, data, exact = True):

        '''Resolve a driver from its index, its name or its handle.'''

        if isinstance(data, int):
            data = self.get(data)
        elif isinstance(data, str):
            data = self.get_by_name(data) or data

        super().__init__(data, exact)

    @staticmethod
    def get(name): return call(C.GetDriver, name)

    @staticmethod
    def get_by_name(name): return call(C.GetDriverByName, name)

    @staticmethod
    def count(): return call(C.GetDriverCount)

    def short_name(self): return call_handle(self._h_, C.Driver_ShortName_get)
    def long_name(self): return call_handle(self._h_, C.Driver_LongName_get)

    def metadata_item(self, key, domain = ''):
        return call_handle(self._h_, C.MajorObject_GetMetadataItem, key, domain)

    def create(self, path, xsize, ysize, bands, dtype, options):
        return call_handle(self._h_, C.Driver_Create, path, xsize, ysize, bands,
                           dtype, options)
```

四段分明：入参解析、无句柄的静态调用、注入句柄的取值、注入句柄的动作。

族层只覆写 `__init__` 的情形，是这一族的入参本身有歧义——Driver 可以给序号、给名字、给句柄。
其余族一律用基类构造，声明 `_kind_` 即可。

### GeometryFfi — 形态示例（未落地，摘录）

```python
class GeometryFfi(FfiBase):

    '''Forwarding layer of the geometry family.'''

    __slots__ = ()

    _kind_ = 'geometry'

    def clone(self): return call(C.Geometry_Clone, self._h_)
    def area(self): return call(C.Geometry_Area, self._h_)
    def length(self): return call(C.Geometry_Length, self._h_)
    def count(self): return call(C.Geometry_GetGeometryCount, self._h_)
    def geometry_type(self): return call(C.Geometry_GetGeometryType, self._h_)
    def set_point(self, x, y): return call_ogre(self._h_, C.Geometry_SetPoint, x, y)
    def export_to_wkt(self): return call(C.Geometry_ExportToWkt, self._h_)
```

## 四、各族层类与方法清单

方法名规则：去族前缀，去 `Get` / `_get`，余下转 snake。少数缩写按惯例手工定（`envelope_3d`、`add_point_2d`、`gcp_x`）。

### DriverFfi — Driver（7 个，已落地）

| 方法 | C 函数 | 引用 |
|---|---|---:|
| `get` | `GetDriver` | 1 |
| `get_by_name` | `GetDriverByName` | 1 |
| `count` | `GetDriverCount` | 1 |
| `short_name` | `Driver_ShortName_get` | 1 |
| `long_name` | `Driver_LongName_get` | 1 |
| `metadata_item` | `MajorObject_GetMetadataItem` | 1 |
| `create` | `Driver_Create` | 2 |

### GeometryFfi — Geometry（72 个）

| 方法 | C 函数 | 引用 |
|---|---|---:|
| `add_point_2d` | `Geometry_AddPoint_2D` | 1 |
| `add_point_m` | `Geometry_AddPointM` | 1 |
| `add_point_zm` | `Geometry_AddPointZM` | 1 |
| `distance_3d` | `Geometry_Distance3D` | 1 |
| `envelope_3d` | `Geometry_GetEnvelope3D` | 1 |
| `export_to_gml` | `Geometry_ExportToGML` | 1 |
| `export_to_iso_wkb` | `Geometry_ExportToIsoWkb` | 1 |
| `export_to_iso_wkt` | `Geometry_ExportToIsoWkt` | 1 |
| `export_to_json` | `Geometry_ExportToJson` | 1 |
| `export_to_kml` | `Geometry_ExportToKML` | 1 |
| `export_to_wkb` | `Geometry_ExportToWkb` | 1 |
| `export_to_wkt` | `Geometry_ExportToWkt` | 1 |
| `geometry_add_geometry` | `Geometry_AddGeometry` | 1 |
| `geometry_add_point` | `Geometry_AddPoint` | 1 |
| `geometry_area` | `Geometry_Area` | 1 |
| `geometry_assign_spatial_reference` | `Geometry_AssignSpatialReference` | 1 |
| `geometry_boundary` | `Geometry_Boundary` | 1 |
| `geometry_buffer` | `Geometry_Buffer` | 1 |
| `geometry_centroid` | `Geometry_Centroid` | 1 |
| `geometry_clone` | `Geometry_Clone` | 1 |
| `geometry_close_rings` | `Geometry_CloseRings` | 1 |
| `geometry_concave_hull` | `Geometry_ConcaveHull` | 1 |
| `geometry_contains` | `Geometry_Contains` | 1 |
| `geometry_convex_hull` | `Geometry_ConvexHull` | 1 |
| `geometry_crosses` | `Geometry_Crosses` | 1 |
| `geometry_delaunay_triangulation` | `Geometry_DelaunayTriangulation` | 1 |
| `geometry_difference` | `Geometry_Difference` | 1 |
| `geometry_disjoint` | `Geometry_Disjoint` | 1 |
| `geometry_distance` | `Geometry_Distance` | 1 |
| `geometry_empty` | `Geometry_Empty` | 1 |
| `geometry_equals` | `Geometry_Equals` | 1 |
| `geometry_flatten_to2_d` | `Geometry_FlattenTo2D` | 1 |
| `geometry_geodesic_area` | `Geometry_GeodesicArea` | 1 |
| `geometry_geodesic_length` | `Geometry_GeodesicLength` | 1 |
| `geometry_get_envelope` | `Geometry_GetEnvelope` | 1 |
| `geometry_get_geometry_count` | `Geometry_GetGeometryCount` | 1 |
| `geometry_get_geometry_ref` | `Geometry_GetGeometryRef` | 1 |
| `geometry_get_geometry_type` | `Geometry_GetGeometryType` | 1 |
| `geometry_get_points` | `Geometry_GetPoints` | 2 |
| `geometry_get_spatial_reference` | `Geometry_GetSpatialReference` | 1 |
| `geometry_intersection` | `Geometry_Intersection` | 1 |
| `geometry_intersects` | `Geometry_Intersects` | 1 |
| `geometry_is_empty` | `Geometry_IsEmpty` | 1 |
| `geometry_is_measured` | `Geometry_IsMeasured` | 1 |
| `geometry_is_ring` | `Geometry_IsRing` | 1 |
| `geometry_is_simple` | `Geometry_IsSimple` | 1 |
| `geometry_is_valid` | `Geometry_IsValid` | 1 |
| `geometry_length` | `Geometry_Length` | 1 |
| `geometry_make_valid` | `Geometry_MakeValid` | 1 |
| `geometry_normalize` | `Geometry_Normalize` | 1 |
| `geometry_overlaps` | `Geometry_Overlaps` | 1 |
| `geometry_point_on_surface` | `Geometry_PointOnSurface` | 1 |
| `geometry_remove_geometry` | `Geometry_RemoveGeometry` | 1 |
| `geometry_remove_lower_dimension_sub_geoms` | `Geometry_RemoveLowerDimensionSubGeoms` | 1 |
| `geometry_segmentize` | `Geometry_Segmentize` | 1 |
| `geometry_set3_d` | `Geometry_Set3D` | 1 |
| `geometry_set_measured` | `Geometry_SetMeasured` | 1 |
| `geometry_set_point` | `Geometry_SetPoint` | 1 |
| `geometry_set_precision` | `Geometry_SetPrecision` | 1 |
| `geometry_simplify` | `Geometry_Simplify` | 1 |
| `geometry_simplify_preserve_topology` | `Geometry_SimplifyPreserveTopology` | 1 |
| `geometry_swap_xy` | `Geometry_SwapXY` | 1 |
| `geometry_sym_difference` | `Geometry_SymDifference` | 1 |
| `geometry_touches` | `Geometry_Touches` | 1 |
| `geometry_transform` | `Geometry_Transform` | 1 |
| `geometry_unary_union` | `Geometry_UnaryUnion` | 1 |
| `geometry_union` | `Geometry_Union` | 1 |
| `geometry_within` | `Geometry_Within` | 1 |
| `set_point_2d` | `Geometry_SetPoint_2D` | 1 |
| `set_point_m` | `Geometry_SetPointM` | 1 |
| `set_point_zm` | `Geometry_SetPointZM` | 1 |
| `wkb_size` | `Geometry_WkbSize` | 1 |

### SrsFfi — SpatialReference（33 个）

| 方法 | C 函数 | 引用 |
|---|---|---:|
| `spatial_reference_auto_identify_epsg` | `SpatialReference_AutoIdentifyEPSG` | 1 |
| `spatial_reference_clone` | `SpatialReference_Clone` | 1 |
| `spatial_reference_clone_geog_cs` | `SpatialReference_CloneGeogCS` | 1 |
| `spatial_reference_export_to_mi_coord_sys` | `SpatialReference_ExportToMICoordSys` | 1 |
| `spatial_reference_export_to_pci` | `SpatialReference_ExportToPCI` | 1 |
| `spatial_reference_export_to_pretty_wkt` | `SpatialReference_ExportToPrettyWkt` | 1 |
| `spatial_reference_export_to_proj4` | `SpatialReference_ExportToProj4` | 1 |
| `spatial_reference_export_to_projjson` | `SpatialReference_ExportToPROJJSON` | 1 |
| `spatial_reference_export_to_usgs` | `SpatialReference_ExportToUSGS` | 1 |
| `spatial_reference_export_to_wkt` | `SpatialReference_ExportToWkt` | 1 |
| `spatial_reference_export_to_xml` | `SpatialReference_ExportToXML` | 1 |
| `spatial_reference_get_angular_units` | `SpatialReference_GetAngularUnits` | 1 |
| `spatial_reference_get_angular_units_name` | `SpatialReference_GetAngularUnitsName` | 1 |
| `spatial_reference_get_area_of_use` | `SpatialReference_GetAreaOfUse` | 1 |
| `spatial_reference_get_attr_value` | `SpatialReference_GetAttrValue` | 7 |
| `spatial_reference_get_axes_count` | `SpatialReference_GetAxesCount` | 1 |
| `spatial_reference_get_inv_flattening` | `SpatialReference_GetInvFlattening` | 1 |
| `spatial_reference_get_linear_units` | `SpatialReference_GetLinearUnits` | 1 |
| `spatial_reference_get_linear_units_name` | `SpatialReference_GetLinearUnitsName` | 1 |
| `spatial_reference_get_name` | `SpatialReference_GetName` | 1 |
| `spatial_reference_get_semi_major` | `SpatialReference_GetSemiMajor` | 1 |
| `spatial_reference_get_semi_minor` | `SpatialReference_GetSemiMinor` | 1 |
| `spatial_reference_import_from_epsg` | `SpatialReference_ImportFromEPSG` | 1 |
| `spatial_reference_import_from_epsga` | `SpatialReference_ImportFromEPSGA` | 1 |
| `spatial_reference_import_from_wkt` | `SpatialReference_ImportFromWkt` | 1 |
| `spatial_reference_is_compound` | `SpatialReference_IsCompound` | 1 |
| `spatial_reference_is_derived_geographic` | `SpatialReference_IsDerivedGeographic` | 1 |
| `spatial_reference_is_geocentric` | `SpatialReference_IsGeocentric` | 1 |
| `spatial_reference_is_geographic` | `SpatialReference_IsGeographic` | 1 |
| `spatial_reference_is_local` | `SpatialReference_IsLocal` | 1 |
| `spatial_reference_is_projected` | `SpatialReference_IsProjected` | 1 |
| `spatial_reference_is_vertical` | `SpatialReference_IsVertical` | 1 |
| `spatial_reference_set_axis_mapping_strategy` | `SpatialReference_SetAxisMappingStrategy` | 2 |

### LayerFfi — Layer（29 个）

| 方法 | C 函数 | 引用 |
|---|---|---:|
| `layer_alter_field_defn` | `Layer_AlterFieldDefn` | 1 |
| `layer_clip` | `Layer_Clip` | 1 |
| `layer_create_feature` | `Layer_CreateFeature` | 2 |
| `layer_create_field` | `Layer_CreateField` | 1 |
| `layer_delete_feature` | `Layer_DeleteFeature` | 1 |
| `layer_delete_field` | `Layer_DeleteField` | 1 |
| `layer_erase` | `Layer_Erase` | 1 |
| `layer_find_field_index` | `Layer_FindFieldIndex` | 1 |
| `layer_get_extent` | `Layer_GetExtent` | 1 |
| `layer_get_feature` | `Layer_GetFeature` | 1 |
| `layer_get_feature_count` | `Layer_GetFeatureCount` | 1 |
| `layer_get_fid_column` | `Layer_GetFIDColumn` | 1 |
| `layer_get_geom_type` | `Layer_GetGeomType` | 1 |
| `layer_get_geometry_column` | `Layer_GetGeometryColumn` | 1 |
| `layer_get_layer_defn` | `Layer_GetLayerDefn` | 1 |
| `layer_get_name` | `Layer_GetName` | 1 |
| `layer_get_next_feature` | `Layer_GetNextFeature` | 2 |
| `layer_get_spatial_filter` | `Layer_GetSpatialFilter` | 1 |
| `layer_get_spatial_ref` | `Layer_GetSpatialRef` | 1 |
| `layer_identity` | `Layer_Identity` | 1 |
| `layer_intersection` | `Layer_Intersection` | 1 |
| `layer_reset_reading` | `Layer_ResetReading` | 2 |
| `layer_set_feature` | `Layer_SetFeature` | 1 |
| `layer_set_spatial_filter` | `Layer_SetSpatialFilter` | 1 |
| `layer_sym_difference` | `Layer_SymDifference` | 1 |
| `layer_sync_to_disk` | `Layer_SyncToDisk` | 1 |
| `layer_test_capability` | `Layer_TestCapability` | 1 |
| `layer_union` | `Layer_Union` | 1 |
| `layer_update` | `Layer_Update` | 1 |

### DatasetFfi — Dataset（20 个）

| 方法 | C 函数 | 引用 |
|---|---|---:|
| `dataset_build_overviews` | `Dataset_BuildOverviews` | 1 |
| `dataset_close` | `Dataset_Close` | 2 |
| `dataset_create_layer` | `Dataset_CreateLayer` | 1 |
| `dataset_delete_layer` | `Dataset_DeleteLayer` | 2 |
| `dataset_flush_cache` | `Dataset_FlushCache` | 1 |
| `dataset_get_driver` | `Dataset_GetDriver` | 3 |
| `dataset_get_file_list` | `Dataset_GetFileList` | 1 |
| `dataset_get_gc_ps` | `Dataset_GetGCPs` | 1 |
| `dataset_get_geo_transform` | `Dataset_GetGeoTransform` | 1 |
| `dataset_get_layer_by_index` | `Dataset_GetLayerByIndex` | 1 |
| `dataset_get_layer_by_name` | `Dataset_GetLayerByName` | 1 |
| `dataset_get_layer_count` | `Dataset_GetLayerCount` | 1 |
| `dataset_get_raster_band` | `Dataset_GetRasterBand` | 2 |
| `dataset_get_spatial_ref` | `Dataset_GetSpatialRef` | 1 |
| `dataset_raster_count_get` | `Dataset_RasterCount_get` | 3 |
| `dataset_raster_x_size_get` | `Dataset_RasterXSize_get` | 1 |
| `dataset_raster_y_size_get` | `Dataset_RasterYSize_get` | 1 |
| `dataset_set_geo_transform` | `Dataset_SetGeoTransform` | 1 |
| `dataset_set_spatial_ref` | `Dataset_SetSpatialRef` | 1 |
| `set_gcps` | `Dataset__SetGCPs2` | 1 |

### FeatureFfi — Feature（18 个）

| 方法 | C 函数 | 引用 |
|---|---|---:|
| `feature_clone` | `Feature_Clone` | 1 |
| `feature_get_defn_ref` | `Feature_GetDefnRef` | 1 |
| `feature_get_fid` | `Feature_GetFID` | 3 |
| `feature_get_field_as_binary` | `Feature_GetFieldAsBinary` | 1 |
| `feature_get_field_as_date_time` | `Feature_GetFieldAsDateTime` | 1 |
| `feature_get_field_as_double` | `Feature_GetFieldAsDouble` | 1 |
| `feature_get_field_as_double_list` | `Feature_GetFieldAsDoubleList` | 1 |
| `feature_get_field_as_integer` | `Feature_GetFieldAsInteger` | 1 |
| `feature_get_field_as_integer64` | `Feature_GetFieldAsInteger64` | 1 |
| `feature_get_field_as_integer64_list` | `Feature_GetFieldAsInteger64List` | 1 |
| `feature_get_field_as_integer_list` | `Feature_GetFieldAsIntegerList` | 1 |
| `feature_get_field_as_string` | `Feature_GetFieldAsString` | 2 |
| `feature_get_field_as_string_list` | `Feature_GetFieldAsStringList` | 1 |
| `feature_get_geometry_ref` | `Feature_GetGeometryRef` | 1 |
| `feature_set_fid` | `Feature_SetFID` | 1 |
| `feature_set_field` | `Feature_SetField` | 1 |
| `feature_set_from` | `Feature_SetFrom` | 1 |
| `feature_set_geometry` | `Feature_SetGeometry` | 1 |

### BandFfi — Band（16 个）

| 方法 | C 函数 | 引用 |
|---|---|---:|
| `band_compute_statistics` | `Band_ComputeStatistics` | 1 |
| `band_data_type_get` | `Band_DataType_get` | 1 |
| `band_delete_no_data_value` | `Band_DeleteNoDataValue` | 1 |
| `band_get_band` | `Band_GetBand` | 1 |
| `band_get_block_size` | `Band_GetBlockSize` | 1 |
| `band_get_color_table` | `Band_GetColorTable` | 1 |
| `band_get_dataset` | `Band_GetDataset` | 1 |
| `band_get_mask_band` | `Band_GetMaskBand` | 1 |
| `band_get_no_data_value` | `Band_GetNoDataValue` | 1 |
| `band_is_mask_band` | `Band_IsMaskBand` | 1 |
| `band_set_color_table` | `Band_SetColorTable` | 1 |
| `band_set_no_data_value` | `Band_SetNoDataValue` | 1 |
| `band_set_raster_color_interpretation` | `Band_SetRasterColorInterpretation` | 1 |
| `band_set_statistics` | `Band_SetStatistics` | 1 |
| `band_x_size_get` | `Band_XSize_get` | 1 |
| `band_y_size_get` | `Band_YSize_get` | 1 |

### FieldDefnFfi — FieldDefn（9 个）

| 方法 | C 函数 | 引用 |
|---|---|---:|
| `field_defn_get_default` | `FieldDefn_GetDefault` | 1 |
| `field_defn_get_name` | `FieldDefn_GetName` | 1 |
| `field_defn_get_precision` | `FieldDefn_GetPrecision` | 1 |
| `field_defn_get_type` | `FieldDefn_GetType` | 1 |
| `field_defn_get_type_name` | `FieldDefn_GetTypeName` | 1 |
| `field_defn_get_width` | `FieldDefn_GetWidth` | 1 |
| `field_defn_set_precision` | `FieldDefn_SetPrecision` | 1 |
| `field_defn_set_type` | `FieldDefn_SetType` | 1 |
| `field_defn_set_width` | `FieldDefn_SetWidth` | 1 |

### GcpFfi — GCP（7 个）

| 方法 | C 函数 | 引用 |
|---|---|---:|
| `gcp_line` | `GDAL_GCP_GCPLine_get` | 1 |
| `gcp_pixel` | `GDAL_GCP_GCPPixel_get` | 1 |
| `gcp_x` | `GDAL_GCP_GCPX_get` | 1 |
| `gcp_y` | `GDAL_GCP_GCPY_get` | 1 |
| `gcp_z` | `GDAL_GCP_GCPZ_get` | 1 |
| `gdal_gcp_id_get` | `GDAL_GCP_Id_get` | 1 |
| `gdal_gcp_info_get` | `GDAL_GCP_Info_get` | 1 |

### ColorTableFfi — ColorTable（4 个）

| 方法 | C 函数 | 引用 |
|---|---|---:|
| `color_table_create_color_ramp` | `ColorTable_CreateColorRamp` | 1 |
| `color_table_get_color_entry` | `ColorTable_GetColorEntry` | 1 |
| `color_table_get_count` | `ColorTable_GetCount` | 1 |
| `color_table_set_color_entry` | `ColorTable_SetColorEntry` | 1 |

### FeatureDefnFfi — FeatureDefn（4 个）

| 方法 | C 函数 | 引用 |
|---|---|---:|
| `feature_defn_add_field_defn` | `FeatureDefn_AddFieldDefn` | 1 |
| `feature_defn_get_field_count` | `FeatureDefn_GetFieldCount` | 1 |
| `feature_defn_get_field_defn` | `FeatureDefn_GetFieldDefn` | 2 |
| `feature_defn_set_geom_type` | `FeatureDefn_SetGeomType` | 1 |

### SrsFfi — AreaOfUse（4 个）

| 方法 | C 函数 | 引用 |
|---|---|---:|
| `osr_area_of_use_east_lon_degree_get` | `OSRAreaOfUse_east_lon_degree_get` | 1 |
| `osr_area_of_use_north_lat_degree_get` | `OSRAreaOfUse_north_lat_degree_get` | 1 |
| `osr_area_of_use_south_lat_degree_get` | `OSRAreaOfUse_south_lat_degree_get` | 1 |
| `osr_area_of_use_west_lon_degree_get` | `OSRAreaOfUse_west_lon_degree_get` | 1 |

### CtFfi — CoordinateTransformation（1 个）

| 方法 | C 函数 | 引用 |
|---|---|---:|
| `coordinate_transformation_transform_points` | `CoordinateTransformation_TransformPoints` | 1 |

### ConfigFfi — Config（2 个）

| 方法 | C 函数 | 引用 |
|---|---|---:|
| `push_error_handler` | `PushErrorHandler` | 1 |
| `set_option` | `SetConfigOption` | 14 |

### VsiFfi — VSI（10 个）

| 方法 | C 函数 | 引用 |
|---|---|---:|
| `fclose_l` | `VSIFCloseL` | 1 |
| `file_from_mem_buffer` | `FileFromMemBuffer` | 1 |
| `fopen_l` | `VSIFOpenL` | 1 |
| `fread_l` | `VSIFReadL` | 1 |
| `fseek_l` | `VSIFSeekL` | 1 |
| `ftell_l` | `VSIFTellL` | 1 |
| `fwrite_l` | `VSIFWriteL` | 1 |
| `read_dir` | `ReadDir` | 1 |
| `read_dir_recursive` | `ReadDirRecursive` | 1 |
| `unlink` | `Unlink` | 1 |

### AppFfi — 应用级（32 个）

| 方法 | C 函数 | 引用 |
|---|---|---:|
| `band_raster_io_num_py` | `BandRasterIONumPy` | 1 |
| `build_vrt_internal_names` | `BuildVRTInternalNames` | 1 |
| `build_vrt_internal_objects` | `BuildVRTInternalObjects` | 1 |
| `contour_generate` | `ContourGenerate` | 1 |
| `create_coordinate_transformation` | `CreateCoordinateTransformation` | 1 |
| `dataset_io_num_py` | `DatasetIONumPy` | 1 |
| `dem_processing_internal` | `DEMProcessingInternal` | 1 |
| `description` | `MajorObject_GetDescription` | 1 |
| `f_polygonize` | `FPolygonize` | 1 |
| `geometry_type_to_name` | `GeometryTypeToName` | 1 |
| `get_data_type_name` | `GetDataTypeName` | 1 |
| `get_driver_by_name` | `GetDriverByName` | 1 |
| `get_field_type_name` | `GetFieldTypeName` | 1 |
| `get_user_input_as_wkt` | `GetUserInputAsWKT` | 1 |
| `info_internal` | `InfoInternal` | 1 |
| `metadata_dict` | `MajorObject_GetMetadata_Dict` | 1 |
| `open_ex` | `OpenEx` | 1 |
| `open_num_py_array` | `OpenNumPyArray` | 1 |
| `options_build_vrt` | `new_GDALBuildVRTOptions` | 1 |
| `options_dem_processing` | `new_GDALDEMProcessingOptions` | 1 |
| `options_info` | `new_GDALInfoOptions` | 1 |
| `options_translate` | `new_GDALTranslateOptions` | 1 |
| `options_vector_translate` | `new_GDALVectorTranslateOptions` | 1 |
| `options_warp_app` | `new_GDALWarpAppOptions` | 1 |
| `rasterize_layer` | `RasterizeLayer` | 1 |
| `set_metadata` | `MajorObject_SetMetadata` | 1 |
| `term_progress_nocb` | `TermProgress_nocb` | 1 |
| `translate_internal` | `TranslateInternal` | 1 |
| `warp_vector_translate_dest_ds` | `wrapper_GDALVectorTranslateDestDS` | 1 |
| `warp_vector_translate_dest_name` | `wrapper_GDALVectorTranslateDestName` | 1 |
| `warp_warp_dest_ds` | `wrapper_GDALWarpDestDS` | 1 |
| `warp_warp_dest_name` | `wrapper_GDALWarpDestName` | 1 |

## 五、业务侧挂法

不继承，只挂实例。以 `Driver` 为例：

```python
class Driver:

    def __init__(self, name):
        '''
        Create a driver object!

        Parameters
        ----------
        name: int or str or object.
            Index in the driver registry, a driver name, or the C handle.
        '''

        self._ffi = DriverFfi(name)

        self._open_opts = {}
        self._creation_opts = {}
```

`Band`、`Dataset` 等同理，各自挂 `BandFfi` / `DatasetFfi`，只把入参交给族层，自己不判断类型。

## 六、迁移顺序

Driver（已完）→ ColorTable → FeatureDefn → GCP → VSI → Band → Dataset →
Feature → FieldDefn → Layer → SRS → Geometry → Config → 应用级。

每族：加族类 → 业务类挂 `self._ffi` → 替换调用 → 跑回归与出图 → grep 该文件确认 `C.` 清零。

`HandleMixin` 暂留，供未迁的族继续用；全部迁完再删，同时删 `_call_` / `_call_code_`。

## 七、验收

```
grep -rn "\bC\." _algos/geo --include=*.py | grep -v "_ffi.py" | grep -v "^\s*#"   → 0
grep -rn "self\._call_\|_call_code_" _algos/geo --include=*.py                   → 0
grep -rn "import _core as C" _algos/geo --include=*.py                           → 1（_ffi.py）
grep -rn "ggdal\|call_gdal_fun\|_dfun_" _algos/geo --include=*.py                → 0
```

## 八、改动明细与验证

`_ffi.py`：末尾新增 `FfiBase` 与 `DriverFfi`。

`driver.py`：

| 位置 | 改前 | 改后 |
|---|---|---|
| import | `from ._ffi import (C, to_handle, HandleMixin, driver_get, ...)` | `from ._ffi import (C, DriverFfi)` |
| 类声明 | `class Driver(HandleMixin):` + `_handle_attr = '_driver'` | `class Driver:` |
| 句柄 | `self._driver = _to_driver_shadow_(...)` | 无，句柄在 `self._ffi._h_` |
| `__init__` | 12 行类型分派 | `self._ffi = DriverFfi(name)` 一行 |
| `_get_metadata_item_` | `self._call_(C.MajorObject_GetMetadataItem, psz)` | `self._ffi.metadata_item(psz)` |
| `name` | `driver_short_name(self._h_)` | `self._ffi.short_name()` |
| `_create_` ×2 | `driver_create(self._h_, ...)` | `self._ffi.create(...)` |
| `DriverStatistics` | `driver_count()` | `DriverFfi.count()` |

验证：编译通过，gio 回归 25/25；`GTiff` / `GeoTIFF` / `GPKG` 取值正确，`_create_` 出句柄，
`DriverStatistics` 205 个（144 raster / 75 vector），序号 / 名字 / 句柄三种入参都通，
`dataset.driver` 取值正确；`Driver(12345)` / `Driver(None)` / `Driver('NotADriver')` 均抛
`DriverError`，传 `Driver` 对象同样抛 `DriverError`；primem 两幅底图非白 49.92%。

## 九、生命周期

`FfiBase` 不做资源管理：不实现 `__del__`、不提供 `close`、不做上下文管理器。
句柄的所有权留在业务对象，那里才有准确的语义——`Dataset.close()` 关数据源，
`Driver` 只查表。

Driver 这一族更特殊：`GetDriver` / `GetDriverByName` 拿到的是 `GDALDriverManager`
全局表里的指针，属于借用。销毁它会破坏整张表，之后所有取驱动的路径都会拿到野指针；
当前 GDAL 的 Python 绑定也没有给 `Driver` 暴露 destroy 入口。所以 `DriverFfi` 只读不释放，
这一点写进了它的 `__init__` doc。

将来真需要释放的是各族自己拥有的句柄（`Dataset` 的 `Dataset_Close`、`Geometry` 的
释放），时机由业务对象决定，不由层决定；否则同一个句柄会被两处都当成自有资源。

## 十、边界

- 族类不定义 `__getattr__`，不动态生成方法；
- 族类不碰类型包装，返回值原样透出；
- 族之间不互相调用，跨族协作留在业务层；
- 不为每族建文件，`_ffi.py` 保持单文件；
- 只有入参本身有歧义的族才覆写 `__init__`，其余用基类构造。
