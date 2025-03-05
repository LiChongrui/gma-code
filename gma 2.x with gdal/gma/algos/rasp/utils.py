# -*- coding: utf-8 -*-

from ..format.get import GetRasterFormat, GetVectorFormat
from ..core.check import ParentPath, ValueType
from ..dataio.open import Open
from ..dataio.rads import DataSet
from ..dataio.dtype import GetDefaultNoDataValue, GetGeomTypeCode
from ..dataio.warp import Translate, Warp, BuildVRT, VectorTranslate, DEMProcessing
from ..dataio.spatref import SpatialReference
from ..dataio.utils import GetResolution, _MEMTempPath
from ..core.iplib import os, np, Iterable
from ..core import env
from ..dataio.create import CreateLayer, CreateDataSet
from ..dataio.base import _gdal, _ogr, BaseFieldDefn, BaseColorTable
    
class BaseFuns:

    def __init__(self, *Inputs):
        
        self.GMADataSets = []
        def _ext_ds_(Inputs):
            '''解包所有数据集'''
            for f in Inputs:
                
                if isinstance(f, Iterable) and (not isinstance(f, str)):
                    _ext_ds_(f)
                elif isinstance(f, DataSet):
                    self.GMADataSets.append(f) 
                else:
                    GDB = Open(f)
                    for i in range(GDB.DataSetCount):
                        DS = GDB.GetDataSet(i)
                        self.GMADataSets.append(DS)
        _ext_ds_(Inputs)
        
        self.GMASpatRef = SpatialReference
        self.GMAGetXYRes = GetResolution
        
        self.GMATranslate = Translate
        self.GMAWarp = Warp
        self.GMABuildVRT = BuildVRT
        self.GMAVectorTranslate = VectorTranslate
        self.GMADEMProcessing = DEMProcessing
        
        self.GMAGetRAFormat = GetRasterFormat
        self.GMAGetVEFormat = GetVectorFormat

        self.GMACreateDataSet = CreateDataSet
        self.GMACreateLayer = CreateLayer
        self.GMABaseFieldDefn = BaseFieldDefn
        self.GMAOpen = Open
        self.GMADTToGDALCode = GetGeomTypeCode
        self.GMABaseColorTable = BaseColorTable
        
        self.ValueType = ValueType
        
        self._gdal = _gdal
        self._ogr = _ogr
        self.os = os
        self.np = np
        self.env = env
        self._set_transformerOptions_()
        
    def _set_transformerOptions_(self):
        
        for GMADataSet in self.GMADataSets:
            if GMADataSet.Projection in [None, '']:
                env.GeoConfig["RaTranOptions"].append('SRC_METHOD=NO_GEOTRANSFORM')
                env.GeoConfig["RaTranOptions"] = list(set(env.GeoConfig["RaTranOptions"]))
                return
        while 'SRC_METHOD=NO_GEOTRANSFORM' in env.GeoConfig["RaTranOptions"]:
            env.GeoConfig["RaTranOptions"].remove('SRC_METHOD=NO_GEOTRANSFORM')


    def _make_output_dir_(self):
        
        if os.path.exists(self.Output) is False:
            os.mkdir(self.Output)
            
    def _check_single_dataset_(self):
        
        if len(self.GMADataSets) != 1:
            raise TypeError(f'Enter multiple datasets({len(self.GMADataSets)}). '
                            ' Please use a loop to process them individually.')
            
    @property
    def _base_dataset(self):
        return [GMADataSet._dataset for GMADataSet in self.GMADataSets]
    
    def _check_output_(self, Output, Format):
        if Output is None:
            Output = _MEMTempPath()
        else:
            Output = ParentPath(Output, Format)
        return Output

class RasterTool(BaseFuns):

    def __init__(self, *Inputs, Output = None, Format = 'GTiff'):
        
        super().__init__(*Inputs)

        self.Driver = self.GMAGetRAFormat(Format)
        self.Format = self.Driver.Name
        self.RCOptions = self.Driver.RCOptions
        self.Output = self._check_output_(Output, self.Format)

    def _get_nodata_(self, InNoData = None, OutNoData = None, Auto = False):
        
        if InNoData is None:
            if Auto:
                InNoData = GetDefaultNoDataValue(self.GMADataSets[0].DataType)
        else:
            InNoData = ValueType(InNoData, 'real')
            
        if OutNoData is None:
            OutNoData = InNoData
        else:
            OutNoData = ValueType(OutNoData, 'real')
            
        return InNoData, OutNoData
         
class VectorTool(BaseFuns):

    def __init__(self, *Inputs, Output = None, Format = 'ESRI Shapefile'):

        super().__init__(*Inputs)
        
        self.Driver = self.GMAGetVEFormat(Format)     
        self.Format = self.Driver.Name
        self.VLCOptions = self.Driver.VLCOptions
        self.Output = self._check_output_(Output, self.Format)

    def _create_layer_(self, Output, Name, GeomType = 'MultiPolygon'):

        GMAResult = CreateLayer(Name = Name, 
                                Output = Output,
                                Proj = self.GMADataSets[0].SpatRef,
                                GeomType = GeomType,
                                Format = self.Driver)        
        
        return GMAResult
    
        
        
        
