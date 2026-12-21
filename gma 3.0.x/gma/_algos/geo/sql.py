# -*- coding: utf-8 -*-

'''图层查询语句：条件拼装、序列化与统计入口。'''

from . import (error, tools)

from . import vrt

SQL_OPERATORS = {"Sum":"+",}

def _quote_name(name):
    '''把标识符加上双引号，内部的引号按 SQL 规则转义'''

    name = str(name)
    if not name:
        res = ''
    elif name.startswith('"') and name.endswith('"'):
        res = name
    else:
        inner = name.replace('"', '""')
        res = f'"{inner}"'

    return res

class SQLBuilder:
    '''查询语句构建器：持有 SELECT/WHERE/GROUP BY 各段，按子类填好的状态拼装。'''

    def __init__(self):

        self._geom = '' ### 几何列表达式，由子类覆盖
        self._keep_geom = None ### None 表示不更新列名，True/False 由子类设定
        self._fields = [] ### 字段列
        self._layer = '' ### FROM 子句

        self._out_geomfun_res = [] ### 几何计算结果
        self._stats_fields = [] ### 统计字段

        self._where = '' ### where 语句
        self._group_by = '' ### 分组语句
        self._other = '' ### 其他语句

    def add_geom_fun(self, fun, pars = None, new_name = None, *args, **kwargs):
        '''Append a geometry function to the output fields.'''
        if not self._geom:
            raise error.GeomError()

        if fun is None:
            return
        if pars is None:
            pars = ''

        pars = self._concat_items_(pars)
        geom_fun = f"{fun}({self._concat_items_([self._geom, pars])})"
        if new_name:
            geom_fun += f" AS {new_name}"
        else:
            geom_fun += f" AS {fun}"

        self._out_geomfun_res.append(geom_fun)

    def set_geom_fun(self, fun = None, pars = None, *args, **kwargs):
        '''Replace the geometry field with a geometry function.'''
        if fun is None:
            return
        if pars is None:
            pars = ''
        pars = self._concat_items_(pars)
        self._geom = f"{fun}({self._concat_items_([self._geom, pars])})"

        self._keep_geom = True

    def set_where_fun(self, fun, pars = None, const = ''):
        if fun is None:
            return
        pars = self._concat_items_(pars)
        self._where = (f'{fun}({self._concat_items_([self._geom, pars])})' f' {const}')

    def set_where(self, where):
        self._where = f'{where}'

    def _concat_items_(self, items, connector = ', ', keep_str_type = False, **kwargs):
        return tools.concat_items(items, connector, keep_str_type = keep_str_type)

    def _build_select_items_(self):

        if getattr(self, '_keep_geom', None) is None:  # 几何列
            geom = self._geom # None 不更新列名
        elif self._keep_geom: # True 更新列名
            if self._geom:
                geom = f'{self._geom} AS {self._glayer_geom_col}'
            else:
                geom = self._geom
        elif not self._keep_geom: # False 不保留几何
            geom = ''

        if self._out_geomfun_res:  # 几何列计算结果
            out_geomfun_res = self._concat_items_(self._out_geomfun_res)
        else:
            out_geomfun_res = ''

        out_fields = self._concat_items_(self._fields, keep_str_type = True) # 字段列
        out_stats_fields = self._concat_items_(self._stats_fields) # 字段计算结果列

        result_items = [geom, out_fields, out_geomfun_res, out_stats_fields]

        #####
        sel = self._concat_items_(result_items)

        return sel

    def _build_where_(self):
        where_r = f'WHERE {self._where}' if self._where else '' # WHERE 条件
        return where_r

    def _build_group_by_(self):
        group_by_r = f'GROUP BY {self._group_by}' if self._group_by else '' # 分组
        return group_by_r

    def build_sql(self):
        #####
        sel = self._build_select_items_()
        where_r = self._build_where_()
        group_by_r = self._build_group_by_()

        if sel == '':
            raise error.GeomError('The output result does not contain any fields!')

        # 必须拼成单行：OGR 的 VRT 驱动对含换行的语句在 WHERE 里出现 SQL 函数时解析失败
        parts = ('SELECT', sel, 'FROM', self._layer, where_r, group_by_r,
                 self._other)
        sql_statement = ' '.join([part for part in parts if part])

        return sql_statement

    def __str__(self):
        return self.build_sql()

    def __repr__(self):
        return self.__str__()


