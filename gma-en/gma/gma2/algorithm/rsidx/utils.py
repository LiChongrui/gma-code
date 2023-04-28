# -*- coding: utf-8 -*-

from ..core.arrpro import ToNumArraysWithSameShape

class RSVIPreparation:
    
    def __init__(self, *args):
        '''初始化数据'''
       
        self.Data = ToNumArraysWithSameShape(*args)


