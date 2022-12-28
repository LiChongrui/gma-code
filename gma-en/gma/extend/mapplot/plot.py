# -*- coding: utf-8 -*-
import matplotlib.collections as clt

from functools import partial

from ...algorithm.core.dataio import *
from ...algorithm.spmis.meatran import *
from ...algorithm.core.gcreate import CreatePolygon
from .utils import *

class PlotFeature:
    '''绘制矢量要素'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
            
        if isinstance(GMAFeature, Feature):
            self.GMAFeature = GMAFeature
        elif isinstance(GMAFeature, ogr.Feature):
            self.GMAFeature = Feature(GMAFeature)
        else:
            raise TypeError('Please enter the gma Feature.')

        self.ELECollection = self._ELECollections()
        
        self.Left, self.Bottom, self.Right, self.Top = self._GetBoundary()
        
        if Axes is None:
            ## 根据图层范围自动调整长宽比
            X = self.Right - self.Left
            Y = self.Top - self.Bottom
            if X > Y:
                Width = 10
                Height = Y / X * Width
            else:
                Height = 10
                Width = X / Y * Height
            Fig = plt.figure(figsize = (Width, Height), dpi = 200)
            Axes = plt.subplot(1, 1, 1, **kwargs) 
            # plt.axis('equal')
            plt.axis('scaled')
        elif issubclass(plt.Subplot, type(Axes)) is False:
            raise TypeError('Please enter the matplotlib subplot.')

        self.Axes = Axes

    def _GetLabel(self, FieldName, Connector = ''):
        '''获取标注'''
        
        Fields = self.GMAFeature.Fields
        
        if isinstance(FieldName, (tuple, list)):
            pass
        else:
            FieldName = [str(FieldName)]
        
        for F in FieldName:
            if F not in Fields:
                raise ValueError(f'Field name "{F}" does not exist!')
                
        Label = str(Connector).join([str(Fields[F]) for F in FieldName])
        
        return Label
          
    def _ELECollections(self):
        '''解包多要素集合'''
        P = self.GMAFeature.Points
        
        while isinstance(P[0], list):
            if isinstance(P[0][0], list):
                if isinstance(P[0][0][0], list) is False:
                    break
            P = sum(P, [])
        
        return P
    
    def _PopP(self, **kwargs):
        '''删除重复参数'''
        for k in ['facecolor', 'edgecolor', 'hatch', 'linestyle', 'linewidth', 'ls', 'lw', 'ec', 'fc']:
            if k in kwargs:
                kwargs.pop(k)
        return kwargs
    
    def _GetBoundary(self):
        '''获取要素边界'''
        self.Points2D = sum(self.ELECollection, [])
        XMIN, YMIN = np.min(self.Points2D, axis = 0)
        XMAX, YMAX = np.max(self.Points2D, axis = 0)
        
        Left, Right = XMIN - (XMAX - XMIN) * 0.05, XMAX + (XMAX - XMIN) * 0.05
        Bottom, Top = YMIN - (YMAX - YMIN) * 0.05, YMAX + (YMAX - YMIN) * 0.05
     
        return Left, Bottom, Right, Top
    
    def _SetLIM(self, ADBoundary):
        '''自动调整显示范围'''
        if ADBoundary == True:
            self.Axes.set_xlim(self.Left, self.Right)
            self.Axes.set_ylim(self.Bottom, self.Top)          
    
    def Polygon(self, FaceColor = None, EdgeColor = None, Hatch = None, LineStyle = None, LineWidth = None, ADBoundary = True, **kwargs):
        '''绘制多边形'''
        
        kwargs = self._PopP(**kwargs)

        FaceColor, EdgeColor, Hatch, LineStyle, LineWidth = PlotOptions(FaceColor, EdgeColor, Hatch, LineStyle, LineWidth)
        
        Collection = clt.PolyCollection(self.ELECollection, 
                                        facecolor = FaceColor, 
                                        edgecolor = EdgeColor, 
                                        hatch = Hatch,
                                        linestyle = LineStyle,
                                        linewidth = LineWidth,
                                        **kwargs)  
        
        self.Axes.add_collection(Collection)
        
        self._SetLIM(ADBoundary)   
        
        return self.Axes

    
    def Line(self, EdgeColor = None, LineStyle = None, LineWidth = None, ADBoundary = True, **kwargs):
        '''绘制线'''
        kwargs = self._PopP(**kwargs)
        
        EdgeColor = GetColor(EdgeColor)
        LineWidth = GetLineWidth(LineWidth)
        LineStyle = GetLineStyle(LineStyle)

        Collection = clt.LineCollection(self.ELECollection, 
                                        edgecolor = EdgeColor, 
                                        linestyle = LineStyle,
                                        linewidth = LineWidth,
                                        **kwargs)  
        
        self.Axes.add_collection(Collection)
            
        self._SetLIM(ADBoundary)   
        return self.Axes
        
    def Point(self, Color = None, Size = None, Marker = None, ADBoundary = True, **kwargs):
        '''绘制点'''
        for k in ['c', 's', 'marker']:
            if k in kwargs:
                kwargs.pop(k)

        Color = [GetColor(Color)]
        Size = GetPointSize(Size)
        Marker = GetMarker(Marker)
            
        self.Axes.scatter(*np.array(self.Points2D).T, 
                          c = Color,
                          s = Size, 
                          marker = Marker,
                          **kwargs)
        
        self._SetLIM(ADBoundary)   
        
        return self.Axes

    def Label(self, Label = None, FieldName = None, Connector = '', LOC = 'Gravity', 
              AreaLimit = 0.001, **kwargs):
        
        '''标注图层'''
        if Label is None and FieldName is None:
            LS = '' 
        elif Label is not None:
            LS = str(Label)
        else:
            LS = self._GetLabel(FieldName, Connector)
            
        for ELE in self.ELECollection:
            ELE = np.array(ELE)[:, :2]
            if ELE[0] == []:
                continue
            Area = Shoelace(ELE)
            if Area < AreaLimit:
                continue
            
            X, Y = CenterOfGravity(ELE)

            self.Axes.text(X, Y , LS, family = 'simsun', 
                           ha = 'center',
                           va = 'center',
                           **kwargs)
            
        return self.Axes

class PlotLayer: 
    '''绘制矢量图层'''
    
    def __init__(self, GMALayer, Axes = None, Boundary = None, FID = None, **kwargs):
        
        if isinstance(GMALayer, Layer):
            self.GMALayer = GMALayer
        elif isinstance(GMALayer, ogr.Layer):
            self.GMALayer = Layer(GMALayer)
        else:
            raise TypeError('Please enter the gma layer.')
            
        BBox = self.GMALayer.Boundary
        self.XLIM = [BBox[0] - (BBox[2] - BBox[0]) * 0.05,
                     BBox[2] + (BBox[2] - BBox[0]) * 0.05]
        self.YLIM = [BBox[1] - (BBox[3] - BBox[1]) * 0.05,
                     BBox[3] + (BBox[3] - BBox[1]) * 0.05]
    
        if Boundary is None:
            self.Left, self.Right = self.XLIM
            self.Bottom, self.Top = self.YLIM   
        else:
            self.Left, self.Bottom, self.Right, self.Top = INITBoundary(Boundary)

        self.BFeature = self._CreateBGeom()
        
        if Axes is None:
            ## 根据图层范围自动调整长宽比
            X = self.Right - self.Left
            Y = self.Top - self.Bottom
            if X > Y:
                Width = 8
                Height = Y / X * Width
            else:
                Height = 8
                Width = X / Y * Height
     
            Fig = plt.figure(figsize = (Width, Height), dpi = 200)
            Axes = plt.subplot(1, 1, 1, **kwargs) 
            # plt.axis('equal')
            plt.axis('scaled')

        elif issubclass(plt.Subplot, type(Axes)) is False:
            raise TypeError('Please enter the matplotlib subplot.')

        self.Axes = Axes
        
        # 记录需要绘制
        if FID is None:
            self.FID = np.arange(self.GMALayer.FeatureCount)
        else:
            FID = ToNumericArray(FID)
            self.FID = np.unique(FID[np.where((FID >= 0)&(FID <= self.GMALayer.FeatureCount - 1), 
                                    True, False)])

        self.DrawFeatureInfo = list(self._FeatureIterator())
 
    def _CreateBGeom(self):
        '''创建一个视图范围内的几何体'''
        Points = [[self.Left, self.Top], 
                  [self.Left, self.Bottom],
                  [self.Right, self.Bottom],
                  [self.Right, self.Top]]
        
        self.BPolygon = CreatePolygon(Points)
    
    def _FeatureIterator(self):
        '''要素迭代器'''
        for FID in self.FID:
            FU = self.GMALayer.GetFeature(FID)
            if FU._Geometry.Intersects(self.BPolygon):
                # FEA = ogr.Feature(ogr.FeatureDefn())
                # FEA.SetGeometry(FU._Geometry.Intersection(self.BPolygon))
                yield FID, FU #, Feature(FEA)
                
    def _SetLIM(self):
        '''更新轴范围'''
        self.Axes.set_xlim(*self.XLIM)
        self.Axes.set_ylim(*self.YLIM)

        
    def DrawPolygon(self, FaceColor = None, EdgeColor = None, Hatch = None, LineStyle = None, LineWidth = None, **kwargs):
        '''绘制图层'''
        GetP = partial(GetPOptions, FaceColor = FaceColor, EdgeColor = EdgeColor, 
                       Hatch = Hatch, LineStyle = LineStyle, LineWidth = LineWidth)

        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            
            gmp = PlotFeature(FU, self.Axes)
            
            FC, EC, H, LS, LW  = GetP(i)

            gmp.Polygon(FaceColor = FC, EdgeColor = EC, Hatch = H, LineStyle = LS, LineWidth = LW, 
                        ADBoundary = False, **kwargs)
            
        self._SetLIM() 
        
        return self.Axes
    
    
    def _GetLabelList(self, FieldName, Connector = ''):
        '''获取标注列表'''
        FN = self.GMALayer.FieldsInfo['Field Name'].to_list()
        
        if isinstance(FieldName, (tuple, list)):
            pass
        else:
            FieldName = [str(FieldName)]
        
        for F in FieldName:
            if F not in FN:
                raise ValueError(f'Field name "{F}" does not exist!')     
                
        LL = []

        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            Fields = FU.Fields
            Label = str(Connector).join([str(Fields[F]) for F in FieldName])
            LL.append(Label)
        
        return LL
    
    def AddLegend(self, LegendName = 'Lenged', Labels = None, LOC = 'best', 
                  NColumns = 2, FontSize = 10, LabelColor = 'black', MarkerScale = None, 
                  ColumnSpacing = None,**kwargs):
        '''绘制图例'''
        NUM = len(self.FID)
        if Labels is None:
            Labels = [''] * NUM
        elif isinstance(Labels, (list, tuple, pd.Series)):
            if len(Labels) < NUM:
                Labels = list(Labels)
                Labels = Labels + [Labels[-1]] * (NUM - len(Labels))
        else:
            Labels = self._GetLabelList(Labels)       
            
        self.Axes.legend(Labels, title = LegendName,
                         loc = LOC,
                         ncol = NColumns,
                         fontsize = FontSize,
                         labelcolor = LabelColor,
                         markerscale = MarkerScale,
                         frameon = False,
                         columnspacing = ColumnSpacing,
                         **kwargs)
        
        return self.Axes
        
        

    # def AddLegend(self, LegendName = 'Lenged', LengedInterval = 0.05, 
    #               LegendSize = 10, FontFamily = 'SimSun', LabelList = None, 
    #               TextInterval = 0.01, LOC = (0.1, 0.4), FontColor = 'black',
    #               SCA = 0.04, AspectRatio = 1.5, Columns = 2, ColumnWide = 0.3, 
    #               RowInterval = 0.015, FontSize = 8, EdgeWidth = 0.1, Axes = None):
        
    #     '''绘制图例'''
        
    #     if self.ColorOPT is None:
    #         raise RuntimeError('Please draw the layer first!')
        
        
    #     COPT = [str(X) for X in self.ColorOPT] 
    #     COPT = sorted(set(COPT), key = COPT.index)
            
    #     NUM = len(COPT)

    #     if LabelList is None:
    #         LabelList = [''] * NUM
    #     elif isinstance(LabelList, (list, tuple,  pd.Series)):
    #         if len(LabelList) < NUM:
    #             LabelList = list(LabelList)
    #             LabelList = LabelList + [LabelList[-1]] * (NUM - len(LabelList))
    #     else:
    #         LabelList = self._GetLabelList(LabelList)     

    #     if issubclass(plt.Subplot, type(Axes)) is False:
    #         self.A = self.Axes
    #     else:
    #         self.A = Axes# plt.axes(None)
    #         self.A.axis('off')
        
    #     # 位置处理
    #     MinX, MaxX = self.A.get_xlim()
    #     MinY, MaxY = self.A.get_ylim()
    #     WidthY, WidthX = MaxY - MinY, MaxX - MinX
        
    #     ## 每个要素大小
    #     YLength = WidthY * SCA
    #     XLength = YLength * AspectRatio
        
    #     # 要素间隔
    #     YWidth = YLength + WidthY * RowInterval
    #     XWidth = WidthX * ColumnWide
        
    #     # 确定初始位置
    #     SX, SY = MinX + WidthX * LOC[0], MinY + WidthY * LOC[1] - YLength
        
    #     # 确定每个图例 左下角位置
    #     Rows = np.ceil(NUM / Columns)
    #     LOCS = [(SX + XWidth * x, SY - YWidth * y)  for x in range(Columns) for y in np.arange(Rows)]
    #     Box = partial(ptc.Rectangle, width = XLength, height = YLength, zorder = 100)
        
    #     # 绘制图例名
    #     self.A.text(s = LegendName, 
    #                    x = MinX + WidthX * LOC[0], 
    #                    y = SY + YLength + WidthY * LengedInterval, 
    #                    fontdict = {'family': FontFamily}, 
    #                    fontsize = LegendSize, 
    #                    color = FontColor,
    #                    horizontalalignment = 'left', 
    #                    verticalalignment = 'bottom',
    #                    zorder = 100)        

    #     for i in range(NUM):

    #         # 绘制方框
    #         OPT = eval(COPT[i])
    #         LEGBox = Box(LOCS[i], 
    #                      facecolor = OPT[0], 
    #                      edgecolor = OPT[1], 
    #                      hatch = OPT[2],
    #                      linestyle = OPT[3], 
    #                      linewidth = OPT[4])
            
    #         self.A.add_patch(LEGBox)
    #         # 绘制文本
    #         TextLOC = (LOCS[i][0] + XLength + WidthX * TextInterval, LOCS[i][1] + 0.5 * YLength)
    #         self.A.text(s = LabelList[i],
    #                        x = TextLOC[0],
    #                        y = TextLOC[1],
    #                        fontsize = FontSize,
    #                        horizontalalignment = 'left',
    #                        verticalalignment = 'center',
    #                        color = FontColor,
    #                        fontdict = {'family': FontFamily},
    #                        zorder = 100)
        
    #     self._SetLIM() 
            
    #     return self.A
            
            
    def AddLabel(self, FieldName, Connector = '', AreaLimit = 5, **kwargs):
        '''标注图层'''
        # LL = self._GetLabelList(FieldName, Connector = Connector)

        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            
            gmp = PlotFeature(FU, self.Axes)
            gmp.Label(FieldName = FieldName, Connector = Connector, 
                      AreaLimit = AreaLimit, **kwargs)

        self._SetLIM() 
            
        return self.Axes   
            
            
        
    