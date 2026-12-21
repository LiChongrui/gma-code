# -*- coding: utf-8 -*-

'''geo 的数据模型常量：边界内缩量、默认世界范围、行星平均半径、随机名用字符集。'''

## 边界内缩量：经纬各让出一点，避免落在 180 / -90 这类退化边上
UNIT_DEG_X = 0.01
UNIT_DEG_Y = 0.2

## 默认世界边界（WGS 84，按上面的内缩量扣掉）
DEFAULT_BOU_MIN_X = -180 + UNIT_DEG_X
DEFAULT_BOU_MIN_Y = -90 + UNIT_DEG_Y
DEFAULT_BOU_MAX_X = 180 - UNIT_DEG_X
DEFAULT_BOU_MAX_Y = 90 - UNIT_DEG_Y

## 行星平均半径（米），键为 gma 认可的行星名
PLANETS_RADIUS = {"Sun": 696342000,
                  "Mercury": 2439700,
                  "Venus": 6051800,
                  "Earth": 6371000,
                  "Mars": 3389500,
                  "Jupiter": 69911000,
                  "Saturn": 58232000,
                  "Uranus": 25362000,
                  "Neptune": 24622000
                }

## 临时文件名用的字符集
CHARACTERS = list('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ')
