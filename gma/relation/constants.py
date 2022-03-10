# -*- coding: utf-8 -*-
"""
常量
"""

# 数学常量
Mathematical = {
    'pi': 3.141592653589793, 
    'golden': 1.618033988749895,   # 黄金分割
    'e': 2.718281828459045
    }

# 国际单位制词头
SIPrefixes = {
    'yotta': 1e24,
    'zetta': 1e21,
    'exa': 1e18,
    'peta': 1e15,
    'tera': 1e12,
    'giga': 1e9,
    'mega': 1e6,
    'kilo': 1e3,
    'hecto': 1e2,
    'deka': 1e1,
    'deci': 1e-1,
    'centi': 1e-2,
    'milli': 1e-3,
    'micro': 1e-6,
    'nano': 1e-9,
    'pico': 1e-12,
    'femto': 1e-15,
    'atto': 1e-18,
    'zepto': 1e-21
    }

# 二进制单位：每单位比特（B）数
Binary = {
    'B': 2**0,
    'KB': 2**10,
    'MB': 2**20,
    'GB': 2**30,
    'TB': 2**40,
    'PB': 2**50,
    'EB': 2**60,
    'ZB': 2**70,
    'YB': 2**80,   
    }

# 物理常量(2018修订)
Physical = {
    # 物理量: [值，误差，单位，长名称]
    'c': [299792458, 0, 'm s^-1', 'Vacuum Speed Of Light'], # 真空光速
    'mu_0': [1.25663706212e-6, 0.00000000019e-6, 'N A^-2', 'Vacuum Magnetic Permeability'], # 真空磁导率
    'ε0': [8.8541878128e-12, 0.0000000013e-12,'F m^-1','Vacuum Electric Permittivity'], # 真空介电常数
    'h': [6.62607015e-34, 0, 'J Hz^-1', 'Planck Constant'], # 普朗克常数
    'hbar': [1.0545718176461565e-34, 0, '-', 'Reduced Planck Constant'], # 约化普朗克常数
    'G': [6.67430e-11, 0.00015e-11, 'm^3 kg^-1 s^-2', 'Gravitational Constant'], # 万有引力常量
    'g': [9.80665, 0, 'm s^-2', 'Acceleration Of Gravity'], # 标准重力加速度
    'e': [1.602176634e-19, 0, 'C', 'Elementary Charge'], # 基本电荷
    'R': [8.314462618, 0, 'J mol^-1 K^-1', 'Molar Gas Constant'], # 摩尔气体常数
    'α':[7.2973525693e-3, 0.0000000011e-3, '-', 'Fine Structure Constant'], # 精细结构常数
    'N_A': [6.02214076e23, 0, 'mol^-1', 'Avogadro Constant'], # 阿伏伽德罗常数
    'k': [1.380649e-23, 0, 'J K^-1', 'Boltzmann Constant'], # 玻尔兹曼常数
    'σ': [5.670374419e-8, 0, 'W m^-2 K^-4' 'Stefan Boltzmann Constant'], # 斯蒂芬-玻尔兹曼常数
    'b': [2.897771955e-3, 0, 'm K', 'Wien Wavelength Displacement Law Constant'], # 维恩波长位移定律常数
    'Ry': [10973731.568160, 0.000021, 'm^-1', 'Rydberg Constant'] # 里德堡常数
    }

# 质量单位：每单位千克（kg）数
Mass = {
    'kilogram': 1, # kg 千克
    'gram': 0.001, # g 克
    'milligram': 1e-6, # mg 毫克
    'microgram': 1e-9, # μg 微克
    'ton': 1000.0, # t 吨
    'kintal': 100, # g 公担
    'pound': 0.45359236999999997, # lb 磅，英国常衡磅
    'ounce': 0.028349523124999998, # oz 盎司
    'carat': 0.0002, # ct 克拉
    'grain': 0.0000648, # gr 格令
    'long ton': 1016.0469088, # lt 长吨
    'short ton': 907.1847399999999, # Short Ton 短吨
    'stone': 6.3502931799999995, # stone 英石
    'troy ounce': 0.031103476799999998, # toz 金衡盎司
    'troy pound': 0.37324172159999996, # tp 金衡制磅
    'electron': 9.1093837015e-31, # m_e 电子质量，±0.0000000028e-31
    'proton': 1.67262192369e-27, # m_p 质子质量，±0.00000000051e-27
    'neutron': 1.67492749804e-27, # m_n 中子质量，±0.00000000095e-27
    'atomic': 1.66053906660e-27, # m_a 原子质量，±0.00000000050e-27 
    }

# 角度单位：每单位弧度（°）
Angle = {
    'radian': 1.0, 
    'degree': 0.017453292519943295,
    'arcmin': 0.0002908882086657216,
    'arcsec': 4.84813681109536e-06   
    }

