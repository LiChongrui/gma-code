# -*- coding: utf-8 -*-

from ..algorithm.core.dataio import *
from .utils import *
from .adjust import *
from .rcs import SpatRef

class PlotDSUtils:
    '''通用数据集绘制'''
    
    def __init__(self, GMADataSet, Axes = None, Bands = None, BaseMapProj = None, Extent = None):
        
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
        
        # 记录
        self.Artist = []
        self.Labels = []
        self.POptions = []
        self.GeomType = 'ConRaster'

        self.Extent = Extent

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

    def _GetLabelList(self, Labels):
        '''生成标签列表'''
        Len = len(self.Artist)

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

    def _Reproject(self, ZoomDataSet):
        '''重投影'''

        # 重投影数据
        NoData = ZoomDataSet.NoData
        if NoData is None:
            DT = ZoomDataSet.DataType
            NoData = DefaultNDVLookup[DT]

        REDataSet = gdal.Warp("", ZoomDataSet.GetGDALDataset(),
                              format = 'MEM',
                              dstNodata = NoData,
                              dstSRS = self.BaseMapProj.Proj,
                              outputBounds = self.Extent,
                              # outputBoundsSRS = 'WGS84'
                              )
        
        return DataSet(REDataSet)  
                
    
class PlotDataSet(PlotDSUtils):
    
    '''绘制栅格数据集'''
    def __init__(self, GMADataSet, Axes = None, Bands = None, BaseMapProj = None, Extent = None):

        super().__init__(GMADataSet, Axes, Bands, BaseMapProj, Extent)

    def Discrete(self, CMap = None, ForcedZoom = True, Stretch = None, StretchPROP = {}, Correction = None, CorrectionPROP = {},
                 UseDataRange = True, Zorder = None):
        '''绘制离散数据集！'''
        Palette = self._CreatePalette(CMap)

        # 1.缩放数据
        if ForcedZoom:
            DrawDS = self._ForcedZoom()
        else:
            DrawDS = self.GMADataSet
            
        # 2.重投影并控制范围
        DrawDS = self._Reproject(DrawDS)
        NoData = DrawDS.NoData

        DrawData = DrawDS.ToArray(BandList = self.BandsID)

        # 3.数据拉伸
        if Stretch is not None:
            if 'IgnoreValue' not in StretchPROP:
                StretchPROP['IgnoreValue'] = NoData
                
            DrawData = StretchA(DrawData, Stretch, StretchPROP)
            
        # 4.拉伸后矫正
        if Correction is not None:
            if 'IgnoreValue' not in CorrectionPROP:
                CorrectionPROP['IgnoreValue'] = NoData
            DrawData = CorrectionA(DrawData, Correction, CorrectionPROP)
        
        if len(self.BandsID) > 1:
            self.Palette = None
            DrawData = np.transpose(DrawData, [1,2,0])

        ## 配置数据范围
        if NoData is not None:
            if np.isnan(NoData):
                DrawData = np.ma.masked_invalid(DrawData, copy = False)
            else:
                DrawData = np.ma.masked_values(DrawData, NoData)

        if UseDataRange is True:
            VMin = None # DrawData.min()
            VMax = None # DrawData.max()
        else:
            DT = DrawData.dtype
            VMin, VMax = self._GetShowRange(DT)
                
        BOU = DrawDS.Boundary
        Extent = [BOU[0], BOU[2], BOU[1], BOU[3]]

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

        # 1.缩放数据
        if ForcedZoom:
            DrawDS = self._ForcedZoom()
        else:
            DrawDS = self.GMADataSet
            
        # 2.重投影并控制范围
        DrawDS = self._Reproject(DrawDS)
        NoData = DrawDS.NoData

        DrawData = DrawDS.ToArray(BandList = self.BandsID[:1])

        # 3.重分类
        if Remap is None:
            pass
        else:
            CondList, Values = RemapRange(Remap, NoData, Method)
            CondList = CondList.replace('Data', 'DrawData')
            DrawData = eval(f'np.select([{CondList}], [{Values}], default = {NoData})')
            # 根据重分类表数目提取颜色组成新色带
            Palette = cor.ListedColormap(Palette(np.linspace(0, 1, len(Remap))))   

        if NoData is not None:
            if np.isnan(NoData):
                DrawData = np.ma.masked_invalid(DrawData, copy = False)
            else:
                DrawData = np.ma.masked_values(DrawData, NoData)

        
        GDALDataSet = self.GMADataSet.GetGDALDataset()
        CTable = GDALDataSet.GetRasterBand(1).GetColorTable()
        
        if CMap is None and Palette.name != 'viridis':
            # 检测到了色彩映射表色带
            DT = DrawData.dtype
            VMin, VMax = self._GetShowRange(DT)            
        else:
            VNew = Values.split(',')
            VMin = float(VNew[1])# None # DrawData.min()
            VMax = float(VNew[-1])# None # DrawData.max()

        
        BOU = DrawDS.Boundary
        Extent = [BOU[0], BOU[2], BOU[1], BOU[3]]

        
        # 4.绘图
        IM = self.Axes.imshow(DrawData,
                              cmap = Palette,
                              extent = Extent,
                              vmin = VMin,
                              vmax = VMax, 
                              zorder = Zorder,
                              interpolation = 'none')
            
        ### 生成图例参数以供绘制
        if isinstance(Palette, cor.LinearSegmentedColormap):
            pass
        else:
            self.Artist = CreateArtists(Palette.colors)
            self.POptions = [[A.get_facecolor()[0]] for A in self.Artist]

            if Labels is not None:
                self.Labels = self._GetLabelList(Labels)
            else:
                self.Labels = [''] * len(self.Artist)

        return IM
        

            

