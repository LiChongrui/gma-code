# -*- coding: utf-8 -*-

from .utils import RasterTool

class DecomposePro(RasterTool):
    
    def __init__(self, Inputs, Output = None, Format = 'GTiff'):
        if isinstance(Inputs, str):
            Inputs = [Inputs]
        super().__init__(*Inputs, Output = Output, Format = Format)
        
        self._make_output_dir_()
        self._check_single_dataset_()
        
    def BandDecomposition(self):
        '''
        波段分解。将多波段文件拆分（或提取）为单波段文件。
        '''

        for b in range(self.GMADataSets[0].Bands):
            OutFile = self.os.path.join(self.Output, f'{self.GMADataSets[0].Name}_'
                                        f'{str(b)}{self.Driver.Extension}')
            self.GMATranslate(self.GMADataSets[0]._dataset, OutFile, 
                              bandList = [b + 1],
                              format = self.Format, 
                              creationOptions = self.RCOptions)

    def SplitImage(self, Size = 256, Lap = 0, FillValue = None):
        '''
        【影像切片】。将一幅影像切分为特定行列数的小影像（切片）。
        '''
        # 检查参数

        Size = self.ValueType(Size, 'pint')
        Lap = self.ValueType(Lap, 'uint')

        if Lap >= Size:
            raise TypeError(f'Overlap {Lap} must be smaller than slice size {Size}!' )

        # 获取无效值
        NoData =self.GMADataSets[0].NoData
        # 总行列数
        Columns, Rows = self.GMADataSets[0].Columns, self.GMADataSets[0].Rows
    
        # 边缘数据处理方式
        if FillValue == 'AUTO':
            FM = NoData
        elif FillValue is None:
            FM = None
        else:
            FM = self.ValueType(FillValue, 'real')

        # 切片间隔
        Step = Size - Lap
       
        # 生成所有切片的[输出文件名，切片范围 [左, 上, 宽度, 高度]]
        for LeftX in range(0, Columns, Step):
            for TopY in range(0, Rows, Step):
                OutFile = self.os.path.join(self.Output, 
                                            f'{self.GMADataSets[0].Name}'
                                            f'_{LeftX}_{TopY}{self.Driver.Extension}')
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
                    
                self.GMATranslate(self.GMADataSets[0]._dataset, OutFile,
                                  srcWin = SplitWIN,
                                  noData = FM,
                                  format = self.Format,
                                  creationOptions = self.RCOptions
                                  )                    