# 时间单位：每单位秒（s）数
Time = {
    'second': 1.0,
    'minute': 60.0,
    'hour': 3600.0,
    'day': 86400.0,
    'week': 604800.0,
    'year': 31536000.0,
    'Julian year': 31557600.0 
    }

# 长度单位：每单位米（m）数
Length = {
    'meter': 1.0,
    'decimeter': 0.1,
    'centimeter': 0.01,
    'millimeter': 0.001,
    'micron': 1e-6, # 微米
    'picometer': 1e-12, # 皮米
    'fermi': 1e-15, # 费米
    'kilometer': 1000.0,
    'inch': 0.0254,# 英寸
    'foot': 0.30479999999999996, # 英尺
    'yard': 0.9143999999999999, # 码
    'mile': 1609.3439999999998, # 英里
    'mil': 2.5399999999999997e-05, # 密尔
    'point': 0.00035277777777777776, # pt 字体大小单位
    'survey foot': 0.3048006096012192, # 测量英尺
    'survey mile': 1609.3472186944373, # 测量英里
    'nautical mile': 1852.0, # 海里
    'angstrom': 1e-10, # 埃
    'astronomical unit': 149597870691.0, # 天文单位
    'light year': 9460730472580800.0, # 光年
    'parsec': 3.0856775813057292e+16, # 秒差距   
    }

# 压强单位：每单位帕斯卡（Pa）数
Pressure = {
    'pascal': 1.0,
    'hectopascal': 100.0,
    'kilopascal': 1000.0,
    'megapascal': 1000000.0, # 兆帕
    'atmosphere': 101325.0, # 标准大气压
    'bar': 100000.0, # 巴
    'mmHg': 133.32236842105263, # 毫米汞柱
    'psi': 6894.757293168361 # 磅力/平方英寸
    }

# 面积单位：每单位平方米（m**2）数
Area = {
    'square meter': 1.0,
    'square millimeter': 1e-6,
    'square centimeter': 0.0001,
    'square decimeter': 0.01,
    'square kilometers': 1000000.0, 
    'hectare': 1e4, # 公顷
    'acre': 4046.8564223999992, # 英亩
    'mu': 666.6666667, # 亩
    }

# 体积单位：每单位立方米（m**3）数
Volume = {
    'cubic meter': 1.0, # 立方米
    'cubic kilometer': 1000000000, # 立方千米
    'cubic decimeter': 0.001, # 立方分米
    'cubic centimeter': 1e-6, # 立方毫米
    'cubic millimeter': 1e-9, # 立方毫米
    'liter': 0.001, # 升
    'milliliter': 1e-6, # 毫升
    'gallon': 0.0037854117839999997, # 加仑
    'fluid ounce': 2.9573529562499998e-05, # 液量盎司
    'barrel': 0.15898729492799998,  # （原油）桶
    'gallon imp': 0.00454609,  # 英制加仑
    'fluid ounce imp': 2.84130625e-05 # 英制液量盎司
    }

# 速度单位：每单位等于多少米每秒（m/s）
Speed = {
    'mps': 1.0,  # 米每秒
    'kmh': 0.2777777777777778,  # 千米每小时
    'mph': 0.44703999999999994,  # 英里每小时
    'sound': 340.5,  # 音速
    'knot': 0.5144444444444445 # 节
   }

# 温度单位：每单位开尔文（K）数
Temperature = {
    'Kelvin': 1.0, # 单位开始度
    'Kelvin per degree Celsius': 1.0, # 单位摄氏度
    'Kelvin per degree Fahrenheit':  0.5555555555555556, # 单位华氏度
    'zero Celsius': 273.15, # 0 摄氏度
    'zero Fahrenheit': 255.3722222, # 0 华氏度
    }

# 能量单位：每单位焦耳（J）数
Energy = {
    'Joule': 1.0, # 焦耳
    'electron Volt': 1.602176634e-19, # 电子伏特
    'calorie': 4.184, # 卡路里
    'calorie IT': 4.1868, # 国际蒸汽表卡
    'erg': 1e-7, # 尔格
    'ton TNT': 4184000000.0, # 吨 TNT
    'btu th': 1054.3502644888888, # 英热单位
    'kilowatt hours': 3600000.0, # 千瓦时
    'watt hour': 3600.0 # 瓦时
    }

# 功率单位：每单位瓦特（W）数
Power = {
    'watt': 1.0, # 瓦特
    'horsepower': 745.6998715822701, # 马力
    'kilowatt': 1000.0, # 千瓦
    }

# 力单位：每单位牛顿（N）数
Force = {
    'Newton': 1.0, # 牛顿
    'dyn': 1e-5, # 达因
    'pound force': 4.4482216152605, # 磅力
    'kilogram force': 9.80665 # 千克力
    }