class SimpleSQL(SQLBuilder):
    '''单个图层上的查询：字段、统计与几何运算拼成一条语句后执行。'''

    def __init__(self, glayer, group_by = None, keep_fields = True, keep_geom = False):

        super().__init__()

        self._glayer = glayer
        self._glayer_geom_col = self._glayer.geom_col # 默认的 geom 列

        ### 基本输入输出信息（原始几何列，输出几何列，图层类，原始 ID 列）
        self._fid = self._glayer.fid_col
        self._layer = _quote_name(self._glayer.name)
        self._geom = _quote_name(self._glayer_geom_col) if self._glayer_geom_col else ''

        self._keep_geom = keep_geom

        ### 配置 fields 字段 和 GroupBy 语句
        self._sql_fields_(keep_fields)
        self._sql_group_by_(group_by)

    def _sql_group_by_(self, group_by = None):
        ### SQL 分组
        if group_by:
            self._group_by = self._concat_items_(group_by, keep_str_type = True)

    def _sql_fields_(self, keep_fields = True):

        ### SQL 字段
        if keep_fields is True:
            fields = self._glayer.ftypes.names
        elif isinstance(keep_fields, (list, tuple)):
            fields = keep_fields
        elif isinstance(keep_fields, (str)):
            fields = [keep_fields]
        else:
            fields = ['']

        self._fields = [_quote_name(fd) for fd in fields]

    def add_stats_fun(self, sql_statistics):

        if not isinstance(sql_statistics, (str, tuple, list, dict)):
            raise error.ParameterError(
                'Statistics setting must be str, tuple, list or dict! '
                f'Set value: {sql_statistics!r}'
            )

        try:
            if isinstance(sql_statistics, dict):
                for st, field_opt in sql_statistics.items():
                    if isinstance(field_opt, dict):
                        for fd, new_fd in field_opt.items():
                            self._stats_fields.append(
                                f'{st}({_quote_name(fd)}) AS {_quote_name(new_fd)}')
                    else:
                        for fd in tools.keep_iterable(field_opt):
                            self._stats_fields.append(
                                f'{st}({_quote_name(fd)}) AS '
                                f'{_quote_name(f"{fd}_{st}")}')
            else:
                if isinstance(sql_statistics, str):
                    sql_statistics = [sql_statistics]
                for st in sql_statistics:
                    self._stats_fields.append(f'{st}')
        except Exception as E:
            raise error.ParameterError(
                f'Invalid statistics setting! Set value: {sql_statistics!r}'
            ) from E

    def execute(self, tran_opts = None, **kwargs):

        tran_opts = {} if tran_opts is None else dict(tran_opts)

        sql_statement = self.build_sql()
        vrt_ds = vrt.VRTGeoDatabase()
        tran_opts, kwargs = vrt._init_geom_par_(tran_opts, kwargs)

        vrt_ds.add_layer(self._glayer, src_sql = sql_statement, **kwargs)

        glayer = vrt_ds.open_vector(**tran_opts)

        return glayer

class NormalizeSQL(SQLBuilder):
    '''多个图层间的查询：按别名拼多表，几何与字段取自各图层的同名段。'''

    def __init__(self, *glayers, keep_fields_layer_id = None):

        if keep_fields_layer_id is None:
            keep_fields_layer_id = []
        super().__init__()

        self._glayers = glayers
        self._glayer_geom_col = self._glayers[0].geom_col # 默认的 geom 列

        self._set_keep_fields_(keep_fields_layer_id)
        self._sql_items_()

    def _set_keep_fields_(self, keep_fields_layer_id):
        if isinstance(keep_fields_layer_id, dict):
            self._keep_fields_layer = keep_fields_layer_id
        else:
            keep_fields_layer = tools.keep_iterable(keep_fields_layer_id)
            self._keep_fields_layer = {ly: ''  for ly in keep_fields_layer}

    def _sql_items_(self):

        self._info = {'layers':[], 'geoms': [], 'fids':[], 'fields': []}

        geom_cols, layer_names, fields = [], [], []

        self._vrt_ds = vrt.VRTGeoDatabase()
        for i, ly in enumerate(self._glayers, 0):
            self._vrt_ds.add_layer(ly, new_name = f'layer{i}')

            geom_col = ly.geom_col

            i_geom_col = f'a{i}.{_quote_name(geom_col)}' if geom_col else ''
            i_fid_col = f'a{i}.{ly.fid_col}'
            i_layer_name = f'{_quote_name(f"layer{i}")} a{i}'
            i_fields = []

            if i in self._keep_fields_layer:

                i_fields_name = [
                    f'a{i}.{_quote_name(fd.name)}' for fd in ly.ftypes] # 默认新名

                suffixes = self._keep_fields_layer.get(i, None)
                if suffixes not in [None, '']: # 添加 suffixes 前缀/后缀
                    if '%' in suffixes:
                        i_fields_new = [
                            f'a{i}.{_quote_name(fd.name)} as '
                            f'{_quote_name(suffixes.replace("%", fd.name))}'
                                        for fd in ly.ftypes]
                    else:
                        i_fields_new = [
                            f'a{i}.{_quote_name(fd.name)} as '
                            f'{_quote_name(suffixes + fd.name)}'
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
        self._geom = self._concat_items_(geom_cols)
        self._layer = self._concat_items_(layer_names)

        ### 需要保留的原始数据中的字段
        self._fields = fields

    def execute(self, tran_opts = None, **kwargs):

        tran_opts = {} if tran_opts is None else dict(tran_opts)

        sql_statement = self.build_sql()
        vrt_file = self._vrt_ds.to_file()

        glayer = vrt.execute_sql(vrt_file, sql_statement, tran_opts = tran_opts,
                                 **kwargs)
        return glayer
