# -*- coding: utf-8 -*-

from .algorithm import mathematics as _gmams
from .algorithm.arrmt import kernel as _kn
from .algorithm.arrmt import filter as _fl

def ToNumericArray(Data):
    '''
    Convert to numeric array
    ------------
    Forces the input data to be converted to a numeric array, values that cannot be converted will be modified to nan.

    Parameters
    ----------
    Data: All data types.
        Data that needs to be transformed.
    
    Returns
    ----------
    Type: array.
    
    '''

    return _gmams.ToNumericArray(Data)

def FillNoData(Data, FillValue = None, Method = 'linear', Axis = None, **kwargs):
    '''
    Fill nodata values
    ----------
    Interpolate missing or abnormal values

    Parameters
    ----------
    Data: list, tuple, Series, DataFrame or array. 
        Data to be imputed.

    **Optional
    ----------
    FillValue = float or list. Defaults None.
        Flags missing values that need to be filled. Can be a number (float) or a list of numbers (list). 

        Note: 1. When FillValue is a list, all values in the list will be interpolated. 
        2. The original NAN, INF, strings that cannot be converted into numbers and other abnormal values 
        in the data will also be interpolated.

    Method = str. Default 'linear'.
        Interpolation method. Other imputation methods include:

        'time', 'index', 'values', 'pad', 'nearest', 'zero', 'slinear', 'quadratic', 'cubic', 'spline',
        'barycentric', 'polynomial', 'from_derivatives', 'krogh', 'piecewise_polynomial','pchip', 'akima', 
        'cubicspline'

    Axis = int. Defaults None. 
        Axis used for data interpolation. By default (None), if the data is less than 3 dimensions, the first
        dimension is the axis; if the data is higher than 3 dimensions, the penultimate dimension is the axis.

    **kwargs. Additional arguments to pass to the interpolation function.
        For example: Method is 'polynomial' or 'spline', you need to set order (order), the default order is 3.

    Returns
    ----------
    Type: Series, DataFrame returns the input type; list, tuple, array returns an array.

    '''
    return _gmams.FillNoData(Data, FillValue = FillValue, Method = Method, Axis = Axis, **kwargs)

class Smooth:
    '''
    Data smoothing (filtering)

    Initialize
    ----------
    Data: Data that needs smoothing.

    WindowSize: int. 
        Smoothing window size. Must be a positive odd number.

    Times = int. Default 1. 
        Smoothing times.
    
    Axis = int. Default None. 
        The axis to use for data smoothing. The default (None) data is less than 3 dimensions with the 
        first dimension as the axis, and higher than 3 dimensions with the third last dimension as the axis.

    '''

    def __init__(self, Data, WindowSize, Times = 1, Axis = None):  
        
        self._SmoothM = _gmams.Smooth(Data, WindowSize, Times, Axis)
        
    def SavitzkyGolay(self, Polyorder = 2, Delta = 1, Mode = 'interp'):
        '''
        Savitzky-Golay
        ----------
        The data is smoothed using the Savitzky-Golay method.

        **Optional
        ----------
        Polyorder = int. Default 2. 
            Smoothing polynomial order. 

        Delta = float. Default 1. 
            The sample spacing at which the filter will be applied.

        Mode = str. Default 'interp'.
            Edge data processing methods. Other methods: 'mirror', 'nearest', 'wrap'.

        Returns
        ----------
        Type: array.

        '''
        
        return self._SmoothM.SavitzkyGolay(Polyorder, Delta, Mode)

    def MovingAverage(self, Mode = 'nearest'):
        '''
        Moving average
        ----------
        The data is smoothed using the Moving Average method.

        **Optional
        ----------
        Mode = str。Default 'nearest'.
            Edge data processing methods. Other methods: 'mirror', 'interp', 'wrap'.

        Returns
        ----------
        Type: array.

        '''

        return self._SmoothM.MovingAverage(Mode)

class Evaluation:
    '''
    Data evaluation

    Initialize
    ----------
    Measure: array.
        Measured data.

    Simulation: array.
        Simulation data.
    
    Axis = int. Default None. 
        Axis used for data evaluation. If (None) is not set, multidimensional data will expand all 
        data to one-dimensional calculation.

    '''
    def __init__(self, Measure, Simulation, Axis = None):

        self._EvaluationM = _gmams.Evaluation(Measure, Simulation, Axis)

    def RMSE(self):
        '''RMSE'''
        return self._EvaluationM.RMSE()

    def NRMSE(self):
        '''NRMSE'''
        return self._EvaluationM.NRMSE()

    def D(self):
        '''D index'''
        return self._EvaluationM.D()

    def CORR(self, Method = 'pearson'):
        '''
        Correlation coefficient and significance
        -------

        **Optional
        ----------
        Method = str. Default 'pearson'. 
            Other supported methods are: 'kendall', 'spearman'.
            
        Returns
        ----------
        Type: tuple.
        
        '''
        return self._EvaluationM.CORR(Method)
        
    def R2(self):
        '''R2'''
        return self._EvaluationM.R2()

    def MaxAE(self):
        '''Maximum absolute error'''
        return self._EvaluationM.MaxAE()

    def Select(self, Method = 'ALL'):
        '''
        Returns results by selected method
        -------

        **Optional
        ----------
        Method = str, list, tuple or set. Default 'ALL'.
            Defaults to outputting the results of all methods ('ALL'). Also available as:

            1. list, tuple or set: the results of all methods in the list.

            2. str: The result of a single evaluation method.
        
            *Note: The selected method only supports the default optional parameters. 
            For example, CORR, the method for calculating the correlation coefficient can
            only be pearson, and no other methods can be passed in.
            
        Returns
        ----------
        Type: dict。{Method: Results, ...}.

        '''

        return self._EvaluationM.Select(Method)

    def Methods():
        '''Document all evaluation methods in the Evaluation class.'''
        return _gmams.Evaluation.Methods()

