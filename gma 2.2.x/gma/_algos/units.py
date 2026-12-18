# -*- coding: utf-8 -*-
from .core.gdata import GMADataType, const
from .core.error import GMAError

# 角度单位：每单位弧度（°）
@const
class Angle:
    Radian = GMADataType("radian", 0, default = 1.0)
    Degree = GMADataType("degree", 1, default = 0.017453292519943295)
    Arcmin = GMADataType("arcmin", 2, default = 0.0002908882086657216)
    Arcsec = GMADataType("arcsec", 3, default = 4.84813681109536e-06)

# 长度单位：每单位米（m）数
@const
class Length:
    Meter = GMADataType("meter", 0, default = 1.0)
    Decimeter = GMADataType("decimeter", 1, default = 0.1)
    Centimeter = GMADataType("centimeter", 2, default = 0.01)
    Millimeter = GMADataType("millimeter", 3, default = 0.001)
    Micron = GMADataType("micron", 4, default = 1e-06)
    Picometer = GMADataType("picometer", 5, default = 1e-12)
    Fermi = GMADataType("fermi", 6, default = 1e-15)
    Kilometer = GMADataType("kilometer", 7, default = 1000.0)
    Inch = GMADataType("inch", 8, default = 0.0254)
    Foot = GMADataType("foot", 9, default = 0.30479999999999996)
    Yard = GMADataType("yard", 10, default = 0.9143999999999999)
    Mile = GMADataType("mile", 11, default = 1609.3439999999998)
    Mil = GMADataType("mil", 12, default = 2.5399999999999997e-05)
    Point = GMADataType("point", 13, default = 0.00035277777777777776)
    SurveyFoot = GMADataType("survey foot", 14, default = 0.3048006096012192)
    SurveyMile = GMADataType("survey mile", 15, default = 1609.3472186944373)
    NauticalMile = GMADataType("nautical mile", 16, default = 1852.0)
    Angstrom = GMADataType("angstrom", 17, default = 1e-10)
    AstronomicalUnit = GMADataType("astronomical unit", 18, default = 149597870691.0)
    LightYear = GMADataType("light year", 19, default = 9460730472580800.0)
    Parsec = GMADataType("parsec", 20, default = 3.0856775813057292e+16)

# 面积单位：每单位平方米（m**2）数
@const
class Area:
    SquareMeter = GMADataType("square meter", 0, default = 1.0)
    SquareMillimeter = GMADataType("square millimeter", 1, default = 1e-06)
    SquareCentimeter = GMADataType("square centimeter", 2, default = 0.0001)
    SquareDecimeter = GMADataType("square decimeter", 3, default = 0.01)
    SquareKilometer = GMADataType("square kilometer", 4, default = 1000000.0)
    Hectare = GMADataType("hectare", 5, default = 10000.0)
    Acre = GMADataType("acre", 6, default = 4046.8564223999992)
    Mu = GMADataType("mu", 7, default = 666.6666667)

def get_unit(unit, utype = "Area"):

    if isinstance(unit, str):
        name = "".join([ki.capitalize() for ki in unit.split(" ")])
        try:
            value = eval(f'{utype}.{name}.default')
            return value
        except:
            raise GMAError(f'Unknown unit: {utype}.{name}!') from None

    raise GMAError(f'Unknown unit: {unit}.')



