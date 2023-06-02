# -*- coding: utf-8 -*-

from ..algos.vesp import extract as _ex

def Split(InFile, OutPath, FieldName = None, Connector = None, OutFormat = 'ESRI Shapefile'):
    '''
    Split each feature in a vector file into a single vector file.

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    OutFile: str.
        The output vector file path.

    **Optional
    ----------
    FieldName = str, list or None. Default None.
        The field name or list of field names that mark the output filename.
        The default (None) is output in the form of <0.shp, 1.shp, ...>.

    Connector = str or None. Default None.
        Multi-field connection method. If OutNameField defines a list of multi-field names, 
        Separator is the connection method of different fields in the output file name, 
        and the default (None) does not use any field connection. For example:
        
            FieldName = ['City', 'Country'], Connector = '_'

            > > > City_County.shp

    OutFormat = str or a class of gma VectorFormat. Default 'ESRI Shapefile'.
        Output file format. For more, see vesp.Basic.ToOtherFormat.

    '''

    return _ex.ExtToVector(InFile, OutPath, OutFormat).SplitFeature(FieldName, Connector)
   
def ToRaster(InFile, OutFile, Resolution, Boundary = None, Attribute = None, NoData = None, OutFormat = 'GTiff'):
    '''
    Convert a vector file to a raster file

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    OutFile: str.
        The output raster file path.

    Resolution: int.
        The resolution of the output raster.

    **Optional
    ----------
    Attribute = str. Default None.
        Fields of vector data to convert. If not set (None), a raster of 0s and 1s is generated, 
        with 0 being the nodata value.

    OutNoData = None. Default None.
        The value of the output raster is invalid. By default (None), no invalid value is set. 
        If Attribute is not None and OutNoData is not set, OutNoData is modified to infinity (inf).

    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: DataSet.

    '''
    return _ex.ExtToRaster(InFile, OutFile, OutFormat).ToRaster(Resolution, Boundary, Attribute, NoData)



