# -*- coding: utf-8 -*-

from ..format.get import GetRasterFormat, GetVectorFormat
from ..core.check import ParentPath, ValueType, INITBoundary
from ..dataio.open import Open
from ..dataio.veds import Layer
from ..dataio import dtype
from ..dataio.warp import VectorTranslate
from ..dataio.spatref import SpatialReference
from ..dataio.utils import GetResolution, _MEMTempPath
from ..core.iplib import os, np, Iterable
from ..core import env
from ..dataio.create import CreateLayer
from ..dataio.base import _gdal, _ogr, BaseFieldDefn

class BaseFuns:

    def __init__(self, *Inputs):

        self.GMALayers = []
        
        mode = env.VectorReadMode
        env.VectorReadMode = 0
        def _ext_ly_(Inputs):
            '''解包所有数据集'''
            for f in Inputs: 
                if isinstance(f, Layer):
                    self.GMALayers.append(f)          
                elif isinstance(f, str):
                    GDB = Open(f)
                    for i in range(GDB.LayerCount):
                        LY = GDB.GetLayer(i)
                        self.GMALayers.append(LY)
                elif isinstance(f, Iterable):
                    _ext_ly_(f)
                    
        _ext_ly_(Inputs)
        env.VectorReadMode = mode
        
        self.GMASpatRef = SpatialReference
        self.GMAGetXYRes = GetResolution
        
        self.dtype = dtype
        self.GMAVectorTranslate = VectorTranslate

        
        self.GMAGetRAFormat = GetRasterFormat
        self.GMAGetVEFormat = GetVectorFormat

        self.GMACreateLayer = CreateLayer
        self.GMABaseFieldDefn = BaseFieldDefn
        self.GMAOpen = Open

        self.ValueType = ValueType
        self.INITBoundary = INITBoundary
        
        self._gdal = _gdal
        self._ogr = _ogr
        self.os = os
        self.np = np
        self.env = env
    
    def _make_output_dir_(self):
        
        if os.path.exists(self.Output) is False:
            os.mkdir(self.Output)
            
    def _check_single_layer_(self):
        
        if len(self.GMALayers) != 1:
            raise TypeError(f'Enter multiple datasets({len(self.GMALayers)}). '
                            ' Please use a loop to process them individually.')
            
    @property
    def _base_layer(self):
        return [GMADataSet._layer for GMADataSet in self.GMADataSets]
    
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
        self.Format = self.Driver.Format
        self.RCOptions = self.Driver.RCOptions
        self.Output = self._check_output_(Output, self.Format)

    def _get_nodata_(self, InNoData = None, OutNoData = None, Auto = False):
        
        if InNoData is None:
            if Auto:
                InNoData = self.dtype.GetDefaultNoDataValue(self.GMADataSets[0].DataType)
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
        self.Format = self.Driver.Format
        self.VLCOptions = self.Driver.VLCOptions
        self.Output = self._check_output_(Output, self.Format)

    def _create_layer_(self, Output, Name, GeomType = 'MultiPolygon'):

        GMAResult = CreateLayer(Name = Name, 
                                Output = Output,
                                Proj = self.GMALayers[0].SpatRef,
                                GeomType = GeomType,
                                Format = self.Driver)        
        
        return GMAResult
    
        
        
        
