# -*- coding: utf-8 -*-
"""
空间插值！
"""

from ...core.iplib import np
from ...core.iplib import spatial
from ...core.arrpro import ToNumericArray
from ...core.check import ValueType

DefaultParameters = {'Linear': ['Slope', 'Nugget'],
                     'Power': ['Scale', 'Exponent', 'Nugget'],
                     'Gaussian': ['PSill', 'Range', 'Nugget'],
                     'Spherical': ['PSill', 'Range', 'Nugget'],
                     'Exponential': ['PSill', 'Range', 'Nugget'],
                     'HoleEffect': ['PSill', 'Range', 'Nugget']}

def AdjustAnisotropy(Points, Center, Scale, Angle):
    """调整数据坐标以考虑各向异性。"""
    
    Points, Center = ToNumericArray(Points), ToNumericArray(Center)
    Ndim = Points.shape[1]
    
    Scale = ToNumericArray(Scale).flatten()
    Scale = np.pad(Scale, (0, np.max([0, Ndim - Scale.size])), mode = 'edge')
    
    Angle = ToNumericArray(Angle).flatten()
    Angle = np.pad(Angle, (0, np.max([0, Ndim - Angle.size])), mode = 'edge')    
    Angle = np.radians(Angle)

    if Ndim == 2:
        Stretch = np.array([[1, 0], 
                            [0, Scale[0]]])
        RotTot = np.array([[np.cos(-Angle[0]), -np.sin(-Angle[0])],
                           [np.sin(-Angle[0]), np.cos(-Angle[0])]])
    elif Ndim == 3:
        Stretch = np.array([[1.0, 0.0, 0.0], 
                            [0.0, Scale[0], 0.0], 
                            [0.0, 0.0, Scale[1]]])
        RotateX = np.array([[1.0, 0.0, 0.0],
                            [0.0, np.cos(-Angle[0]), -np.sin(-Angle[0])],
                            [0.0, np.sin(-Angle[0]), np.cos(-Angle[0])]])
        RotateY = np.array([[np.cos(-Angle[1]), 0.0, np.sin(-Angle[1])],
                            [0.0, 1.0, 0.0],
                            [-np.sin(-Angle[1]), 0.0, np.cos(-Angle[1])]])
        RotateZ = np.array([[np.cos(-Angle[2]), -np.sin(-Angle[2]), 0.0],
                            [np.sin(-Angle[2]), np.cos(-Angle[2]), 0.0],
                            [0.0, 0.0, 1.0]])
        RotTot = np.dot(RotateZ, np.dot(RotateY, RotateX))
        
    Points = Points - Center 

    ADJPoints = np.dot(Stretch, np.dot(RotTot, Points.T)).T + Center

    return ADJPoints

def GetVariogramParameters(VariogramModel, VariogramParameters):
    """获取半变异函数参数"""
    
    if VariogramModel not in DefaultParameters:
        raise ValueError(f'Please select the model from {", ".join(DefaultParameters)}!')
    
    if VariogramParameters is None:
        
        Parameters = None

    elif isinstance(VariogramParameters, dict):
        ParNames = DefaultParameters[VariogramModel]
        SetNames = list(VariogramParameters.keys())
        
        if set(ParNames) & set(SetNames) != set(ParNames):
            raise KeyError(f"{VariogramModel} model requires {len(ParNames)} parameters of {', '.join(ParNames)}!")
        else:
            Parameters = [ValueType(VariogramParameters[P], 'rnumber') for P in ParNames]
    else:

        raise TypeError("Variogram parameters must be None or a dictionary!")
    
    return VariogramModel, Parameters

def GreatCircleDistance(Point1, Point2, Mode = 0):
    """计算 Point1, Point2 之间的大圆距离"""
    Point1, Point2 = ToNumericArray(Point1), ToNumericArray(Point2)

    if Mode == 0:
        X2 = Point2[:,[0]].T
        Y2 = Point2[:,[1]].T
    else:
        X2 = Point2[:,[0]]
        Y2 = Point2[:,[1]]
  
    if len(X2) == len(Point1) or len(X2) == 1 or len(Point1) == 1:
        pass
    else:
        raise ValueError("The number of coordinate points in the two groups in the corresponding mode is not the same!")
        
    LAT1, LAT2 = map(np.radians, [Point1[:,[1]], Y2])
    DLON = np.radians(X2 - Point1[:,[0]])        
    
    C1 = np.cos(LAT1)
    S1 = np.sin(LAT1)
    C2 = np.cos(LAT2)
    S2 = np.sin(LAT2)
    CD = np.cos(DLON)
    
    return 180.0 / np.pi * np.arctan2(np.sqrt((C2 * np.sin(DLON)) ** 2 + (C1 * S2 - S1 * C2 * CD) ** 2), S1 * S2 + C1 * C2 * CD)

def INITVariogramModel(Points, Values, NLags, GType):
    """初始化半变异模型其他参数"""

    if GType == 'GEOGCS':
        d = GreatCircleDistance(Points, Points)
        g = 0.5 * (Values[None, :] - Values[:, None]) ** 2.0
        indices = np.indices(d.shape)
        d = d[(indices[0, :, :] > indices[1, :, :])]
        g = g[(indices[0, :, :] > indices[1, :, :])]
    elif GType == 'PROJCS':
        Points = ToNumericArray(Points)
        d = spatial.distance.pdist(Points, metric = "euclidean")
        g = 0.5 * spatial.distance.pdist(Values[:, None], metric = "sqeuclidean")
    else:
        raise TypeError("This type is not supported {GType}!")
        
    DMax = np.max(d)
    DMin = np.min(d)
    DD = (DMax - DMin) / NLags
    Bins = DMin + DD * np.arange(NLags)
    DMax += 0.001
    Bins = np.append(Bins, DMax)

    Lags = np.zeros(NLags)
    Semivariance = np.zeros(NLags)
    for n in range(NLags):
        Lags[n] = np.mean(d[(d >= Bins[n]) & (d < Bins[n + 1])])
        Semivariance[n] = np.mean(g[(d >= Bins[n]) & (d < Bins[n + 1])])
    Lags = Lags[~np.isnan(Semivariance)]
    Semivariance = Semivariance[~np.isnan(Semivariance)]
        
    return Lags, Semivariance
