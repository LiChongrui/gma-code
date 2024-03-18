# -*- coding: utf-8 -*-

from ..core.iplib import gdal
from ..core.check import ValueType, IterOBJ, DirPath
from .utils import RasterPro

class MultiOPro(RasterPro):
    '''单文件输入 => 多文件输出'''
    
    def __init__(self, Input, Output, Format):
        
        Output = DirPath(Output)
        super().__init__([Input], Output, Format)

        self.GDALDataSet = self.DataSets[0]._ToGDALDataset()
        
        EXT = self.FormatPro.Extension
        self.OutFileBase = f"{self.Output}/{''.join(self.DataSets[0].Name.split('.')[:-1])}_%s{EXT}"

    def BandDecomposition(self, Bands = None):
        '''
        波段分解。将多波段文件拆分（或提取）为单波段文件。
        '''
        DataSetBands = self.DataSets[0].Bands
        if Bands is None:
            Bands = range(DataSetBands)
        else:
            Bands = IterOBJ(Bands)
            
            Bands = set(Bands) & set(range(DataSetBands))
             
            if Bands == set():
                raise TypeError('No effective bands are configured!')

        for b in Bands:

            OutFile =  self.OutFileBase % b

            Options = gdal.TranslateOptions(format = self.Format,
                                            creationOptions = self.RCOptions,
                                            bandList = [b + 1],
                                            **self._kwargs)
            
            gdal.Translate(OutFile, self.GDALDataSet, options = Options)

    
    def SplitImage(self, Size = 256, Lap = 0, FillValue = None):
        '''
        【影像切片】。将一幅影像切分为特定行列数的小影像（切片）。
        '''
        # 检查参数
        Size = ValueType(Size, 'pint')
        Lap = ValueType(Lap, 'uint')

        if Lap >= Size:
            raise TypeError(f'Overlap {Lap} must be smaller than slice size {Size}!' )

        # 获取无效值
        NoData = self.DataSets[0].NoData
        # 总行列数
        Columns, Rows = self.DataSets[0].Columns, self.DataSets[0].Rows
    
        # 边缘数据处理方式
        if FillValue == 'AUTO':
            FM = NoData
        elif FillValue is None:
            FM = None
        else:
            FM = ValueType(FillValue, 'real')

        # 切片间隔
        Step = Size - Lap
       
        # 生成所有切片的[输出文件名，切片范围 [左, 上, 宽度, 高度]]
        for LeftX in range(0, Columns, Step):
            for TopY in range(0, Rows, Step):
                OutFile =  self.OutFileBase % f'{LeftX}_{TopY}'
                if FillValue != None:
                    SplitWIN = [LeftX, TopY, Size, Size]
                else:
                    if LeftX + Size > Columns:
                        XSize =  Columns - LeftX
                    else:
                        XSize = Size
    
                    if TopY + Size > Rows:
                        YSize = Rows - TopY
                    else:
                        YSize = Size
    
                    SplitWIN = [LeftX, TopY, XSize, YSize]
                    
                gdal.Translate(OutFile, self.GDALDataSet, srcWin = SplitWIN,
                               noData = FM,
                               format = self.Format)                    

