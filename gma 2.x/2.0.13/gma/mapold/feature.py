# -*- coding: utf-8 -*-

from .base import Feature, pd
from . import utils, cltbase

class PlotFUtils:
    '''通用要素绘制'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
            
        if isinstance(GMAFeature, Feature):
            self.PlotFeature = GMAFeature
        else:
            raise TypeError('Please enter the gma Feature.')
            
        self._plot_ft_type = self.PlotFeature.GeomType

        self.Axes = utils.INITAxes(Axes, **kwargs)
        
    def __str__(self):  
        return f'<{self.__class__.__name__}:{self._plot_ft_type}>'
    
    def __repr__(self):
        return f'<{self.__class__.__name__}:{self._plot_ft_type}>'   
          
class PlotFeature(PlotFUtils):
    '''绘制多边形'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
        
        super().__init__(GMAFeature, Axes, **kwargs)
        
        self.GeomOptInfo = pd.DataFrame(columns = cltbase.GeomOptInfoNames, 
                                        dtype = 'object')
        self.TextOptInfo = pd.DataFrame(columns = cltbase.TextOptInfoNames, 
                                        dtype = 'object')
        self.FTOptInfos = []
        
    def Plot(self, FaceColor = '#BED2FF', Hatch = None, LineColor = '#B2B2B2',
             LineStyle = None, LineWidth = 0.5, PointSize = 0.5, PointMarker = None, 
             Label = None, FieldName = None, Connector = '', Zorder = None, **kwargs):

        '''绘制矢量图层'''
        Zorder = utils.GetZorder(Zorder)
        
        self.FTOptInfos = [cltbase.FTOptInfo(self.PlotFeature, 0)]
        
        PlotOpt = [FTOptI.GeomOpt(
                      FaceColor = FaceColor, Hatch = Hatch, LineColor = LineColor,
                      LineStyle = LineStyle, LineWidth = LineWidth,
                      PointSize = PointSize, PointMarker = PointMarker, Label = Label,
                      FieldName = FieldName, Connector = Connector, **kwargs
                      ) for FTOptI in self.FTOptInfos]

        self.GeomOptInfo = pd.DataFrame(PlotOpt, 
                                        columns = cltbase.GeomOptInfoNames,
                                        dtype = 'object'
                                        )
        
        PlotOI = cltbase.PlotGeom(self.GeomOptInfo, self.Axes)
        PlotOI._Plot(zorder = Zorder, **kwargs)

        return PlotOI
    
    def AddLabel(self, Label = None, FieldName = None, Connector = '', Position = 'Gravity',                  
                 Select = 0, Offset = (0, 10), FontColor = 'black', Font = None, FontSize = 9,
                 FontPROP = {}, Zorder = None, **kwargs):
        '''
        Label the polygon layer.

        **Optional
        ----------
        Labels = str or None. Default None.
            Manually set the feature labels. The number should be the same as the number of layer features.
            Otherwise, the shortfall will be assigned as null. Default(None) no labels.
        
        FieldName = list, str or None. Default None.
            Layer field used to configure the label. If 'FieldName' is configured, 'Labels' will be disabled.
            Default(None) no labels.
        
        Connector = str. Default ''.
            If 'FieldName' configures more than one field, the fields are connected with this symbol.
            
        Position = str. Default 'Gravity'.
            Label position. Defaults at the center of gravity of the geometry. Currently supports 
            'Gravity', 'Geometric'.

        Select = list or int. Default 0.
            If there are multiple geometries in an feature. Then label in these geometry.(Sorted by
            area in descending order.)

        Offset = float, tuple or list. Default (0, 10).
            Pixel offset in (X, Y) from the center of the point. If a list of (X, Y) tuples is provided, 
            a different offset is applied for each point. If it is a single value, then X = Y.

        FontColor = str, list, tuple or None. Default 'black'.
            The label color. If it is a list, assign a different color to each label. If None,
            a random color will be generated. For more, see matplotlib.

        Font = str, list or None. Default None.
            The font of the label. If it is a list, assign a different font to each label.
            Default(None) depends on the matplotlib setting.
        
        FontSize = float or list. Default 9.
            The font size of the label. If it is a list, assign a different font size to each label.
            For more, see matplotlib.font_manager.FontProperties.

        FontPROP = dict or list. Default {}.
            The other font properties of the label. If it is a list, assign a different properties to each label.
            For more, see matplotlib.font_manager.FontProperties.
             
        Zorder = int or None. Default None.
            The layer order. Used to control the order of the layers. Default(None) depends on the
            matplotlib setting.
            
        Returns
        ----------
        A list of matplotlib.text.Text.

        '''

        Zorder = utils.GetZorder(Zorder)

        if self.FTOptInfos == []:
            self.FTOptInfos = [cltbase.FTOptInfo(self.PlotFeature, 0)]
 
        TextOpt = [FTOptI.TextOpt(
                      Label = Label, FieldName = FieldName, Connector = Connector, 
                      Position = Position, Select = Select, Offset = Offset, 
                      FontColor = FontColor, Font = Font, FontSize = FontSize,
                      FontPROP = FontPROP, **kwargs
                      ) for FTOptI in self.FTOptInfos]
        
        self.TextOptInfo = pd.DataFrame(TextOpt, 
                                        columns = cltbase.TextOptInfoNames,
                                        dtype = 'object'
                                        )
        
        self.GeomOptInfo['Labels'] = self.TextOptInfo['Labels']
        
        # 添加标注
        PlotOI = cltbase.PlotText(self.TextOptInfo, self.Axes)
        PlotOI._Label(zorder = Zorder)
        
        return PlotOI
    
 
