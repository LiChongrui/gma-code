# -*- coding: utf-8 -*-

from gma.relation import key
import gma.relation.driver as config
from gma.algorithm.core import dataio

def _Open(InFile, Mode = 0):
    '''打开栅格'''
    DataSet = dataio.RasterOpen(InFile, Mode)
    Subsets = DataSet.GetGDALDataset().GetSubDatasets()
    if Subsets: 
        raise TypeError('不支持对含有子数据集的多维数据的直接处理！请先将子数据集转出！')
    else:
        return DataSet

class RAFORProcessing:
    
    def __init__(self, Format):
        
        '''驱动和输入参数检查'''
        self.Format = str(Format)
        CFormat = config.RasterFormatInfo().TransformableFormats
        if self.Format not in CFormat:
            CreateFS = ', '.join(list(config.RasterFormatInfo().CreatableFormats))
            CopyFS = ', '.join(list(config.RasterFormatInfo().CopyableFormats))
            raise TypeError(f'不支持生成 {Format} 格式的栅格文件！\n（支持创建的格式：{CreateFS}；\n支持复制的格式：{CopyFS}）')
        self._FormatSet = config.GetRasterFormat(Format)
        self.RCOptions = key.GenRCOptions(Format) 
        self.MemoryLimit = key.SetMemoryUse()

    def _DeterminePAR(self, DataSet, **kwargs):
        '''检查输出驱动是否支持配置的数据类型、波段设置或色彩映射表！'''
        # 定位配置参数（数据类型，多波段支持）（输入驱动不支持坐标系时会创建外部坐标参数，这里不做检查）
        ################## 将核对值（未配置则以输入栅格的对应值），就将核对值与驱动支持的结果进行核对
        ###### 检查数据类型
        FSCDataType = self._FormatSet.CreationDataType
        SupportedDT = list(sum(FSCDataType.items(), ()))
        if 'DataType' in kwargs:
            SetedDT = kwargs['DataType']
        else:
            SetedDT = DataSet.DataType
            
        if SetedDT in SupportedDT:
            pass
        else:
            FSCDataTypeName = ', '.join(FSCDataType.keys())
            if isinstance(SetedDT, int):
                DTCodeValue = {v:k for k,v in key.SupportedDataType.RasterDataType.items()}
                SetedDT = DTCodeValue[SetedDT]
            raise TypeError(f'输出驱动格式 {self.Format} 仅支持 {FSCDataTypeName} 类型的数据。配置类型：{SetedDT}！')
        
        if 'COMPRESS=JPEG' in self.RCOptions:
            if SetedDT not in ['Byte', 1, 'UInt16', 2]:
                raise TypeError("JPEG 压缩仅支持 Byte, UInt16 类型的数据！")
            CTable = DataSet.GetGDALDataset().GetRasterBand(1).GetColorTable()
            if CTable is not None:
                raise TypeError("JPEG 压缩不支持色彩映射表！")
        
        ###### 检查波段
        SupportedBands = self._FormatSet.Multiband
        if 'Bands' in kwargs:
            SetedBands = kwargs['Bands']
        else:
            SetedBands = DataSet.Bands
   
        if SupportedBands == 'Yes':
            pass
        elif SupportedBands != 'No':
            if SetedBands not in SupportedBands:
                raise TypeError(f'输出驱动格式 {self.Format} 仅支持 {SupportedBands} 波段！配置波段数 {SetedBands} ！')
        else:
            if SetedBands != 1:
                raise TypeError(f'输出驱动格式 {self.Format} 仅支持单波段数据！配置波段数 {SetedBands} ！')
                
    def _OpenFs(self, InFiles, AllHavePROJ = False, Bands = None):
        '''打开并检查文件列表'''
        if isinstance(InFiles, list) is False:
            InFiles= [InFiles]           
        Projection = []    
        GDALDataSets = []
        for InFile in InFiles:
            DataSet = _Open(InFile)
            P = DataSet.Projection
            if P != '':
                Projection.append(P)
            if Bands is not None:
                Bands = len(InFiles)
            else:
                Bands = DataSet.Bands
            RAFORProcessing._DeterminePAR(self, DataSet, Bands = Bands)
            GDALDataSets.append(DataSet.GetGDALDataset())
            
        if AllHavePROJ == False:
            Include = [0, len(InFiles)]
            Info = '全含或全不含'
        else:
            Include = [len(InFiles)]
            Info = '全含'
            
        if len(Projection) not in Include:
            raise TypeError(f'输入栅格必须{Info}坐标系 ！')
        
        return GDALDataSets

class VEFORProcessing:
    
    def __init__(self, Format):
        
        '''驱动和输入参数检查'''
        self.Format = str(Format)
        CFormat = config.VectorFormatInfo().TransformableFormats
        if self.Format not in CFormat:
            CreateFS = ', '.join(list(config.VectorFormatInfo().CreatableFormats))
            CopyFS = ', '.join(list(config.VectorFormatInfo().CopyableFormats))
            raise TypeError(f'不支持生成 {Format} 格式的文件！\n（支持创建的格式：{CreateFS}；\n支持复制的格式：{CopyFS}）')
        self._FormatSet = config.GetVectorFormat(Format)
        self.VLCOptions = key.GenVLCOptions(Format) 

    def _DeterminePAR(self, DataSet, **kwargs):
        '''检查图层和属性表字段数据类型！'''
        ###### 图层检查
        DSLYs = DataSet.LayerCount
        if DSLYs > 1 and config.GetVectorFormat('netCDF').MultiLayer != 'Yes':
            raise TypeError(f'输出驱动格式 {self.Format} 不支持多图层。输入图层数：{DSLYs}。')
            
        ###### 检查数据类型
        FSCDataType = self._FormatSet.CreationFieldDataType
        SupportedFDT = list(sum(FSCDataType.items(), ()))
        for LYs in range(DSLYs):
            LY = DataSet.GetLayer(LYs)
            SetedDT = list(LY.FieldDataTypes.values())
            if SetedDT == []:
                continue
            if set(SetedDT) & set(SupportedFDT) != set(SetedDT):
                raise TypeError(f'图层 {LYs} 不支持 {set(SetedDT) - set(SupportedFDT)} 类型的属性表!')
                
    def _OpenFs(self, InFiles, AllHavePROJ = False):
        '''打开并检查文件列表'''
        if isinstance(InFiles, list) is False:
            TP = 1
            InFiles = [InFiles]
        else:
            TP = 0
            
        Projection = []
        OGRDS = []
        LYs = 0
        for InFile in InFiles:
            DataSet = dataio.VectorOpen(InFile)
            P = [DataSet.GetLayer(LY).Projection for LY in range(DataSet.LayerCount)]
            if '' in P:
                P.remove('')
            Projection.append(P)
            LYs = LYs + DataSet.LayerCount
            OGRDS.append(DataSet.GetOGRDataSource())
        Projection = sum(Projection, [])
        
        if AllHavePROJ == False:
            Include = [0, LYs]
            Info = '全含或全不含'
        else:
            Include = [LYs]
            Info = '全含'
            
        if len(Projection) not in Include:
            raise TypeError(f'输入矢量的图层必须{Info}坐标系 ！')
        if TP == 1:
            OGRDS = OGRDS[0]
        
        return OGRDS

        