# -*- coding: utf-8 -*-
from .utils import _InitCONTClass

@_InitCONTClass
class AngularUnits:
    '''Angular Units.'''
    Arcminute = 0.000290888
    Arcsecond = 4.84814E-06
    Degree = 0.0174532925199433
    Gon = 0.017453293
    Grad = 0.015707963
    Microradian = 1E-06
    Mil6400 = 0.000981748
    Milliarcsecond = 4.84814E-09
    MinuteCentesimal = 0.00015708
    Radian = 1
    SecondCentesimal = 1.5708E-06
    
@_InitCONTClass
class LinearUnits:    
    '''Linear Units.'''
    Meter = 1
    ClarkesLink = 0.201166195
    GoldCoastFoot = 0.30479971
    USSurveyFoot= 0.30480061
    Foot = 0.3048
    ClarkesFoot = 0.304797265
    Link = 0.201168
    BritishChain = 20.116756
    ClarkesYard = 0.914391796
    Kilometer = 1000
    IndianYard = 0.914398531
    BritishChain = 20.11678249
    BritishYard = 0.914398415
    GermanLegalMeter = 1.000013597
    BritishChain = 20.11676512
    BritishFoot = 0.304799472

@_InitCONTClass
class PRIMEMs:
    '''The difference between the zero meridian and the Greenwich meridian.'''
    Athens = 23.7163375
    Bern = 7.439583333
    Bogota = -74.08091667
    Brussels = 4.367975
    Ferro = -17.66666667
    Greenwich = 0
    Jakarta = 106.8077194
    Lisbon = -9.131906111
    Madrid = -3.687938889
    Oslo = 10.72291667
    Paris = 2.337229167
    # ParisRGS = 2.337208333
    # ReferenceMeridian = 0
    Rome = 12.45233333
    Stockholm = 18.05827778
    Luoyang = 112.5522641
    
@_InitCONTClass  
class Ellips:
    '''Default ellipsoid.'''

    Bessel1841 = {'SemiMajor': 6377397.155, 'InvFlattening': 299.1528128}
    GRS1967Modified = {'SemiMajor': 6378160.0, 'InvFlattening': 298.25}
    GRS1980 = {'SemiMajor': 6378137.0, 'InvFlattening': 298.257222101}
    AverageTerrestrialSystem1977 = {'SemiMajor': 6378135.0, 'InvFlattening': 298.257}
    International1924 = {'SemiMajor': 6378388.0, 'InvFlattening': 297.0}
    Clarke1866 = {'SemiMajor': 6378206.4, 'InvFlattening': 294.9786982}
    WGS84 = {'SemiMajor': 6378137.0, 'InvFlattening': 298.257223563}
    Everest1830_1973A = {'SemiMajor': 6377276.345, 'InvFlattening': 300.8017}
    Clarke1880RGS = {'SemiMajor': 6378249.145, 'InvFlattening': 293.465}
    Everest1830_1962D = {'SemiMajor': 6377301.243, 'InvFlattening': 300.8017255}
    Everest1830_1975D = {'SemiMajor': 6377299.151, 'InvFlattening': 300.8017255}
    Krassowsky1940 = {'SemiMajor': 6378245.0, 'InvFlattening': 298.3}
    Clarke1880ING = {'SemiMajor': 6378249.2, 'InvFlattening': 293.4660213}
    Clarke1858 = {'SemiMajor': 6378293.645, 'InvFlattening': 294.2606764}
    WarOffice = {'SemiMajor': 6378300.0, 'InvFlattening': 296.0}
    Airy1830 = {'SemiMajor': 6377563.396, 'InvFlattening': 299.3249646}
    AustralianNationalSpheroid = {'SemiMajor': 6378160.0, 'InvFlattening': 298.25}
    Clarke1880ARC = {'SemiMajor': 6378249.145, 'InvFlattening': 293.4663077}
    Helmert1906 = {'SemiMajor': 6378200.0, 'InvFlattening': 298.3}
    GRS1967 = {'SemiMajor': 6378160.0, 'InvFlattening': 298.2471674}
    IndonesianNationalSpheroid = {'SemiMajor': 6378160.0, 'InvFlattening': 298.247}
    Clarke1880Benoit = {'SemiMajor': 6378249.145, 'InvFlattening': 293.4663077}
    Everest1830Definition = {'SemiMajor': 6377299.366, 'InvFlattening': 300.8017255}
    Everest1830Modified = {'SemiMajor': 6377304.063, 'InvFlattening': 300.8017}
    BesselModified = {'SemiMajor': 6377492.018, 'InvFlattening': 299.1528128}
    NWL9D = {'SemiMajor': 6378145.0, 'InvFlattening': 298.25}
    Clarke1880INTFoot = {'SemiMajor': 6378300.789, 'InvFlattening': 293.4663155}
    BesselNamibia = {'SemiMajor': 6377483.865, 'InvFlattening': 299.1528128}
    Everest1830_1967D = {'SemiMajor': 6377298.556, 'InvFlattening': 300.8017}
    AiryModified1849 = {'SemiMajor': 6377340.189, 'InvFlattening': 299.3249646}
    WGS72 = {'SemiMajor': 6378135.0, 'InvFlattening': 298.26}
    CGCS2000 = {'SemiMajor': 6378137.0, 'InvFlattening': 298.257222101}
    IAG1975 = {'SemiMajor': 6378140.0, 'InvFlattening': 298.257}
    Danish1876 = {'SemiMajor': 6377019.27, 'InvFlattening': 300.0}
    Clarke1880 = {'SemiMajor': 6378306.37, 'InvFlattening': 293.4663077}
    Hough1960 = {'SemiMajor': 6378270.0, 'InvFlattening': 297.0}
    PZ90 = {'SemiMajor': 6378136.0, 'InvFlattening': 298.2578393}
    Everest1830_RSO1969 = {'SemiMajor': 6377295.664, 'InvFlattening': 300.8017}
    Plessis1817 = {'SemiMajor': 6376523.0, 'InvFlattening': 308.64}
    Struve1860 = {'SemiMajor': 6378298.3, 'InvFlattening': 294.73}
    GSK2011 = {'SemiMajor': 6378136.5, 'InvFlattening': 298.2564151}

