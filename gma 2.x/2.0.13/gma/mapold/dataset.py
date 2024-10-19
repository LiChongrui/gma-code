# -*- coding: utf-8 -*-

from .base import (DataSet, Feature, np, Iterable, pd, SpatRef, CreatExtextBOU, 
                   CreateFeature, cor, plt)

from . import adjust, utils, cltbase

class PlotDSUtils:
    '''通用数据集绘制'''
    
    def __init__(self, GMADataSet, Axes = None, Bands = None, BaseMapProj = None, ExtentFeature = None, 
                 ForcedZoom = True, **kwargs):
        
        if isinstance(GMADataSet, DataSet):
            self.GMADataSet = GMADataSet
        else:
            raise TypeError('Please enter a gma DataSet.')
            
        self._plot_gds_name = self.GMADataSet.Name
            
        self.BaseMapProj = BaseMapProj
        self._INITProjInfo()
            
        # 记录需要波段, 超过4个波段则仅取前4个波段
        DSBands = np.arange(1, self.GMADataSet.Bands + 1)
        if Bands is None:
            if 3 <= len(DSBands) <= 4:
                self.BandsID = DSBands[:4]     
            else:
                self.BandsID = np.array([1])
        else:
            if isinstance(Bands, Iterable) is False:
                Bands = [Bands]
            self.BandsID = np.array([B for B in Bands if B in DSBands][:4])
        if self.BandsID.size == 0:
            raise TypeError(f'Please make sure at least one band ID <= {list(DSBands)}!')
        elif self.BandsID.size == 2:
            self.BandsID = self.BandsID[:1]

        # 范围框（与矢量数据不同，这里不需要用变更线切）    
        if isinstance(ExtentFeature, Feature):
            self.WorldFeature = ExtentFeature.Reproject(self.BaseMapProj)
        else:
            self.WorldFeature = self.BaseMapProj.GetUseFeatureInWGS84()
            
        self.Axes = utils.INITAxes(Axes)  
        
        self._AdjustDataSet(ForcedZoom)
        
        self.GeomOptInfo = pd.DataFrame(columns = cltbase.GeomOptInfoNames, 
                                        dtype = 'object')
        
    def __str__(self):  
        return f'<{self.__class__.__name__}:{self._plot_gds_name}>'
    
    def __repr__(self):
        return f'<{self.__class__.__name__}:{self._plot_gds_name}>' 
        
    def _AdjustDataSet(self, ForcedZoom = True):
        '''调整栅格数据集'''
            
        # 1.提取栅格
        self.GMADataSet = self.GMADataSet[self.BandsID - 1]
        
        if self.GMADataSet.Projection == '':
            return
        
        # 2.缩放数据
        if ForcedZoom:
            self.GMADataSet = self._ForcedZoom()
 
        # 3.重投影并控制范围
        self.GMADataSet = self.GMADataSet.Reproject(self.BaseMapProj)

        # 4.裁剪栅格
        DSBOUPoints = np.concatenate(CreatExtextBOU(*self.GMADataSet.Boundary))
        DSBOUFT = CreateFeature(DSBOUPoints, GeomType = 'Polygon', 
                                Proj = self.GMADataSet.SpatRef)
        
        ClipFT = self.WorldFeature.ToLayer().Clip(DSBOUFT.ToLayer())

        self.GMADataSet = self.GMADataSet.Clip(ClipFT)  
        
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
        if self.BandsID.size == 1:
            CTable = self.GMADataSet.GetColorTable(self.BandsID)
        else:
            CTable = {}
            
        if CTable:    
            self.CT = True
        
        if CTable: ## 将色彩色彩映射表转换为 matplolib 色带
            P = np.array(list(CTable.values())) / 255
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
        self.CT = False

        ## 步骤1：先初始化色带
        if CMap is None:      
            Palette = None                
        elif isinstance(CMap, str):
            Palette = cor.Colormap(CMap).name
        elif isinstance(CMap, Iterable):
            Palette = cor.ListedColormap(list(CMap))
        elif isinstance(CMap, cor.Colormap):
            Palette = CMap
        else:
            Palette = None

        ## 步骤2：更新色带
        if self.BandsID.size == 1 and Palette is None: # 波段只有一个且调色板未配置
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
        ZoomDataSet = self.GMADataSet.Resample(Resolution)
      
        return ZoomDataSet

    def _GetPlotData(self):
        '''获取绘图数据'''
        
        BOU = self.GMADataSet.Boundary
        
        DrawData = self.GMADataSet.ToArray()
        
        if DrawData.ndim == 3:
            DrawData = np.transpose(DrawData, [1,2,0])
            
        NoData = self.GMADataSet.NoData

        Extent = [BOU[0], BOU[2], BOU[1], BOU[3]]
        
        return Extent, DrawData, NoData
    
