# -*- coding: utf-8 -*-

from . import vrt

class NormalizeSQL:
    
    def __init__(self, *GMALayers, SQLGeomFun = None, SQLGeomFunPars = None,
                 KeepFields = []):

        self.GMALayers = GMALayers
        
        self.SQLGeomFun = SQLGeomFun
        self.pars = self.get_pars(SQLGeomFunPars)
        
        self._sql_items_(KeepFields)
         
    def _sql_items_(self, KeepFields = []):
        
        geom_cols, layer_names, fields = [], [], []
        
        if isinstance(KeepFields, int):
            KeepFields = [KeepFields]
        
        vrt_ds = vrt.VRTDataSource()
        for i, ly in enumerate(self.GMALayers, 1):
            vrt_ds.add_layer(ly, NewName = f'layer{i}')
            geom_cols.append(f'a{i}.{ly._geom_col}')
            layer_names.append( f'"layer{i}" AS a{i}')    
            if (i - 1) in KeepFields:
                fields.append(f'a{i}.*')

        self.layer_class = self.GMALayers[0].__class__
        self.vrt_file = vrt_ds.to_file()
        self.geom_col = ', '.join(geom_cols)
        self.layers = ', '.join(layer_names)
        
        self.fields = ", %s" * len(fields) % tuple(fields)
        if self.SQLGeomFun is None:
            self.fields = self.fields[1:]
        
        if self.SQLGeomFun is None:
            self.geom = ''
        else:
            self.geom = f'{self.SQLGeomFun}({self.geom_col}{self.pars})'
            
        if self.fields and self.geom:
            self.out_geom_col = f'AS {self.GMALayers[0]._geom_col}'
        else:
            self.out_geom_col = ''
            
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
    
    def set_fun(self, SQLFun, *args):
        pars = self.get_pars(args)
        self.geom = f'{SQLFun}({self.geom}{pars})'
        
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
        # print(SQLStatement)

        return SQLStatement

    def Execute(self):
        SQLStatement = self.build_sql()

        BaseDataSet = vrt.execute_sql(self.vrt_file, SQLStatement)

        return self.layer_class(BaseDataSet)
    
    def __str__(self):
        return self.build_sql()
    
    def __repr__(self):
        return self.__str__()
    

class SimpleSQL(NormalizeSQL):
    
    def __init__(self, GMALayer, SQLGeomFun = None, SQLGeomFunPars = None, 
                 KeepFields = True, GroupBy = None):
        
        self.GMALayer = GMALayer
        
        self.SQLGeomFun = SQLGeomFun
        self.pars = self.get_pars(SQLGeomFunPars)
        
        self._sql_items_(KeepFields, GroupBy)   
    
    def _sql_items_(self, KeepFields = True, GroupBy = None):
        
        self.geom_col = self.GMALayer._geom_col
        self.fid = self.GMALayer._fid_col
        
        self.layer = f'"{self.GMALayer.Name}"'
        
        vrt_ds = vrt.VRTDataSource()
        vrt_ds.add_layer(self.GMALayer, NewName = eval(self.layer))
        self.vrt_file = vrt_ds.to_file()     

        self.layer_class = self.GMALayer.__class__
        
        if KeepFields:
            self.fields = ',*'
        else:
            self.fields = ''
        if self.SQLGeomFun is None:
            self.fields = self.fields[1:]        
   
        if self.SQLGeomFun is None:
            self.geom = ''
        else:
            self.geom = f'{self.SQLGeomFun}({self.geom_col}{self.pars})'
            
        self.where = ''
     
        if GroupBy:
            self.group_by = f'GROUP BY\n    {self.get_pars(GroupBy)[1:]}'
        else:
            self.group_by = ''
            
    def build_sql(self):
        
        SQLStatement = ('SELECT\n'   
                        f'    {self.geom} AS {self.geom_col}{self.fields}\n'
                        'FROM\n'
                        f'    {self.layer}\n'
                        f'{self.where}\n'
                        f'{self.group_by}'
                        )
        # print(SQLStatement )
        return SQLStatement
    
