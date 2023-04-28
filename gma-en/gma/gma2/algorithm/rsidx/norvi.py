# -*- coding: utf-8 -*-
"""
标准的指数运算相关算法。
"""

from ..core.iplib import np
from .utils import RSVIPreparation

class SimpleVI(RSVIPreparation):
    '''简单植被指数！'''
    def __init__(self, *args): 
        if len(args) != 2:
            raise ValueError(f'Require 3 elements of data! Number of inputs: {len(args)}!')
        super().__init__(*args)

    def NDVI(self):
        '''【NDWI】。计算归一化水指数。(Nir - Red) / (Nir + Red)'''
        Red, Nir = self.Data
        NDVI = (Nir - Red) / (Nir + Red)
        return NDVI
    
    def NDBI(self):
        '''【NDBI】。计算归一化建筑指数。(Swir - Nir) / (Swir + Nir)'''
        Nir, Swir = self.Data
        NDBI = (Swir - Nir) / (Swir + Nir)
        return NDBI
    
    def NDWI(self):
        '''【NDWI】。计算归一化水指数。(Green - Nir) / (Green + Nir)'''
        Green, Nir = self.Data
        NDWI = (Green - Nir) / (Green + Nir)
        return NDWI
    
    ## 新指数
    def SAVI(self, L = 0.5):
        '''【SAVI】。土壤调整植被指数。(Nir - Red) / (Nir + Red + L)'''
        Red, Nir = self.Data
        SAVI = (Nir - Red) / (Nir + Red + L)
        return SAVI
    
    def GI(self):
        '''【GI】。绿度指数。Green / Red'''
        Green, Red = self.Data
        GI = Green / Red
        return GI    

    def NDSI(self):
        '''【NDSI】。归一化差异雪指数。(Green - Swir) / (Green + Swir)'''
        Green, Swir = self.Data
        NDSI = (Green - Swir) / (Green + Swir)
        return NDSI   
    
    def BI(self):
        '''【BI】。裸土指数。(Swir - Nir) / (Swir - Nir) '''
        Nir, Swir = self.Data
        BI = (Swir - Nir) / (Swir - Nir) 
        return BI  


# 叶绿素指数（CI）
def calculate_ci(red_edge1_band, red_band):
    denominator = red_edge1_band + red_band
    ci = np.where(denominator != 0, (red_edge1_band - red_band) / denominator, -9999)
    return ci

# 叶绿素吸收指数（CAI）
def calculate_cai(red_edge1_band, red_band):
    denominator = red_edge1_band + red_band
    cai = np.where(denominator != 0, (red_edge1_band - red_band) / denominator, -9999)
    return cai

# 叶绿素反射指数（CRI）
def calculate_cri(red_edge1_band, red_band):
    denominator = red_edge1_band - red_band
    cri = np.where(denominator != 0, (red_edge1_band + red_band) / denominator, -9999)
    return cri


# 归一化差异水体指数 (MNDWI)
def calculate_mndwi(green_band, swir1_band):
    denominator = green_band + swir1_band
    mndwi = np.where(denominator != 0, (green_band - swir1_band) / denominator, -9999)
    return mndwi

# 植被水分指数 (VSWI)
def calculate_vswi(nir_band, swir1_band):
    denominator = nir_band + swir1_band
    vswi = np.where(denominator != 0, (nir_band - swir1_band) / denominator, -9999)
    return vswi

# 增强植被指数 (EVI2)
def calculate_evi2(nir_band, red_band):
    denominator = (nir_band + 2.4 * red_band + 1)
    evi2 = np.where(denominator != 0, 2.5 * ((nir_band - red_band) / denominator), -9999)
    return evi2

# 波段比值指数 (BRI)
def calculate_bri(red_band, nir_band):
    bri = red_band / nir_band
    return bri

# 土壤湿度指数 (SI)
def calculate_si(nir_band, swir1_band):
    denominator = nir_band + swir1_band
    si = np.where(denominator != 0, (nir_band - swir1_band) / denominator, -9999)
    return si

# 植被活力指数 (VI)
def calculate_vi(red_band, nir_band):
    denominator = red_band + nir_band
    vi = np.where(denominator != 0, (nir_band - red_band) / denominator, -9999)
    return vi

# 叶绿素指数 (CI_green)
def calculate_ci_green(green_band, red_band):
    denominator = green_band + red_band
    ci_green = np.where(denominator != 0, (green_band - red_band) / denominator, -9999)
    return ci_green

# 叶绿素指数 (CI_red_edge)
def calculate_ci_red_edge(red_edge_band, red_band):
    denominator = red_edge_band + red_band
    ci_red_edge = np.where(denominator != 0, (red_edge_band - red_band) / denominator, -9999)
    return ci_red_edge


# 计算可燃物指数（CMI）
def calculate_cmi(ndvi, ndmi):
    cmi = ndvi - ndmi
    return cmi
    

class MultiPARVI(RSVIPreparation):
    '''多输入数据的植被指数！'''
    def __init__(self, *args): 
        
        if len(args) != 3:
            raise ValueError(f'Require 3 elements of data! Number of inputs: {len(args)}!')
        super().__init__(*args)
        
    def EVI(self):
        '''【EVI】。计算增强植被指数。'''
        Blue, Red, Nir = self.Data
        EVI = 2.5 * (Nir - Red) / (Nir + 6 * Red - 7.5 * Blue + 1)
        return EVI

