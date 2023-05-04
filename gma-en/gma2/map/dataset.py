# -*- coding: utf-8 -*-

from ..algorithm.dataio import create
from ..algorithm.dataio.utils.rads import DataSet
from ..algorithm.dataio.utils.veds import Feature
from ..algorithm.core.iplib import np, Iterable, gdal
from ..algorithm.core.dtype import DefaultNDVLookup

from . import adjust
from .utils import *
from .exspat import SpatRef

class PlotDSUtils:
    '''通用数据集绘制'''
    
    def __init__(self, GMADataSet, Axes = None, Bands = None, BaseMapProj = None, ExtentFeature = None, **kwargs):
        
        if isinstance(GMADataSet, DataSet):
            self.GMADataSet = GMADataSet
        else:
            raise TypeError('Please enter the gma DataSet.')
            
        self.Axes = INITAxes(Axes)
        self.BaseMapProj = BaseMapProj
        
        self._INITProjInfo()
            
        # 记录需要波段, 超过4个波段则仅取前4个波段
        DSBands = self.GMADataSet.Bands

        if Bands is None:
            Bands = list(range(DSBands))[:4]
        elif isinstance(Bands, Iterable) is False:
            Bands = [Bands]            

        self.BandsID = list(set(range(DSBands)) & set(Bands))[:4]
        if self.BandsID == []:
            raise TypeError(f'Please make sure at least one band ID <= {DSBands - 1}!')
            
        if isinstance(ExtentFeature, Feature):
            FrameFeature = ExtentFeature
        else:
            FrameFeature = self.BaseMapProj.GetUseFeature()

        self.FrameFeature = FrameFeature.Reproject(self.BaseMapProj.Proj)

        # 记录
        self.Artist = []
        self.Labels = []
        self.POptions = []
        self.GeomType = 'ConRaster'


    def _INITProjInfo(self):  
        '''统一 Axis 和数据的坐标系'''
        if isinstance(self.BaseMapProj, SpatRef):
            pass
        else:
            try:
                self.BaseMapProj = SpatRef(self.BaseMapProj)
            except:
                self.BaseMapProj = None 

        try:
            self.DataSetProj = SpatRef(self.GMADataSet.Projection)
        except:
            self.DataSetProj = None 
            
        if self.DataSetProj is None:
            if self.BaseMapProj is None:
                self.DataSetProj = SpatRef('WGS84')
                self.BaseMapProj = SpatRef('WGS84')
            else:
                self.DataSetProj = self.BaseMapProj      
        else:
            if self.BaseMapProj is None:
                self.BaseMapProj = self.DataSetProj

    def _GetPaletteFromColorTable(self):
        '''从色彩映射表生成调色板！'''
        GDALDataSet = self.GMADataSet.GetGDALDataset()
        CTable = GDALDataSet.GetRasterBand(1).GetColorTable()
        
        if CTable is not None: ## 将色彩色彩映射表转换为 matplolib 色带
            P = []
            for i in range(CTable.GetCount()):
                P.append(CTable.GetColorEntry(i))

            P = np.array(P) / 255
        
            Palette = cor.ListedColormap(P)
        else:
            Palette = None

        return Palette

    def _GetLabelList(self, Labels, Len):
        '''生成标签列表'''
        # Len = len(self.Artist)

        if isinstance(Labels, str):
            Labels = [Labels]
        elif isinstance(Labels, Iterable):
            Labels = list(Labels)
        else:
            Labels = [str(Labels)]

        if len(Labels) < Len:
            Labels = Labels + [''] * (Len - len(Labels))
        else:
            Labels = Labels[:Len]

        return Labels

    def _GetShowRange(self, NumPyDT):
        '''根据 数据类型生成 imshow 中 vmin、vmax 范围！'''
        if np.issubsctype(NumPyDT, np.integer):
            IInfo = np.iinfo(NumPyDT)
            VMin = IInfo.min
            VMax = IInfo.max
        elif np.issubsctype(NumPyDT, np.floating):
            FInfo = np.finfo(NumPyDT)
            VMin = FInfo.min
            VMax = FInfo.max
        else:
            VMin = VMax = None

        return VMin, VMax
    
    def _CreatePalette(self, CMap):
        '''根据数据生成调色板！'''
        # 调色板优先级 CMap > ColorTable

        ## 步骤1：先初始化色带
        if CMap is None:      
            Palette = None                
        elif isinstance(CMap, str):
            Palette = cor.Colormap(CMap).name
        elif isinstance(CMap, Iterable):
            Palette = cor.ListedColormap(np.array(CMap) / 255)
        elif isinstance(CMap, cor.Colormap):
            pass
        else:
            Palette = None

        ## 步骤2：更新色带
        if len(self.BandsID) == 1 and Palette is None: # 波段只有一个且调色板未配置
            Palette = self._GetPaletteFromColorTable()
        if isinstance(Palette, cor.Colormap) is False:
            Palette = plt.get_cmap(Palette)

        return Palette

    def _ForcedZoom(self):
        '''强制缩放数据！'''
        AxesX = self.Axes.figure.figbbox.xmax
        AxesY = self.Axes.figure.figbbox.ymax

        # 配置范围
        GEOT = self.GMADataSet.GeoTransform
        Columns = self.GMADataSet.Columns
        Rows = self.GMADataSet.Rows
  
        XZoom = Columns // AxesX
        YZoom = Rows // AxesY

        Resolution = GEOT[1] * max([XZoom, YZoom, 1])

        ## 缩放数据
        ZoomDataSet = gdal.Warp("", self.GMADataSet.GetGDALDataset(),
                                format = 'MEM',
                                xRes = Resolution,
                                yRes = Resolution)

        return DataSet(ZoomDataSet)

    def _Reproject(self, DrawDS):
        '''重投影'''

        # 重投影数据
        NoData = DrawDS.NoData
        if NoData is None:
            DT = DrawDS.DataType
            NoData = DefaultNDVLookup[DT]

        REDataSet = gdal.Warp("", DrawDS.GetGDALDataset(),
                              format = 'MEM',
                              dstNodata = NoData,
                              dstSRS = self.BaseMapProj.Proj,
                              )
        
        return DataSet(REDataSet)

    def _Clip(self, DrawDS, Extent):
        '''裁剪'''

        ClipDataSet = gdal.Warp("", DrawDS.GetGDALDataset(),
                                format = 'MEM',
                                outputBounds = Extent
                                )
        
        return DataSet(ClipDataSet)  
    
    def _GetDrawData(self, DrawDS, DSFeature):
        '''生成 掩膜数组！'''
        
        DrawData = DrawDS.ToArray(BandList = self.BandsID)
        Resolution = DrawDS.GeoTransform[1]

        NoData = DrawDS.NoData
        
        MaskDataSet = create.TranslateFeatureToDataSet(DSFeature, 
                                                       Resolution,
                                                       Attribute = None,
                                                       )
        MaskArray = MaskDataSet.ToArray().astype(np.bool8)
        
        if DrawData.ndim == 3:
            MaskArray = np.expand_dims(MaskArray, 0)
            
        # 如果出现了 数据和掩膜 形状不一样的情况，则对 数据和掩膜 进行裁剪确保两者一致
        SDD = list(DrawData.shape)
        SMA = list(MaskArray.shape)

        if SDD[-2:] != SMA[-2:]:
            Rows = min([SDD[-2], SMA[-2]])
            Columns = min([SDD[-1], SMA[-1]])
            MaskArray = MaskArray[..., :Rows, :Columns]
            DrawData = DrawData[..., :Rows, :Columns]
            
        if len(SDD) == 3 and SDD[0] != SMA[0]:
            MaskArray = np.repeat(MaskArray, SDD[0], axis = 0)

        ## 1.先掩膜边界外数组
        DrawData = np.ma.masked_array(DrawData, ~MaskArray)
        
        ## 2.在掩膜无效值
        if NoData is not None:
            if np.isnan(NoData):
                DrawData = np.ma.masked_invalid(DrawData, copy = False)
            else:
                DrawData = np.ma.masked_values(DrawData, NoData)
        
        return DrawData.data, DrawData.fill_value


    def _AdjustDataSet(self, ForcedZoom = True):
        '''调整栅格数据集'''
        
        # 1.缩放数据
        if ForcedZoom:
            DrawDS = self._ForcedZoom()          
        else:
            DrawDS = self.GMADataSet                

        # 2.重投影并控制范围
        DrawDS = self._Reproject(DrawDS)

        # 3.裁剪栅格，并生成掩膜数组
        ## 3.1 根据栅格数据集和底图范围，生成一个裁剪范围的四至边界
        DataBOU = DrawDS.Boundary
        FrameBOU = self.FrameFeature.Boundary
        
        Left = max((DataBOU[0], FrameBOU[0]))
        Bottom = max((DataBOU[1], FrameBOU[1]))
        Right = min((DataBOU[2], FrameBOU[2]))
        Top = min((DataBOU[3], FrameBOU[3]))
        
        ## 3.2 裁剪数据集
        DrawDS = self._Clip(DrawDS, [Left, Bottom, Right, Top])
        
        ## 3.3 创建掩膜要素
        BOUPoints = [[Left, Top], [Left, Bottom],
                     [Right, Bottom], [Right, Top]]

        DSFeature = create.CreateFeature(BOUPoints, Projection = self.BaseMapProj.Proj)
        DSFeature = DSFeature.Intersection(self.FrameFeature)
        
        ## 3.4 生成掩膜后的数据结果
        DrawData, NoData = self._GetDrawData(DrawDS, DSFeature)

        return DrawDS, DrawData, NoData
    
