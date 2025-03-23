# -*- coding: utf-8 -*-

from . import vrt
from .base import (error, tools)

class SimpleSQL:
    ''''处理 1个 Layer，1至多个 SQL 方法'''
    
    def __init__(self, GMALayer, SQLGeomFun = None, SQLGeomFunPars = None, 
                 GroupBy = None, KeepFields = True, KeepGeom = False):

        self.GMALayer = GMALayer
        self.SQLGeomFun = SQLGeomFun
        self.KeepGeom = KeepGeom
 
        ### 基本输入输出信息（原始几何列，输出几何列，图层类，原始 ID 列）
        self.fid = self.GMALayer._fid_col
        self.layer = f'"{self.GMALayer.Name}"'
        
        self.geom = self.GMALayer._geom_col
        self.out_geomfun_res = []
        
        ### 配置几何方法
        NewName = SQLGeomFun if self.KeepGeom else self.geom
        self.add_geom_fun(SQLGeomFun, SQLGeomFunPars, NewName)
        
        ### 配置字段和 GroupBy 语句
        self._sql_items_(KeepFields, GroupBy)
        
        ### where 语句
        self.where = ''
        
    def add_geom_fun(self, SQLFun, SQLPars = None, NewName = None, *args, **kwargs):
        '''添加几何方法''' 
        if SQLFun is None:
            return
        if not self.geom:
            raise error.GeomError()    
        if SQLPars is None:
            SQLPars = ''
        SQLPars = self._concat_items_(SQLPars)
        geomFun = f"{SQLFun}({self._concat_items_([self.geom, SQLPars])})"
        if NewName:
            geomFun += f" AS {NewName}"
        else:
            geomFun += f" AS {SQLFun}"

        self.out_geomfun_res.append(geomFun)
     
    def set_where_fun(self, SLQWhereFun, SLQWhereFunPars = None, Const = ''):
        if SLQWhereFun is None:
            return 
        SQLPars = self._concat_items_(SLQWhereFunPars)
        self.where = (f'WHERE\n'
                      f'    {SLQWhereFun}({self._concat_items_([self.geom, SQLPars])})'
                      f' {Const}')
            
    def set_where(self, where):
        self.where = f'WHERE\n    {where}'
            
    def build_sql(self):
        
        if self.out_geomfun_res:
            out_geomfun_res = self._concat_items_(self.out_geomfun_res)
        elif self.geom:
            out_geomfun_res = self.geom
        else:
            out_geomfun_res= ''

        out_fields = self._concat_items_(self.fields, KeepStrType = True) 
        where_r = '\n' if self.where else ''
        
        result_items = [out_geomfun_res, out_fields]
        if self.KeepGeom:
            result_items = [self.geom] + result_items

        SQLStatement = ('SELECT\n'   
                        f'    {self._concat_items_(result_items)}\n'
                        'FROM\n'
                        f'    {self.layer}\n'
                        f'{self.where}{where_r}'
                        f'{self.group_by}'
                        )

        return SQLStatement

    def Execute(self, tranOpts = {}, **kwargs): 
        
        SQLStatement = self.build_sql()
        vrt_ds = vrt.VRTDataSource()
        tranOpts, kwargs = vrt._init_geom_par_(tranOpts, kwargs)
        vrt_ds.add_layer(self.GMALayer, SrcSQL = SQLStatement, **kwargs)
        NewLayer = vrt_ds.open_vrt(**tranOpts)

        return NewLayer
    
    def _sql_items_(self, KeepFields = True, GroupBy = None):
        
        ### SQL 字段
        if KeepFields is True:
            self.fields = self.GMALayer.FieldNames
        elif isinstance(KeepFields, (list, tuple)):
            self.fields = KeepFields
        else:
            self.fields = ''
            
        ### SQL 分组
        if GroupBy:
            self.group_by = f'GROUP BY\n    {self._concat_items_(GroupBy, KeepStrType = True)}'
        else:
            self.group_by = ''
            
    def _concat_items_(self, items, Connector = ', ', KeepStrType = False, **kwargs):
        return tools.concat_items(items, Connector, KeepStrType = KeepStrType)
    
class NormalizeSQL(SimpleSQL):
    '''处理 1至多个 Layer，1至多层嵌套 SQL 方法'''
    def __init__(self, *GMALayers, SQLGeomFun = None, SQLGeomFunPars = None,
                 KeepFieldsLayerID = []):

        self.GMALayers = GMALayers
        self.SQLGeomFun = SQLGeomFun
        
        self._sql_items_(KeepFieldsLayerID)
        
        self.set_geom_fun(SQLGeomFun, SQLGeomFunPars)
        self.out_geomfun_res = []
        
        self.where = ''

    def _sql_items_(self, KeepFieldsLayerID = []):
        
        geom_cols, layer_names, fields = [], [], []
        
        KeepFieldsLayerID = tools.keep_iterable(KeepFieldsLayerID)
        
        self.vrt_ds = vrt.VRTDataSource()
        for i, ly in enumerate(self.GMALayers, 1):
            self.vrt_ds.add_layer(ly, NewName = f'layer{i}') 
            geom_col = ly._geom_col
            if not geom_col:
                raise error.GeomError()
            geom_cols.append(f'a{i}.{geom_col}')
            layer_names.append( f'"layer{i}" AS a{i}')    
            if (i - 1) in KeepFieldsLayerID: 
                fields.append(self._concat_items_([f'a{i}.{fd}' for fd in ly.FieldNames]))
       
        ### 原始几何列，输出几何列，图层类，原始 ID 列
        self.geom = self._concat_items_(geom_cols)
        self.layers = self._concat_items_(layer_names)
        
        ### SQL 字段、几何、输出几何名
        self.fields = self._concat_items_(fields)        

    def set_geom_fun(self, SQLFun = None, SQLPars = None, *args, **kwargs):  
        '''添加几何方法'''
        if SQLFun is None:
            return
        if SQLPars is None:
            SQLPars = ''
        SQLPars = self._concat_items_(SQLPars)
        self.geom = f"{SQLFun}({self._concat_items_([self.geom, SQLPars])})"
        
    def build_sql(self):
        
        out_geomfun_res = self._concat_items_(self.out_geomfun_res)

        out_geom = f'{self.geom}'
        out_fields = self._concat_items_(self.fields)
        where_r = '\n' if self.where else ''
        
        SQLStatement = ('SELECT\n'   
                        f'    {self._concat_items_([out_geom, out_geomfun_res, out_fields])}\n'
                        'FROM\n'
                        f'    {self.layers}\n'
                        f'{self.where}{where_r}'
                        )
        return SQLStatement
    
    def Execute(self, tranOpts = {}, **kwargs):

        SQLStatement = self.build_sql()
        vrt_file = self.vrt_ds.to_file()
        
        NewLayer = vrt.execute_sql(vrt_file, SQLStatement, tranOpts = tranOpts,
                                   **kwargs)
        return NewLayer
        
    def __str__(self):
        return self.build_sql()
    
    def __repr__(self):
        return self.__str__()
