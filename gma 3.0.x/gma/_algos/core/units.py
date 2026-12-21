# -*- coding: utf-8 -*-
from .gdata import GMADataType
from .tools import init_data
from .error import ParameterError

# 角度单位：每单位弧度（°）
@init_data
class Angle:
    radian = GMADataType("radian", 0, default = 1.0)
    degree = GMADataType("degree", 1, default = 0.017453292519943295)
    arcmin = GMADataType("arcmin", 2, default = 0.0002908882086657216)
    arcsec = GMADataType("arcsec", 3, default = 4.84813681109536e-06)

# 长度单位：每单位米（m）数
@init_data
class Length:
    meter = m = GMADataType("meter", 0, default = 1.0)
    decimeter = dm = GMADataType("decimeter", 1, default = 0.1)
    centimeter = cm = GMADataType("centimeter", 2, default = 0.01)
    millimeter = mm = GMADataType("millimeter", 3, default = 0.001)
    micron = GMADataType("micron", 4, default = 1e-06)
    picometer = GMADataType("picometer", 5, default = 1e-12)
    fermi = GMADataType("fermi", 6, default = 1e-15)
    kilometer = km = GMADataType("kilometer", 7, default = 1000.0)
    inch = GMADataType("inch", 8, default = 0.0254)
    foot = GMADataType("foot", 9, default = 0.30479999999999996)
    yard = GMADataType("yard", 10, default = 0.9143999999999999)
    mile = GMADataType("mile", 11, default = 1609.3439999999998)
    mil = GMADataType("mil", 12, default = 2.5399999999999997e-05)
    point = GMADataType("point", 13, default = 0.00035277777777777776)
    survey_foot = GMADataType("survey foot", 14, default = 0.3048006096012192)
    survey_mile = GMADataType("survey mile", 15, default = 1609.3472186944373)
    nautical_mile = GMADataType("nautical mile", 16, default = 1852.0)
    angstrom = GMADataType("angstrom", 17, default = 1e-10)
    astronomicalU_unit = GMADataType("astronomical unit", 18, default = 149597870691.0)
    light_year = GMADataType("light year", 19, default = 9460730472580800.0)
    parsec = GMADataType("parsec", 20, default = 3.0856775813057292e+16)

# 面积单位：每单位平方米（m**2）数
@init_data
class Area:
    square_meter = m2 = GMADataType("square meter", 0, default = 1.0)
    square_millimeter = GMADataType("square millimeter", 1, default = 1e-06)
    square_centimeter = GMADataType("square centimeter", 2, default = 0.0001)
    square_decimeter = GMADataType("square decimeter", 3, default = 0.01)
    square_kilometer = km2 = GMADataType("square kilometer", 4, default = 1000000.0)
    hectare = ha = GMADataType("hectare", 5, default = 10000.0)
    acre = GMADataType("acre", 6, default = 4046.8564223999992)
    mu = GMADataType("mu", 7, default = 666.6666667)

def get_unit(unit, utype = "Area"):

    if isinstance(unit, str):
        name = unit.lower().replace(' ', '_')
        try:
            value = eval(f'{utype}.{name}.default')
            return value
        except:
            raise ParameterError(f'Unknown unit: {utype}.{name}!') from None

    raise ParameterError(f'Unknown unit: {unit}.')

