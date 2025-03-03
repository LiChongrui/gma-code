# -*- coding: utf-8 -*-

from . import vrt
from .base import (error)

class NormalizeSQL:
    
    def __init__(self, *GMALayers, SQLGeomFun = None, SQLGeomFunPars = None,
                 KeepFieldsLayerID = []):

        self.GMALayers = GMALayers

        self.SQLGeomFun = SQLGeomFun
        if self.SQLGeomFun: # 如果定义了 SQLite 方法，则必须具有几何列
            for ly in GMALayers:
                if not ly._geom_col:
                    raise error.GeomError()

        self.pars = self.get_pars(SQLGeomFunPars)
        
        self._sql_items_(KeepFieldsLayerID)
         
    def _sql_items_(self, KeepFieldsLayerID = []):
        
        geom_cols, layer_names, fields = [], [], []
        
        if isinstance(KeepFieldsLayerID, int):
            KeepFieldsLayerID = [KeepFieldsLayerID]
        
        self.vrt_ds = vrt.VRTDataSource()
        for i, ly in enumerate(self.GMALayers, 1):
            
            self.vrt_ds.add_layer(ly, NewName = f'layer{i}')
            geom_cols.append(f'a{i}.{ly._geom_col}')
            layer_names.append( f'"layer{i}" AS a{i}')    
            if (i - 1) in KeepFieldsLayerID:
                # fields.append(f'a{i}.*') # 避免使用 *
                sqlAiFields = ', '.join([f'a{i}.{n}' for n in ly.FieldNames])
                fields.append(sqlAiFields)
       
        ### 原始几何列，输出几何列，图层类，原始 ID 列
        self.out_geom_name = self.GMALayers[0]._geom_col
        self.geom_col = ', '.join(geom_cols)
        self.layers = ', '.join(layer_names)
        
        ### SQL 字段、几何、输出几何名
        self.fields = ", %s" * len(fields) % tuple(fields)
        if self.SQLGeomFun is None:
            self.fields = self.fields[1:]

        if self.SQLGeomFun is None:
            self.geom = ''
        else:
            self.geom = f'{self.SQLGeomFun}({self.geom_col}{self.pars})'
                
        if self.fields and self.geom:
            self.out_geom_col = f'AS {self.out_geom_name}'
        else:
            self.out_geom_col = ''
            
        ### SQL 条件
        self.where = ''
            
    def get_pars(self, pars):
        if isinstance(pars, (int, float)):
            pars_str = f',{pars}'
        elif isinstance(pars, str):
            pars_str = f',"{pars}"'
        elif pars is None:
            pars_str = ''
        else:
            pars_str = ''
            for p in pars:
                pars_str += (f',"{p}"' if isinstance(p, str) else f',{p}')
        return pars_str
    
    def set_geom_fun(self, SQLFun, *args):
        pars = self.get_pars(args)
        if self.geom == '':
            self.geom = self.geom_col

        self.geom = f'{SQLFun}({self.geom}{pars})'
        self.out_geom_col = f'AS {self.out_geom_name}'
        
    def set_where_fun(self, SLQWhereFun = None, SLQWhereFunPars = None, Const = ''):
        if SLQWhereFun is not None:
            where_pars = self.get_pars(SLQWhereFunPars)
            self.where = f'WHERE\n    {SLQWhereFun}({self.geom_col}{where_pars}) {Const}'    
            
    def set_where(self, where):
        self.where = f'WHERE\n    {where}'    

    def build_sql(self):
        
        SQLStatement = ('SELECT\n'   
                        f'    {self.geom} {self.out_geom_col}{self.fields}\n'
                        'FROM\n'
                        f'    {self.layers}\n'
                        f'{self.where}'
                        )
        return SQLStatement

    def Execute(self, tranOpts = {}, **kwargs):

        SQLStatement = self.build_sql()
        vrt_file = self.vrt_ds.to_file()
          
        NewLayer = vrt.execute_sql(vrt_file, SQLStatement,
                                   tranOpts = tranOpts,
                                   **kwargs)
        return NewLayer
        
    def __str__(self):
        return self.build_sql()
    
    def __repr__(self):
        return self.__str__()

class SimpleSQL(NormalizeSQL):
    
    def __init__(self, GMALayer, SQLGeomFun = None, SQLGeomFunPars = None, 
                 KeepFields = True, GroupBy = None):

        self.GMALayer = GMALayer
        
        self.SQLGeomFun = SQLGeomFun
        
        if self.SQLGeomFun: # 如果定义了 SQLite 方法，则必须具有几何列
            if not self.GMALayer._geom_col:
                raise error.GeomError()

        self.pars = self.get_pars(SQLGeomFunPars)
        
        self._sql_items_(KeepFields, GroupBy) 
        
    def _sql_items_(self, KeepFields = True, GroupBy = None):
        
        ### 原始几何列，输出几何列，图层类，原始 ID 列
        self.geom_col = self.out_geom_name = self.GMALayer._geom_col
        self.fid = self.GMALayer._fid_col
        
        self.layer = f'"{self.GMALayer.Name}"'
        self.vrt_ds = vrt.VRTDataSource()
        
        ### SQL 字段
        if KeepFields is True:
            self.fields = self.GMALayer._sql_field_col
            if self.fields:
                self.fields = f',{self.fields}'
        elif isinstance(KeepFields, (list, tuple)):
            self.fields = ',' + ','.join(KeepFields)
        else:
            self.fields = ''
            
        ### SQL 几何，输出几何名
        if self.SQLGeomFun is None:
            self.fields = self.fields[1:]
            self.geom = ''
            self.out_geom_col = ''
        else:
            self.geom = f'{self.SQLGeomFun}({self.geom_col}{self.pars})'
            self.out_geom_col = f'AS {self.out_geom_name}'
            
        ### SQL 条件  
        self.where = ''
        
        ### SQL 分组
        if GroupBy:
            self.group_by = f'GROUP BY\n    {self.get_pars(GroupBy)[1:]}'
        else:
            self.group_by = ''
            
    def build_sql(self):
        
        SQLStatement = ('SELECT\n'   
                        f'    {self.geom} {self.out_geom_col}{self.fields}\n'
                        'FROM\n'
                        f'    {self.layer}\n'
                        f'{self.where}\n'
                        f'{self.group_by}'
                        )

        return SQLStatement
    
    def Execute(self, tranOpts = {}, **kwargs):
        
        SQLStatement = self.build_sql()
        
        self.vrt_ds.add_layer(self.GMALayer, SrcSQL = SQLStatement, **kwargs)
        NewLayer = self.vrt_ds.open_vrt(**tranOpts)

        return NewLayer

