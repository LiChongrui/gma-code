# -*- coding: utf-8 -*-

from ..spat.spatref import SpatialReference
from ..core.iplib import ogr, gdal, pd, np
from ..format.driver import VEFORProcessing
from ..core import dtype
from ..format.summary import VectorSummary
from ..core.check import ParentPath

from . import utils

from .save import SaveArray
from .veds import Layer, Feature

def CreateGeoDataBase(DBPath, Format = 'GPKG'):
    '''创建数据库'''
    VFT = VectorSummary()
    DBFormat = VFT.MultiLayersFormats & VFT.CreatableFormats
    
    if Format in DBFormat:
        FT = VEFORProcessing(Format)
    else:
        raise TypeError(f'Unsupported GeoDataBase Format! Please select one from {list(DBFormat)}!')
        
    Driver = ogr.GetDriverByName(Format)

    Driver.CreateDataSource(DBPath, options = FT.VLCOptions)
    from .open import Open
    
    return Open(DBPath, 1)


def CreateFeature(GeomStrOrPoints, GeomType = 'Polygon', Projection = 'WGS84'):
    '''创建 gma Feature！'''
    OGRFT = utils.CreateOGRFeature(GeomStrOrPoints, 
                                   Proj = Projection, 
                                   GeomType = GeomType)
    NewF = Feature(OGRFT)
    
    return NewF

def CreateLayer(*Features, Name = 'GMALayer', Projection = 'WGS84', GeomType = 'Polygon'):
    '''创建 gma Layer！'''
    Create = CreateLayerFromFeature(f'/vsimem/{np.random.uniform(10000, 100000)}.gpkg',
                                    'GPKG')
  
    NewLayer = Create.Create(*Features,
                          Name = Name,
                          Projection = Projection,
                          GeomType = GeomType)

    return NewLayer

def ReadDataFrameAsLayer(DataFrame, Projection = 'WGS84', KeepWKT = False):
    '''从 pandas DataFrame 创建 gma Layer！'''
    
    if isinstance(DataFrame, pd.DataFrame) is False:
        raise ValueError(f'{DataFrame} is not a pandas DataFrame!')
    
    ColNames = list(DataFrame.columns)
    if 'WKT' in ColNames:
        if KeepWKT is False:
            ColNames.remove('WKT')   
        GeomC = 'geometry AS geom,'
    else:
        GeomC = ''
   
    KeepField = '","'.join(map(str, ColNames))
    
  
    BufCSV = DataFrame.to_csv(index = True)
    VirtualCSVPath = "/vsimem/temp.csv"
    gdal.FileFromMemBuffer(VirtualCSVPath, BufCSV)
    
    Proj = SpatialReference(Projection).Export()
    
    SQLStatement = f'''SELECT {GeomC}"{KeepField}" FROM "temp"'''
    
    Options = gdal.VectorTranslateOptions(format = 'GPKG',
                                          srcSRS = Proj, 
                                          dstSRS = Proj, 
                                          skipFailures = True,
                                          SQLDialect = "SQLITE",
                                          SQLStatement = SQLStatement,
                                          layerName = 'GMALayer'
                                          )

    GDALResult = gdal.VectorTranslate(f'/vsimem/{np.random.uniform(10000, 100000)}.gpkg', 
                                      VirtualCSVPath, options = Options)
    
    ## 移除临时文件
    gdal.Unlink(VirtualCSVPath)
    
    return Layer(GDALResult)
    

def ReadArrayAsDataSet(Array, DataType = None, Transform = None, Projection = None, NoData = None):
    '''从 NumPy 数组创建 gma DataSet！'''
    
    CreateRA = SaveArray(Array, '', 'MEM')
    DataSet = CreateRA.Write(DataType, Transform, Projection, NoData)    
    
    return DataSet
    
class CreateLayerFromFeature(VEFORProcessing):
    '''从 Feature 创建 Layer！'''
    def __init__(self, Output, Format):
        super().__init__(Format)
        
        self._CCreationFormat()
        
        self.Output = str(Output)
        
        if self.Format == 'Memory':
            pass
        elif self.Output.startswith('/vsimem/'):
            pass
        else:
            self.Output = ParentPath(self.Output, self.Format)   
            
    def _CCreationFormat(self):
        '''创建格式检查'''
        CFormat = VectorSummary().CreatableFormats
        # CFormat.remove('VRT')  
        if self.Format not in CFormat:
            CFormatS = ', '.join(list(CFormat))
            raise ValueError(f'Does not support saving arrays as "{self.Format}" format! (Supported format to write out: {CFormatS})')
    
    def _CSpatRef(self, Projection):
        '''坐标系'''    
        CSpatRef = SpatialReference(Projection)

        return CSpatRef
    
    def _CreateLayer(self, Features, Name = 'GMALayer'):
        '''生成 Layer!'''
        Driver = gdal.GetDriverByName(self.Format)
        GDALDataSet = Driver.Create(self.Output, 0, 0, 0, 0)

        OGRLayer = GDALDataSet.CreateLayer(str(Name), srs = self.InSpat._Spat, 
                                           geom_type = self.TypeCode) 
        
        FieldsInfo = pd.concat([FT.FieldsInfo for FT in Features]).drop_duplicates('Field Name')
        
        for i, D in FieldsInfo.iterrows():
            # 创建字段
            FieldD = ogr.FieldDefn(D['Field Name'], D['Data Type Code'])
            FieldD.SetPrecision(D['Precision'])
            FieldD.SetWidth(D['Width'])

            # 添加字段到 Layer
            OGRLayer.CreateField(FieldD)
        
        LayerDF = OGRLayer.GetLayerDefn()
        for GMAF in Features:
            OGRFeature = ogr.Feature(LayerDF)
            OGRFeature.SetGeometry(GMAF._OGRGeometryRef)

            for k, v in GMAF.Fields.items():
                OGRFeature.SetField(k, v)  

            OGRLayer.CreateFeature(OGRFeature)
            
        return Layer(OGRLayer)
     
    def Create(self, *Features, Name = 'GMALayer', Projection = 'WGS84', GeomType = 'Polygon'):
        '''创建图层'''
        Features = list(Features)

        for i in range(len(Features) - 1, -1, -1):
            F = Features[i]
            if isinstance(F, Feature) is False:
                Features.remove(F)
                
        if Features:
           
            if Projection is None:
                Projection = 'WGS84'
            self.InSpat = self._CSpatRef(Projection)

            if GeomType is None:
                GeomType = 'GeometryCollection'
            self.TypeCode = dtype.GMAToOGRCode(GeomType)

            LYNew = self._CreateLayer(Features, Name = str(Name))
            
            return LYNew              
            

    