class Kernel:
    
    def Aggregate(Data, KernelSize = 3, NoData = None, Axis = None, Method = 'Max'):
        '''
        Array aggregation.
        ----------
        Generate the reduced array.

        Parameters
        ----------
        Data: array.
            Data to be calculated.

        **Optional
        ----------
        KernelSize = int. Default 3. 
            Zoom factor. The output array is scaled by a factor of KernelSize.
        
        NoData = float. Default None. 
            Invalid value in input array. This value will not participate in the aggregation 
            calculation and is automatically set by default (None).
        
        Axis = int or list. Default None. 
            Calculate the axis. Automatically expand to all axis by default (None).
        
        Method = str. Default 'Max'. 
            Aggregation method. Indicate how the value of each output cell is determined. 
            The default value is the maximum value (Max). 
        
            Other methods: 'Mean', 'Min', 'Sum', 'Median'.
            
        Returns
        ----------
        Type: array.
               
        '''
        
        return _kn.KOperation(Data, KernelSize, NoData, Axis).Aggregate(Method)
    
    
    def GeneralFilter(Data, KernelSize = 3, NoData = None, Axis = None, EdgeEXPMode = 'Edge', Method = 'Mean'):
        '''
        Normal filtering
        ----------
        Perform normal filtering on the array.

        Parameters
        ----------
        Data: array.
            Data to be calculated.

        **Optional
        ----------
        KernelSize = int. Default 3. 
            Zoom factor. The output array is scaled by a factor of KernelSize.
        
        NoData = float. Default None. 
            Invalid value in input array. This value will not participate in the aggregation 
            calculation and is automatically set by default (None).
        
        Axis = int or list. Default None. 
            Calculate the axis. Automatically expand to all axis by default (None).
        
        EdgeEXPMode = str or float。Default 'Edge'. 
        
            Edge data scaling method. Edge value expansion ('Edge') is used by default.
        
            Other methods: 'Edge', 'Linear_Ramp', 'Maximum', 'Mean', 'Median', 'Minimum',            
            'Reflect', 'Symmetric', 'Wrap', 'Empty'.
            
            *If the configuration is a constant, it will be extended with this constant.
            
        Method = str. Default 'Mean'. 
            Indicate how the value of each output cell is determined. 
        
            Other methods: 'Max', 'Min', 'Sum', 'Median'.
            
        Returns
        ----------
        Type: array.
               
        '''
        
        return _fl.FOperation(Data, KernelSize, NoData, Axis, EdgeEXPMode).GeneralFilter(Method)
    
    def GaussFilter(Data, KernelSize = 3, NoData = None, Axis = None, EdgeEXPMode = 'Edge', Sigma = 1, NSRange = 1):
        '''
        Gaussian filter
        ----------
        Filter the array with a Gaussian kernel.

        **Optional
        ----------
        KernelSize = int. Default 3. 
            Zoom factor. The output array is scaled by a factor of KernelSize.
        
        NoData = float. Default None. 
            Invalid value in input array. This value will not participate in the aggregation 
            calculation and is automatically set by default (None).
        
        Axis = int or list. Default None. 
            Calculate the axis. Automatically expand to all axis by default (None).
        
        EdgeEXPMode = str or float。Default 'Edge'. 
        
            Edge data scaling method. Edge value expansion ('Edge') is used by default.
        
            Other methods: 'Edge', 'Linear_Ramp', 'Maximum', 'Mean', 'Median', 'Minimum',            
            'Reflect', 'Symmetric', 'Wrap', 'Empty'.
            
            *If the configuration is a constant, it will be extended with this constant.
        
        Sigma = float. Default 1. 
            Generates the standard deviation of the Gaussian filter kernel.
        
        NSRange = float. Default 1. 
            The range to generate the Gaussian filter kernel. Defaults to within ± 1 standard 
            deviation of a Gaussian distribution.
            
        Returns
        ----------
        Type: array.
               
        '''
        
        return _fl.FOperation(Data, KernelSize, NoData, Axis, EdgeEXPMode).GaussFilter(Sigma, NSRange)