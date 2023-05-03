# -*- coding: utf-8 -*-

from .algorithm.interact import file as _file
from .algorithm.interact import date as _date
from .algorithm.interact import computer as _cp

def FindPath(Path, EXT = None, Include = None, Exclude = None, Search = 'FILE'):
    '''
    Find all folder and file paths that satisfy the condition under the target path 
    or path collection.

    Parameters
    ----------
    Path: str or list.
    
        Path or collection of paths. Can be:

        1. Path (str). Example: 'C:/SP'.

        2. Path collection (list). Example: ['C:/SD', 'C:/SP']

    **Optional
    ----------
    EXT = str or list. Default None. 
        Find an extension or a list of extensions for a file. This parameter takes 
        effect only when SearchPath = 'FILE'. Find all files by default (None).

    Include = str or list. Default None. 
        Filters paths that contain the value set for this parameter. Returns all 
        results (None) by default. Other types of parameter settings will be coerced
        to strings.

    Exclude =  str or list. Default None. 
        Exclude paths that contain the value set for this parameter. No strings are 
        excluded by default (None). Other types of parameter settings will be coerced 
        to strings.

    *Note: 
    1. If Include (Exclude) is a string, the path containing the set value will be 
    preserved (excluded).

    2. If Include (Exclude) is a list, paths that contain any string in the list will be
    preserved (excluded).

    Search = 'FILE', 'DIR' or 'ALL'. Default 'FILE'. 
        The type of path to look for. If the value of the setting is not all of the 
        above types, it is considered to be 'FILE'.

    Returns
    ----------
    Type: list.
        A collection of all [Folder and File Paths] that meet the conditions. Only one of
        the duplicate paths will remain.

    '''

    return _file.FindPath(Path, EXT = EXT, Include = Include, Exclude = Exclude, Search = Search)

def Zip(Path, ZipFilePath, Mode = 'w'):
    '''
    Compress all files and folders to be a .Zip file.

    Parameters
    ----------
    Path: str. 
        Compression file path.

    ZipFilePath: str. 
        Path of compressed result file. The extension is '.zip'.

    **Optional
    ----------
    Mode = 'w' or 'a'. Default 'FILE'. 
        Compressed file processing method.

        'w': If the target '.zip' exists, the target file will be replaced.

        'a': If the target '.zip' exists, the content of the target file will be updated.

    '''
    _file.Zip(Path, ZipFilePath, Mode = Mode)

def UnZip(ZipFilePath, OutPath):
    '''
    Unzip the .zip file.

    Parameters
    ----------
    ZipFilePath: str.
        The path to the '. zip' file that needs to be extracted.

    OutPath: str.
        The path to store the file after decompression.

    '''
    _file.UnZip(ZipFilePath, OutPath)

def DateSeries(StartDate, EndDate, DateDelta = 'D', Format = '%Y%m%d'):
    '''
    Construct a date series.

    Parameters
    ----------
    StartDate: str.
        Initial date. For example, '20200101'.

    EndDate: str.
        End date. For example, '20201231'.

    **Optional
    ----------
    DateDelta = str. Default 'D'. 
        Interval date.
    
    Format = str. Default '%Y%m%d'. 
        Date format.
        
    *Time Interval*
    ----------
    D days
    
    M month. The last day of the default extraction month.
    
    Year Y. The default is the last day of the last month of the extraction year.
    
    A year. The last day is extracted by default, in the format (int) A-month abbreviation.
    
    T minutes.
    
    S seconds.
    
    W weeks. Format (int) W-Abbreviation of Week.
    
    *Date Format*
    ----------
    %y: Two digit year representation (00-99).
    
    %Y: Four digit year representation (0000-9999).
    
    %m: Month(01-12).
    
    %d: Day of month(0-31).
    
    %H: 24-hour system hours (00-23).
    
    %I: 12 hour system hours (01-12).
    
    %M: Minutes (00-59).
    
    %S: Seconds (00-59).
    
    %a: Local English abbreviation of week name.
    
    %A: Local English full week name.
    
    %b: Month name in English.
    
    %B: Local full English month name.
    
    %w: week (0-6), Sunday is the beginning of the week.
    
    %W: Number of weeks in a year (00-53) Monday is the beginning of the week.
    
    %x: Local corresponding date representation.
    
    %X: Local corresponding time representation.
    
    %Z: Name of the current time zone.
    
    %U: Number of weeks in a year (00-53) Sunday is the beginning of the week.
    
    %j Day of year(001-366).
    
    %C Local corresponding date and time representation. 
    
    Returns
    ----------
    Type: DatetimeIndex. 

    '''

    return _date.DateSeries(StartDate, EndDate, DateDelta = DateDelta, Format = Format)

def MultiThreading(Function, MTParameters, THNumber = 'ALL_CPUS', Process = True, *args, **kwargs):
    '''
    Create multiple threads to realize the synchronous execution of multiple parameters of the same function.

    Parameters
    ----------
    Function: def or an executable program (command) that accepts parameters.
        A function that will be executed by multiple threads. Each argument will be brought into this function 
        and the result (if any) will be returned.

    MTParameters: list.
        The set of parameters that need to be brought into Function separately.

    **Optional
    ----------
    THNumber = int or 'ALL_CPUS'. Default 'ALL_CPUS'. 
        The number of threads. The default is the number of all logical CPU cores ('ALL_CPUS').
    
    Process = bool. Default True. 
        Whether to display the multithreaded progress bar. Default display (True).

    *Args: Fixed parameter of Function. Invariant parameter passed to Function.
    Fixed from the first function.

    **Kwargs: optional parameter of Function. Invariant optional parameters passed to Function.
    
    Returns
    ----------
    Type: list.
        Each parameter is carried into the return value list after the function is executed. 
        The order is consistent with that of MTParameters.

    '''

    return _cp.MultiThreading(Function, MTParameters, THNumber = THNumber, Process = Process, *args, **kwargs)