class PlotDataSet(PlotDSUtils):
    
    '''绘制栅格数据集'''
    def __init__(self, GMADataSet, Axes = None, Bands = None, BaseMapProj = None, ExtentFeature = None):

        super().__init__(GMADataSet, Axes, Bands, BaseMapProj, ExtentFeature)

    def Discrete(self, CMap = None, ForcedZoom = True, Stretch = None, StretchPROP = {}, Correction = None, CorrectionPROP = {},
                 UseDataRange = True, Zorder = None):
        '''绘制离散数据集！'''
        Palette = self._CreatePalette(CMap)

        # 1.自动调整数据
        DrawDS, DrawData, NoData = self._AdjustDataSet(ForcedZoom)
        
        # 2.数据拉伸
        if Stretch is not None:
            if 'IgnoreValue' not in StretchPROP:
                StretchPROP['IgnoreValue'] = NoData
                
            DrawData = adjust.StretchA(DrawData, Stretch, StretchPROP)
            
        # 3.拉伸后矫正
        if Correction is not None:
            if 'IgnoreValue' not in CorrectionPROP:
                CorrectionPROP['IgnoreValue'] = NoData
            DrawData = adjust.CorrectionA(DrawData, Correction, CorrectionPROP)
        
        if len(self.BandsID) > 1:
            self.Palette = None
            DrawData = np.transpose(DrawData, [1,2,0])

        if UseDataRange is True:
            VMin = DrawData.min()
            VMax = DrawData.max()
        else:
            DT = DrawData.dtype
            VMin, VMax = self._GetShowRange(DT)
                
        BOU = DrawDS.Boundary
        Extent = [BOU[0], BOU[2], BOU[1], BOU[3]]
        
        # 再次掩膜数组
        DrawData = np.ma.masked_values(DrawData, NoData)
        
        IM = self.Axes.imshow(DrawData,
                              cmap = Palette,
                              extent = Extent,
                              vmin = VMin,
                              vmax = VMax, 
                              zorder = Zorder,
                              interpolation = 'none')
        
        # self.Artist.append(Palette)
        self.IM = IM
        
        return IM

    def Classify(self, CMap = None, ForcedZoom = True, Remap = None, Method = 'Range', Labels = None, Zorder = None):
        '''绘制重分类数据集！'''
        Palette = self._CreatePalette(CMap)

        # 1.自动调整数据
        DrawDS, DrawData, NoData = self._AdjustDataSet(ForcedZoom)
        
        # 2.重分类
        if Remap is None:
            pass
        else:
            CondList, Values = adjust.RemapRange(Remap, NoData, Method)
            CondList = CondList.replace('Data', 'DrawData')
            DrawData = eval(f'np.select([{CondList}], [{Values}], default = {NoData})')
            # 根据重分类表数目提取颜色组成新色带
            Palette = cor.ListedColormap(Palette(np.linspace(0, 1, len(Remap))))   
            VNew = np.ma.masked_values([eval(V) for V in Values.split(',')[1:]], NoData)

        GDALDataSet = self.GMADataSet.GetGDALDataset()
        CTable = GDALDataSet.GetRasterBand(1).GetColorTable()
        
        if CMap is None and Palette.name != 'viridis':
            # 检测到了色彩映射表色带
            DT = DrawData.dtype
            VMin, VMax = self._GetShowRange(DT)     
        elif Remap is None:
            VMin = DrawData.min()
            VMax = DrawData.max()             
        else:
            VMin = VNew.min() # None # DrawData.min()
            VMax = VNew.max() # None # DrawData.max()
      
        BOU = DrawDS.Boundary
        Extent = [BOU[0], BOU[2], BOU[1], BOU[3]]

        # 再次掩膜数组
        DrawData = np.ma.masked_values(DrawData, NoData)

        # 4.绘图
        IM = self.Axes.imshow(DrawData,
                              cmap = Palette,
                              extent = Extent,
                              vmin = VMin,
                              vmax = VMax, 
                              zorder = Zorder,
                              interpolation = 'none')
            
        ### 生成图例参数以供绘制
        if Remap is None:
            pass
        elif isinstance(Palette, cor.LinearSegmentedColormap):
            pass
        else:
            # self.Artist = CreateArtists(Palette.colors)
            self.Artist = CreateArtists(Palette(np.linspace(0, 1, VNew[~VNew.mask].size)))
            if Labels is not None:
                self.Labels = self._GetLabelList(Labels, len(VNew))
            else:
                self.Labels = [''] * len(VNew)
            self.Labels = [self.Labels[i] for i in VNew.argsort() if VNew[i] != NoData]
            self.POptions = [[A.get_facecolor()[0]] for A in self.Artist]

        return IM
        

            

