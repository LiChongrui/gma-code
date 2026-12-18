# -*- coding: utf-8 -*-

from .base import Feature, np, pd, Iterable
from . import utils, cltbase

class PlotFUtils:
    '''通用要素绘制'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
            
        if isinstance(GMAFeature, Feature):
            self.PlotFeature = GMAFeature
        else:
            raise TypeError('Please enter the gma Feature.')

        self.Axes = utils.INITAxes(Axes, **kwargs)
        
        self._plot_item_type = utils.ResetGeomType(self.PlotFeature.GeomType)
        
        self.OptInfo = pd.DataFrame(columns = cltbase.OptInfoNames, dtype = 'object')
        self._set_features_()
        self.SelNum = len(self.OptInfo)
        
    def _set_features_(self):
        
        if self.OptInfo.empty is False:
            self.OptInfo = pd.DataFrame(columns = self.OptInfo.columns, dtype = 'object')
            
        if not self.PlotFeature.IsEmpty():
            self.OptInfo.loc[0, ['Features', 'SelID', 'GeomTypes']] = (self.PlotFeature, 
                                                                       0, 
                                                                       self._plot_item_type) 

    def __str__(self):  
        return f'<{self.__class__.__name__}:{self._plot_item_type}>'
    
    def __repr__(self):
        return f'<{self.__class__.__name__}:{self._plot_item_type}>'  
    
    def _get_labels_(self, Label = None, FieldName = None, Connector = ''):
        
        if Label is not None:
            Labels = utils.GetItems(Label, self.SelNum)
        elif FieldName is None:
            Labels = ''
        else:
            Fields = self.PlotFeature.Fields
            if isinstance(FieldName, str):
                if FieldName in Fields:
                    FieldName = [FieldName]
                else:
                    raise ValueError(f'Fields "{FieldName}" is not exist!')
            elif isinstance(FieldName, Iterable):
                for fn in FieldName:
                    if fn not in Fields:
                       raise ValueError(f'Fields "{fn}" is not exist!')
                FieldName = list(Fields)
            else:
                raise ValueError(f'Fields "{FieldName}" are not all exist!')
            
            Connector = str(Connector)
            Labels = Connector.join([str(Fields[fn]) for fn in FieldName])

        return Labels
    
    def _get_locs_(self, Position = 'Gravity', Select = 0):
        
        Selects = utils.GetSelects(Select, self.SelNum)
        Positions = utils.GetPositionFuns(Position, self.SelNum)

        LOCs = []
        for (i, ft), sel, pos in zip(self.OptInfo['Features'].items(),
                                     Selects, Positions):

            GeomCount = ft.GeometryCount
            if GeomCount > 1:
                cal_fun = 'area' if 'polygon' in ft.GeomType.lower() else 'length'
                cal_res = np.argsort([getattr(geom, cal_fun) for geom in ft._geom])[::-1]
                cal_res = cal_res[sel].tolist()

                loci = [getattr(ft._geom.get_sub_geom(si), pos)[0]
                        for si in cal_res]
            else:
                loci = [getattr(ft._geom, pos)[0]]

            LOCs.append(loci)
                
        return LOCs
          
class PlotFeature(PlotFUtils):
    '''绘制多边形'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
        
        super().__init__(GMAFeature, Axes, **kwargs)
        
    def Plot(self, FaceColor = '#BED2FF', Hatch = None, LineColor = '#B2B2B2',
             LineStyle = None, LineWidth = 0.5, PointSize = 0.5, PointMarker = None, 
             Label = None, FieldName = None, Connector = '', Zorder = None, **kwargs):
        
        '''绘制矢量要素'''
        Zorder = utils.GetZorder(Zorder)
 
        self.OptInfo['Labels'] = self._get_labels_(Label, FieldName, Connector)  

        GeomPROPs = utils.GetGeomPROPs(FaceColor, LineColor, Hatch, LineStyle, LineWidth, PointSize, 
                                       PointMarker, self.SelNum, **kwargs)
        
        for i, n in enumerate(cltbase.GeomStyleNames):
            self.OptInfo[n] = GeomPROPs[i]
        
        PlotOI = cltbase.PlotGeom(self.OptInfo, self.Axes)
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

        if Label is not None or FieldName is not None:
            self.OptInfo['Labels'] = self._get_labels_(Label, FieldName, Connector)
  
        ### 参数
        FontPROPs = utils.GetFontPROPs(Font, FontSize, FontPROP, SelNum = self.SelNum)
        FontColors = utils.GetColorsInHex(FontColor, SelNum = self.SelNum, **kwargs)
        Offsets = utils.GetOffsets(Offset, SelNum = self.SelNum)
        LOCs = self._get_locs_(Position, Select)
        
        self.OptInfo['FontPROPs'] = FontPROPs
        self.OptInfo['FontColors'] = FontColors
        self.OptInfo['Offsets'] = Offsets
        self.OptInfo['LOCs'] = LOCs

        # 添加标注
        PlotOI = cltbase.PlotText(self.OptInfo, self.Axes)
        PlotOI._Label(zorder = Zorder, **kwargs)
        
        return PlotOI
