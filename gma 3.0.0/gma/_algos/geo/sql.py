# -*- coding: utf-8 -*-

from .base import error, tools
from . import vrt

sql_operators = {
      "Sum":"+",
    }

class SimpleSQL:
    ''''处理 1个 Layer，1至多个 SQL 方法'''
    
    def __init__(self, glayer, geom_fun = None, geom_fun_pars = None, 
                 group_by = None, keep_fields = True, keep_geom = False):

        self._glayer = glayer
        self.geom_fun = geom_fun

        ### 基本输入输出信息（原始几何列，输出几何列，图层类，原始 ID 列）
        self.fid = self._glayer.fid_col
        self.layer = f'"{self._glayer.name}"'
        self.geom = self._glayer.geom_col
        
        self.out_geomfun_res = []
        self.keep_geom = keep_geom
 
        ### 配置几何方法
        if geom_fun:
            new_name = geom_fun if keep_geom else self.geom
            self.add_geom_fun(geom_fun, geom_fun_pars, new_name)
        
        ### 配置字段和 GroupBy 语句
        self._sql_items_(keep_fields, group_by)
        
        ### 统计字段
        self.stats_fields = []
        
        ### where 语句
        self.where = ''
        
        ### 其他语句
        self.other = ''

    def add_geom_fun(self, fun, pars = None, new_name = None, *args, **kwargs):
        '''添加几何方法''' 
        if not self.geom:
            raise error.GeomError() 
        
        if fun is None:
            return
        if pars is None:
            pars = ''

        pars = self._concat_items_(pars)
        geom_fun = f"{fun}({self._concat_items_([self.geom, pars])})"
        if new_name:
            geom_fun += f" AS {new_name}"
        else:
            geom_fun += f" AS {fun}"

        self.out_geomfun_res.append(geom_fun)

    def set_geom_fun(self, fun = None, pars = None, *args, **kwargs):  
        '''添加几何方法'''
        if fun is None:
            return
        if pars is None:
            pars = ''
        pars = self._concat_items_(pars)
        self.geom = f"{fun}({self._concat_items_([self.geom, pars])})"

        self.keep_geom = True

    def add_stats_fun(self, sql_statistics):

        try:
            if isinstance(sql_statistics, dict):
                for st, field_opt in sql_statistics.items():
                    if isinstance(field_opt, dict):
                        for fd, new_fd in field_opt.items():
                            self.stats_fields.append(f'{st}({fd}) AS "{new_fd}"')
                    else:
                        for fd in tools.keep_iterable(field_opt):
                            self.stats_fields.append(f'{st}({fd}) AS "{fd}_{st}"') 
            else:
                if isinstance(sql_statistics, str):
                    sql_statistics = [sql_statistics]
                elif isinstance(sql_statistics, (tuple, list)):
                    pass
                else:
                    raise
                for st in sql_statistics:
                    self.stats_fields.append(f'{st}')     
        except:
            raise ValueError('Invalid Statistics settings detected.') from None

    def set_where_fun(self, fun, pars = None, const = ''):
        if fun is None:
            return 
        pars = self._concat_items_(pars)
        self.where = (f'WHERE\n'
                      f'    {fun}({self._concat_items_([self.geom, pars])})'
                      f' {const}')
      
    def set_where(self, where):
        self.where = f'WHERE\n    {where}'
            
    def build_sql(self):

        if not self.keep_geom:  # 几何列
            geom = ''
        else:
            geom = f'{self.geom} AS {self._glayer.geom_col}'

        if self.out_geomfun_res:  # 几何列计算结果
            out_geomfun_res = self._concat_items_(self.out_geomfun_res)
        else:
            out_geomfun_res = ''

        out_fields = self._concat_items_(self.fields, keep_str_type = True) # 字段列
        out_stats_fields = self._concat_items_(self.stats_fields) # 字段计算结果列
        
        where_r = '\n' if self.where else '' # WHERE 条件
        
        result_items = [geom, out_fields, out_geomfun_res, out_stats_fields]

        sel = self._concat_items_(result_items)
        if sel == '':
            raise error.GeomError('The output result does not contain any fields!')  

        sql_statement = ('SELECT\n'   
                        f'    {sel}\n'
                        'FROM\n'
                        f'    {self.layer}\n'
                        f'{self.where}{where_r}\n'
                        f'{self.group_by}\n'
                        f'{self.other}'
                        )

        return sql_statement
    
    def execute(self, tran_opts = {}, **kwargs): 
        
        sql_statement = self.build_sql()
        vrt_ds = vrt.VRTGeoDatabase()
        tran_opts, kwargs = vrt._init_geom_par_(tran_opts, kwargs)

        vrt_ds.add_layer(self._glayer, src_sql = sql_statement, **kwargs)

        glayer = vrt_ds.open_vector(**tran_opts)

        return glayer
    
    def _sql_items_(self, keep_fields = True, group_by = None):
        
        ### SQL 字段
        if keep_fields is True:
            self.fields = self._glayer.ftypes.names
        elif isinstance(keep_fields, (list, tuple)):
            self.fields = keep_fields
        elif isinstance(keep_fields, (str)):
            self.fields = [keep_fields]
        else:
            self.fields = ['']
            
        ### SQL 分组
        if group_by:
            self.group_by = f'GROUP BY\n    {self._concat_items_(group_by, keep_str_type = True)}'
        else:
            self.group_by = ''
            
    def _concat_items_(self, items, connector = ', ', keep_str_type = False, **kwargs):
        return tools.concat_items(items, connector, keep_str_type = keep_str_type)
    
    def __str__(self):
        return self.build_sql()
    
    def __repr__(self):
        return self.__str__()
    