class PlotDataSet(PlotDSUtils):
    
    '''绘制栅格数据集'''
    def __init__(self, GMADataSet, Axes = None, Bands = None, BaseMapProj = None, ExtentFeature = None,
                 ForcedZoom = True, **kwargs):

        super().__init__(GMADataSet, Axes, Bands, BaseMapProj, ExtentFeature,
                         ForcedZoom, **kwargs)

    def Discrete(self, CMap = None, Stretch = None, StretchPROP = {}, Correction = None, CorrectionPROP = {},
                 UseDataRange = True, Zorder = None, **kwargs):
        
        '''绘制离散数据集！'''
        Palette = self._CreatePalette(CMap)
        Zorder = utils.GetZorder(Zorder)

        # 1.自动调整数据
        Extent, DrawData, NoData = self._GetPlotData()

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
        
        # 再次掩膜数组
        DrawData = np.ma.masked_values(DrawData, NoData)
        DrawData = np.ma.masked_invalid(DrawData)
        
        if self.CT:
            UseDataRange = False

        if UseDataRange is False:
            DT = DrawData.dtype
            VMin, VMax = self._GetShowRange(DT)
        else:
            VMin, VMax = np.nanmin(DrawData), np.nanmax(DrawData)

        self.IM = self.Axes.imshow(DrawData,
                                   cmap = Palette,
                                   extent = Extent,
                                   vmin = VMin,
                                   vmax = VMax, 
                                   zorder = Zorder,
                                   interpolation = 'none', 
                                   **kwargs)
  
        return self.IM

    def Classify(self, CMap = None, Remap = None, Method = 'Range', Labels = None, Zorder = None,
                 **kwargs):
        '''绘制重分类数据集！'''
        
        Palette = self._CreatePalette(CMap)
        Zorder = utils.GetZorder(Zorder)

        # 1.自动调整数据
        Extent, DrawData, NoData = self._GetPlotData()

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

        # 再次掩膜数组
        DrawData = np.ma.masked_values(DrawData, NoData)     
        DrawData = np.ma.masked_invalid(DrawData)
        
        if self.CT:
            DT = DrawData.dtype
            VMin, VMax = self._GetShowRange(DT)
        elif Remap is None:
            VMin, VMax = DrawData.min(),  DrawData.max()          
        else:
            VMin = VNew.min() # None # DrawData.min()
            VMax = VNew.max() # None # DrawData.max()
    
        # 4.绘图
        self.IM = self.Axes.imshow(DrawData,
                                   cmap = Palette,
                                   extent = Extent,
                                   vmin = VMin,
                                   vmax = VMax, 
                                   zorder = Zorder,
                                   interpolation = 'none',
                                   **kwargs)
            
        ### 生成图例参数以供绘制
        if Remap is None:
            pass
        elif isinstance(Palette, cor.LinearSegmentedColormap):
            pass
        else:
            Colors = Palette(np.linspace(0, 1, VNew[~VNew.mask].size))
            Artists = utils.CreateArtists(Colors)
            FaceColors = [cor.to_hex(C, keep_alpha = True) for C in Colors]
            
            if Labels is not None:
                Labels = self._GetLabelList(Labels, len(VNew))
            else:
                Labels = [''] * len(VNew)
            Labels = [Labels[i] for i in VNew.argsort() if VNew[i] != NoData]
        
            self.GeomOptInfo['FaceColors'] = FaceColors
            self.GeomOptInfo['Labels'] = Labels
            self.GeomOptInfo['Artists'] = Artists
            self.GeomOptInfo['GeomTypes'] = 'ConRaster'
            
            self.GeomOptInfo.fillna('', inplace = True)

        return self.IM
        

            

