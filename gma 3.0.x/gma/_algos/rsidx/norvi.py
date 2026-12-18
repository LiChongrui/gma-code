# -*- coding: utf-8 -*-
"""
标准的指数运算相关算法。
"""
from . import np, error, VIDataPreparation

class SimpleVI(VIDataPreparation):
    '''简单植被指数！'''
    def __init__(self, *args): 
        if len(args) != 2:
            raise error.RSVIError(f'Require 3 elements of data! Number of inputs: {len(args)}!')
        super().__init__(*args)

    def normalized(self):
        data0, data1 = self._datas
        res = (data1 - data0) / (data1 + data0)
        return res

    # def NDVI(self):
    #     '''【NDWI】。计算归一化水指数。(nir - red) / (nir + red)'''
    #     red, nir = self._datas
    #     res = (nir - red) / (nir + red)
    #     return res
    
    # def NDBI(self):
    #     '''【NDBI】。计算归一化建筑指数。(swir - nir) / (swir + nir)'''
    #     nir, swir = self._datas
    #     res = (swir - nir) / (swir + nir)
    #     return res
    
    # def NDWI(self):
    #     '''【NDWI】。计算归一化水指数。(green - nir) / (green + nir)'''
    #     green, nir = self._datas
    #     res = (green - nir) / (green + nir)
    #     return res
    
    ## 新指数
    def SAVI(self, l = 0.5):
        '''【SAVI】。土壤调整植被指数。(nir - red) / (nir + red + L)'''
        red, nir = self._datas
        res = (nir - red) / (nir + red + l)
        return res
    
    def GI(self):
        '''【GI】。绿度指数。green / red'''
        green, red = self._datas
        res = green / red
        return res  

    def NDSI(self):
        '''【NDSI】。归一化差异雪指数。(green - swir) / (green + swir)'''
        green, swir = self._datas
        res = (green - swir) / (green + swir)
        return res  
    
    def BI(self):
        '''【BI】。裸土指数。(swir - nir) / (swir - nir) '''
        nir, swir = self._datas
        res = (swir - nir) / (swir - nir) 
        return res
    



# 叶绿素指数（CI）
def ci(red_edge1_band, red_band):
    denominator = red_edge1_band + red_band
    ci = np.where(denominator != 0, (red_edge1_band - red_band) / denominator, -9999)
    return ci

# 叶绿素吸收指数（CAI）
def cai(red_edge1_band, red_band):
    denominator = red_edge1_band + red_band
    cai = np.where(denominator != 0, (red_edge1_band - red_band) / denominator, -9999)
    return cai

# 叶绿素反射指数（CRI）
def cri(red_edge1_band, red_band):
    denominator = red_edge1_band - red_band
    cri = np.where(denominator != 0, (red_edge1_band + red_band) / denominator, -9999)
    return cri


# 归一化差异水体指数 (MNDWI)
def mndwi(green_band, swir1_band):
    denominator = green_band + swir1_band
    mndwi = np.where(denominator != 0, (green_band - swir1_band) / denominator, -9999)
    return mndwi

# 植被水分指数 (VSWI)
def vswi(nir_band, swir1_band):
    denominator = nir_band + swir1_band
    vswi = np.where(denominator != 0, (nir_band - swir1_band) / denominator, -9999)
    return vswi

# 增强植被指数 (EVI2)
def evi2(nir_band, red_band):
    denominator = (nir_band + 2.4 * red_band + 1)
    evi2 = np.where(denominator != 0, 2.5 * ((nir_band - red_band) / denominator), -9999)
    return evi2

# 波段比值指数 (BRI)
def bri(red_band, nir_band):
    bri = red_band / nir_band
    return bri

# 土壤湿度指数 (SI)
def si(nir_band, swir1_band):
    denominator = nir_band + swir1_band
    si = np.where(denominator != 0, (nir_band - swir1_band) / denominator, -9999)
    return si

# 植被活力指数 (VI)
def vi(red_band, nir_band):
    denominator = red_band + nir_band
    vi = np.where(denominator != 0, (nir_band - red_band) / denominator, -9999)
    return vi

# 叶绿素指数 (CI_green)
def ci_green(green_band, red_band):
    denominator = green_band + red_band
    ci_green = np.where(denominator != 0, (green_band - red_band) / denominator, -9999)
    return ci_green

# 叶绿素指数 (CI_red_edge)
def ci_red_edge(red_edge_band, red_band):
    denominator = red_edge_band + red_band
    ci_red_edge = np.where(denominator != 0, (red_edge_band - red_band) / denominator, -9999)
    return ci_red_edge


# 计算可燃物指数（CMI）
def cmi(ndvi, ndmi):
    cmi = ndvi - ndmi
    return cmi
    

class MultiPARVI(VIDataPreparation):
    '''多输入数据的植被指数！'''
    def __init__(self, *args): 
        
        if len(args) != 3:
            raise error.RSVIError(f'Require 3 elements of data! Number of inputs: {len(args)}!')
        super().__init__(*args)
        
    def EVI(self):
        '''【EVI】。计算增强植被指数。'''
        blue, red, nir = self._datas
        res = 2.5 * (nir - red) / (nir + 6 * red - 7.5 * blue + 1)
        return res


def EVI(blue, red, nir):
    '''
    Calculate the Enhanced Vegetation Index.
    
    Parameters
    ----------
    blue: array.
        Blu-ray band data.
    
    red: array.
        red-infrared band data.
    
    nir: array.
        Near-infrared band data.
    
    Returns
    ----------
    Type: array.
    
    '''
    return MultiPARVI(blue, red, nir).EVI()

def NDBI(nir, swir):
    '''
    Calculate the Normalized Differnce Building Index.

    Parameters
    ----------
    nir: array.
        Near-infrared band data.

    swir: array. 
        Short-wave red band data.

    Returns
    ----------
    Type: array.
    
    '''
    return SimpleVI(nir, swir).normalized()

def NDVI(red, nir):
    '''
    Calculate the Normalized Differnce Vegetation Index.

    Parameters
    ----------
    red: array.
        Red-infrared band data.
    
    nir: array.
        Near-infrared band data.
    
    Returns
    ----------
    Type: array.

    '''

    return SimpleVI(red, nir).normalized()

def NDWI(green, nir):
    '''
    Calculate the Normalized Difference Water Index.

    Parameters
    ----------
    green: array.
        Green light band data.
    
    nir: array.
        Near-infrared band data.

    Returns
    ----------
    Type: array.

    '''
    return SimpleVI(nir, green).normalized()