class NormalizeSQL(SimpleSQL):
    '''处理 1至多个 Layer，1至多层嵌套 SQL 方法'''
    def __init__(self, *glayers, geom_fun = None, geom_fun_pars = None,
                 keep_fields_layer_id = []):

        self._glayers = glayers
        self.geom_fun = geom_fun
        
        self.keep_fields_layer_id = tools.keep_iterable(keep_fields_layer_id)
        self._sql_items_()
        
        self.set_geom_fun(geom_fun, geom_fun_pars)
        self.out_geomfun_res = []
        
        self.where = ''
        self.other = ''

    def _sql_items_(self):
        
        geom_cols, layer_names, fields = [], [], []
        
        self.vrt_ds = vrt.VRTGeoDatabase()
        for i, ly in enumerate(self._glayers, 1):
            self.vrt_ds.add_layer(ly, new_name = f'layer{i}') 
            geom_col = ly.geom_col
            if not geom_col:
                raise error.GeomError()
            geom_cols.append(f'a{i}.{geom_col}')
            if (i - 1) in self.keep_fields_layer_id: 
                fields.append(self._concat_items_([f'a{i}.{fd}' for fd in ly.ftypes.names]))
            layer_names.append( f'"layer{i}" AS a{i}')

        ### 原始几何列组合，原始图层名组合
        self.geom = self._concat_items_(geom_cols)
        self.layers = self._concat_items_(layer_names)
        
        ### 需要保留的原始数据中的字段
        self.fields = self._concat_items_(fields)    

    # def set_geom_fun(self, fun = None, pars = None, *args, **kwargs):  
    #     '''添加几何方法'''
    #     if fun is None:
    #         return
    #     if pars is None:
    #         pars = ''
    #     pars = self._concat_items_(pars)
    #     self.geom = f"{fun}({self._concat_items_([self.geom, pars])})"
        
    def build_sql(self):
        
        out_geomfun_res = self._concat_items_(self.out_geomfun_res)

        out_geom = f'{self.geom}'

        out_fields = self._concat_items_(self.fields)
        where_r = '\n' if self.where else ''
        
        sql_statement = ('SELECT\n'   
                        f'    {self._concat_items_([out_geom, out_geomfun_res, out_fields])}\n'
                        'FROM\n'
                        f'    {self.layers}\n'
                        f'{self.where}{where_r}\n'
                        f'{self.other}'
                        )
        return sql_statement
    
    def execute(self, tran_opts = {}, **kwargs):

        sql_statement = self.build_sql()
        vrt_file = self.vrt_ds.to_file()

        glayer = vrt.execute_sql(vrt_file, sql_statement, tran_opts = tran_opts,
                                 **kwargs)
        return glayer
        

