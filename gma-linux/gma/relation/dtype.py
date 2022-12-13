# -*- coding: utf-8 -*-


class SupportedDataType:
    RasterDataType = {'Unknown': 0,
                      'Byte': 1,
                      'UInt16': 2,
                      'Int16': 3,
                      'UInt32': 4,
                      'Int32': 5,
                      'Float32': 6,
                      'Float64': 7,
                      'CInt16': 8,
                      'CInt32': 9,
                      'CFloat32': 10,
                      'CFloat64': 11}
    
    FieldDataType = {'Integer': 0,
                     'IntegerList': 1,
                     'Real': 2,
                     'RealList': 3,
                     'String': 4,
                     'StringList': 5,
                     'WideString': 6,
                     'WideStringList': 7,
                     'Binary': 8,
                     'Date': 9,
                     'Time': 10,
                     'DateTime': 11,
                     'Integer64': 12,
                     'Integer64List': 13}

ResampleMethod = {'Nearest Neighbour': 0,
                  'Bilinear': 1,
                  'Cubic': 2,
                  'CubicSpline': 3,
                  'Lanczos': 4,
                  'Average': 5,
                  'RMS': 6,
                  'Mode': 7}

FeatureType = {'Unknown': 0,
               'Point': 1,
               'Line': 2,
               'Polygon': 3,
               'Multipoint': 4,
               'Multiline': 5,
               'Multipolygon': 6,
               'LinearRing': 101}

FillingMethod = {'index', 'values', 'pad', 'nearest', 'zero', 'slinear', #'time', 
                 'quadratic', 'cubic', 'spline', 'barycentric', 'polynomial', 
                 'from_derivatives', 'linear', 'krogh', 'piecewise_polynomial',
                 'pchip', 'akima', 'cubicspline'}

GeometryType = {'Point': 'POINT', 'MultiPoint': 'MULTIPOINT', 
                'Line': 'LINESTRING', 'MultiLine': 'MULTILINESTRING', 
                'MultiPolygon': 'MULTIPOLYGON', 'Polygon':'POLYGON'}

DefaultNDVLookup = {'Byte': 255,
                    'UInt16': 65535, 
                    'Int16': -32768,
                    'UInt32': 4294967293, 
                    'Int32': -2147483647,
                    'Float32': 3.402823466E+38, 
                    'Float64': 1.7976931348623158E+308,
                    'CInt16': -32768+0j, 
                    'CInt32': -2147483647+0j, 
                    'CFloat32': 3.402823466E+38+0j, 
                    'CFloat64': 1.7976931348623158E+308+0j,                    
                    }


