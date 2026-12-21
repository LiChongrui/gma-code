# -*- coding: utf-8 -*-
'''示例数据：随库自带的样例文件登记、定位与读取。'''

import os

from . import np, error, namedtuple

###############################################################################

_DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    '_data')

_SITE = {'name': 'GMA Sample Site', 'lat': 39.5, 'lon': 94.0, 'ele': 1400.0}

_DAILY_COLUMNS = ('date', 'pr', 'tmax', 'tmin', 'tmean', 'wind', 'rh', 'pres', 'ssh',
    'srad', 'et0_fao')

_UNITS = {'pr': 'mm', 'tmax': 'C', 'tmin': 'C', 'tmean': 'C', 'wind': 'm/s', 'rh': '%',
          'pres': 'hPa', 'ssh': 'h', 'srad': 'MJ/m2/d', 'et0_fao': 'mm', 'days': 'd'}

## 登记表：键为对外名字，文件平铺在 gma/_data 下
_CATALOG = {'daily'
    : {'file': 'site_daily.csv', 'kind': 'table', 'shape': (10958, 11), 'summary'
    : 'Daily weather of the sample '
    'site, 1992-2021.', 'columns': _DAILY_COLUMNS, 'period': '1992-2021',}, 'monthly': {
    'file': 'site_monthly.csv', 'kind': 'table', 'shape': (360,
    12), 'summary': 'The daily table aggregated to '
    'months, 1992-2021.', 'columns': _DAILY_COLUMNS + ('days',
        ), 'period': '1992-2021',}, 'sites': {
    'file': 'pts_sites.csv', 'kind': 'points', 'shape': (60,
    7), 'summary': 'Sixty rain gauges over the '
    'sample area, with elevation and annual precipitation.', 'columns': ('name', 'lon',
    'lat', 'x', 'y', 'ele', 'pr'), 'period': '', 'units': {'ele': 'm', 'pr': 'mm'
        },}, 'dem': {
                     'file': 'grid_dem.tif', 'kind': 'grid', 'shape': (120,
    120), 'summary': 'Digital elevation model of '
    'the sample area, 30 m grid, in m.', 'columns': None, 'period': '', 'units': {'dem'
    : 'm'},}, 'lst': {
                      'file': 'grid_lst.tif', 'kind': 'grid', 'shape': (120,
    120), 'summary': 'Land surface temperature of '
    'the sample area, 30 m grid, in K.', 'columns': None, 'period': '', 'units': {'lst'
    : 'K'},}, 'ms': {
                     'file': 'grid_ms.tif', 'kind': 'grid', 'shape': (8, 120,
    120), 'summary': 'Eight-band multispectral '
    'image of the sample area, 30 m grid.', 'columns': None, 'period': '', 'units': {
    'ms': 'reflectance, band 8 in K'},}, 'counties': {
    'file': 'vec_counties.shp', 'kind': 'vector', 'shape': (6,
    4), 'summary': 'Six county polygons covering '
    'the sample area.', 'columns': ('NAME', 'CODE', 'AREA_KM2'
        ), 'period': '', 'units': {'AREA_KM2': 'km2'},},}

class Sample(namedtuple('Sample', ['name', 'kind', 'meta', 'data', 'path'])):
    '''One sample dataset: name, kind, metadata, array and file path.'''

    __slots__ = ()

    def __repr__(self):
        if self.data is None:
            content = 'file only'
        else:
            content = '%d rows x %d columns' % (len(next(iter(self.data.values()))),
                len(self.data))
        return 'Sample(name = %r, kind = %r, %s)' % (self.name, self.kind, content)

###############################################################################

def catalog():
    '''
    List the sample data shipped with gma.

    Returns
    --------
    list of dict.
        One item per dataset: name, kind, shape and a one-line summary.
    '''
    return [{'name': k, 'kind': v['kind'], 'shape': v['shape'], 'summary': v['summary']}
            for k, v in _CATALOG.items()]

def path(name = 'daily'):
    '''
    Absolute path of a sample file.

    Parameters
    ----------
    name: str. Default 'daily'.
        Key of the dataset, see catalog.

    Returns
    --------
    str.
        The path of the file, ready for pandas or any other csv reader.
    '''
    p = os.path.join(_DATA_DIR, _entry_(name)['file'])

    if not os.path.isfile(p):
        raise error.DriverError('The sample data file is missing: %s. Reinstall gma to '
            'restore it.' % p)

    return p

def get(name = 'daily'):
    '''
    Load a sample dataset.

    Parameters
    ----------
    name: str. Default 'daily'.
        Key of the dataset, see catalog.

    Returns
    --------
    Sample.
        A named tuple with fields:

            name: key of the dataset. kind: 'table', 'points', 'grid' or 'vector'. meta:
            site description, period, columns and units. data: one 1-dim array per
            column for tables and points; None for grids and vectors, whose files are
            large and are meant to be read by gma.gio. path: the path of the file.

        The site of the climate samples is a synthetic inland arid station (39.5 N, 94.0
        E, 1400 m) built by a weather generator with a fixed seed, so the numbers
        printed by the examples are reproducible.
    '''
    entry = _entry_(name)
    p = path(name)

    meta = {'site': dict(_SITE), 'period': entry.get('period'), 'columns'
        : entry.get('columns'),
            'units': entry.get('units', dict(_UNITS))}

    data = _read_table_(p) if entry['kind'] in ('table', 'points') else None

    return Sample(name, entry['kind'], meta, data, p)

###############################################################################

def _entry_(name):
    '''按键取登记项，名字不对时抛出可用清单'''
    if name not in _CATALOG:
        raise error.ParameterError('Unknown sample data. ', errors = name,
            all_sels = list(_CATALOG))

    return _CATALOG[name]

def _read_table_(p):
    '''读取 csv 为一维数组的字典，日期列转为 datetime64，文本列保留字符串'''
    with open(p, 'r', encoding = 'utf-8') as f:
        columns = f.readline().strip().split(',')

    rows = np.loadtxt(p, delimiter = ',', skiprows = 1, dtype = str, ndmin = 2)

    data = {}

    for i, col in enumerate(columns):
        if col == 'date':
            data[col] = rows[:, i].astype('datetime64[D]')
        elif col == 'days':
            ## 天数是计数，保留整数
            data[col] = rows[:, i].astype(int)
        else:
            try:
                data[col] = rows[:, i].astype(float)
            except ValueError:
                data[col] = rows[:, i]

    return data
