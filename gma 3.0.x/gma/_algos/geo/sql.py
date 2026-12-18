# -*- coding: utf-8 -*-

from .base import error, tools
from . import vrt

sql_operators = {
      "Sum":"+",
    }

class SQLBase:

    def __init__(self):

        self.out_geomfun_res = [] ### 几何计算结果
        self.stats_fields = [] ### 统计字段

        self.where = '' ### where 语句
        self.group_by = '' ### 分组语句
        self.other = '' ### 其他语句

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

    def set_where_fun(self, fun, pars = None, const = ''):
        if fun is None:
            return 
        pars = self._concat_items_(pars)
        self.where = (f'{fun}({self._concat_items_([self.geom, pars])})'
                      f' {const}')
      
    def set_where(self, where):
        self.where = f'{where}'

    def _concat_items_(self, items, connector = ', ', keep_str_type = False, **kwargs):
        return tools.concat_items(items, connector, keep_str_type = keep_str_type)
    
    def _build_select_items_(self):

        if getattr(self, 'keep_geom', None) is None:  # 几何列
            geom = self.geom # None 不更新列名
        elif self.keep_geom: # True 更新列名
            if self.geom:
                geom = f'{self.geom} AS {self._glayer_geom_col}'
            else:
                geom = self.geom
        elif not self.keep_geom: # False 不保留几何
            geom = ''

        if self.out_geomfun_res:  # 几何列计算结果
            out_geomfun_res = self._concat_items_(self.out_geomfun_res)
        else:
            out_geomfun_res = ''

        out_fields = self._concat_items_(self.fields, keep_str_type = True) # 字段列
        out_stats_fields = self._concat_items_(self.stats_fields) # 字段计算结果列

        result_items = [geom, out_fields, out_geomfun_res, out_stats_fields]
        
        #####
        sel = self._concat_items_(result_items)

        return sel
    
    def _build_where_(self):
        where_r = f'WHERE\n    {self.where}\n' if self.where else '' # WHERE 条件
        return where_r
    
    def _build_group_by_(self):
        group_by_r = f'GROUP BY\n    {self.group_by}\n' if self.group_by else '' # WHERE 条件
        return group_by_r

    def build_sql(self):
        #####
        sel = self._build_select_items_()
        where_r = self._build_where_()
        group_by_r = self._build_group_by_()

        if sel == '':
            raise error.GeomError('The output result does not contain any fields!')  

        sql_statement = ('SELECT\n'   
                        f'    {sel}\n'
                        'FROM\n'
                        f'    {self.layer}\n'
                        f'{where_r}'
                        f'{group_by_r}'
                        f'{self.other}'
                        )

        return sql_statement
    
    def __str__(self):
        return self.build_sql()
    
    def __repr__(self):
        return self.__str__()


class SimpleSQL(SQLBase):
    ''''处理 1个 Layer，1至多个 SQL 方法'''
    
    def __init__(self, glayer, group_by = None, keep_fields = True, keep_geom = False):
        
        super().__init__()

        self._glayer = glayer
        self._glayer_geom_col = self._glayer.geom_col # 默认的 geom 列

        ### 基本输入输出信息（原始几何列，输出几何列，图层类，原始 ID 列）
        self.fid = self._glayer.fid_col
        self.layer = f'"{self._glayer.name}"'
        self.geom = self._glayer_geom_col
        
        self.keep_geom = keep_geom

        ### 配置 fields 字段 和 GroupBy 语句
        self._sql_fields_(keep_fields)
        self._sql_group_by_(group_by)

    def _sql_group_by_(self, group_by = None):
        ### SQL 分组
        if group_by:
            self.group_by = self._concat_items_(group_by, keep_str_type = True)

    def _sql_fields_(self, keep_fields = True):
        
        ### SQL 字段
        if keep_fields is True:
            self.fields = self._glayer.ftypes.names
        elif isinstance(keep_fields, (list, tuple)):
            self.fields = keep_fields
        elif isinstance(keep_fields, (str)):
            self.fields = [keep_fields]
        else:
            self.fields = ['']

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

    def execute(self, tran_opts = {}, **kwargs): 
        
        sql_statement = self.build_sql()
        vrt_ds = vrt.VRTGeoDatabase()
        tran_opts, kwargs = vrt._init_geom_par_(tran_opts, kwargs)

        vrt_ds.add_layer(self._glayer, src_sql = sql_statement, **kwargs)

        glayer = vrt_ds.open_vector(**tran_opts)

        return glayer
          
class NormalizeSQL(SQLBase):

    '''处理 1至多个 Layer，1至多层嵌套 SQL 方法'''
    def __init__(self, *glayers, keep_fields_layer_id = []):
        
        super().__init__()

        self._glayers = glayers
        self._glayer_geom_col = self._glayers[0].geom_col # 默认的 geom 列

        self._set_keep_fields_(keep_fields_layer_id)
        self._sql_items_()

    def _set_keep_fields_(self, keep_fields_layer_id):
        if isinstance(keep_fields_layer_id, dict):
            self.keep_fields_layer = keep_fields_layer_id
        else:
            keep_fields_layer = tools.keep_iterable(keep_fields_layer_id)
            self.keep_fields_layer = {ly: ''  for ly in keep_fields_layer}

    def _sql_items_(self):

        self._info = {'layers':[], 'geoms': [], 'fids':[], 'fields': []}
        
        geom_cols, layer_names, fields = [], [], []
        
        self.vrt_ds = vrt.VRTGeoDatabase()
        for i, ly in enumerate(self._glayers, 0):
            self.vrt_ds.add_layer(ly, new_name = f'layer{i}')

            geom_col = ly.geom_col
            # if not geom_col:
                # raise error.GeomError()
                
            i_geom_col = f'a{i}.{geom_col}' if geom_col else ''
            i_fid_col = f'a{i}.{ly.fid_col}'
            i_layer_name = f'"layer{i}" a{i}'
            i_fields = []

            if i in self.keep_fields_layer:
                
                i_fields_name = [f'a{i}.{fd.name}' for fd in ly.ftypes] # 默认新名

                suffixes = self.keep_fields_layer.get(i, None)
                if suffixes not in [None, '']: # 添加 suffixes 前缀/后缀
                    if '%' in suffixes:
                        i_fields_new = [f'a{i}.{fd.name} as {suffixes.replace("%", fd.name)}' 
                                        for fd in ly.ftypes]
                    else:
                        i_fields_new = [f'a{i}.{fd.name} as {suffixes + fd.name}' 
                                        for fd in ly.ftypes]
                else:
                    i_fields_new = i_fields_name
                    
                i_fields.append(self._concat_items_(i_fields_new))
            else:
                i_fields_name = []
                
            self._info['layers'].append(i_layer_name)
            self._info['geoms'].append(i_geom_col)
            self._info['fids'].append(i_fid_col)
            self._info['fields'].append(i_fields_name)

            geom_cols.append(i_geom_col)
            layer_names.append(i_layer_name)
            fields += i_fields

        ### 原始几何列组合，原始图层名组合
        self.geom = self._concat_items_(geom_cols)
        self.layer = self._concat_items_(layer_names)
        
        ### 需要保留的原始数据中的字段
        self.fields = fields

    def execute(self, tran_opts = {}, **kwargs):

        sql_statement = self.build_sql()
        vrt_file = self.vrt_ds.to_file()

        glayer = vrt.execute_sql(vrt_file, sql_statement, tran_opts = tran_opts,
                                 **kwargs)
        return glayer
        

