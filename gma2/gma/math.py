# -*- coding: utf-8 -*-

from .algos.arrmt import kernel as _kn
from .algos.arrmt import filter as _fl
from .algos.arrmt import enhance as _eh
from .algos.arrmt import metrics as _mt
from .algos.arrmt import prepro as _pp
from .algos.arrmt import signal as _sig
from .algos.core.utils import _InitAPIClass 

@_InitAPIClass
class PrePro:
    '''Array preprocessing tools!'''
    
    def ToNumericArray(Data):
        '''
        Forces the input data to be converted to a numeric array, values that cannot 
        be converted will be modified to nan.
    
        Parameters
        ----------
        Data: All data types.
            Data that needs to be transformed.
        
        Returns
        ----------
        Type: array.
        
        '''
    
        return _eh.ToNumericArray(Data)
    
    def FillNoData(Data, FillValue = None, Method = 'linear', Axis = None, **kwargs):
        '''
        Interpolate missing or abnormal values.
    
        Parameters
        ----------
        Data: list, tuple, Series, DataFrame or array. 
            Data to be filled.
    
        **Optional
        ----------
        FillValue = float or list. Default None.
            Flags missing values that need to be filled. Can be a number (float) or a list of numbers (list). 
    
            Note: 1. When FillValue is a list, all values in the list will be interpolated. 
            2. The original NAN, INF, strings that cannot be converted into numbers and other abnormal values 
            in the data will also be interpolated.
    
        Method = str. Default 'linear'.
            Interpolation method. Supported methods include: 
    
            'index', 'values', 'pad', 'nearest', 'zero', 'slinear', 'quadratic', 'cubic', 'spline',
            'barycentric', 'polynomial', 'from_derivatives', 'krogh', 'piecewise_polynomial','pchip', 'akima', 
            'cubicspline', 'linear'.
    
        Axis = int. Default None. 
            Axis used for data interpolation. By default (None), if the data is less than 3 dimensions, the first
            dimension is the axis; if the data is higher than 3 dimensions, the penultimate dimension is the axis.
    
        **kwargs. Additional arguments to pass to the interpolation function.
            For example: Method is 'polynomial' or 'spline', you need to set order (order), the default order is 3.
    
        Returns
        ----------
        Type: Series, DataFrame returns the input type; list, tuple, array returns an array.
    
        '''
        return _pp.FillNoData(Data, FillValue = FillValue, Method = Method, Axis = Axis, **kwargs)

@_InitAPIClass
class Smooth:
    '''Data smoothing tools!'''
    def SavitzkyGolay(Data, WindowSize = 3, Times = 1, EdgeMode = 'interp', Polyorder = 2, Delta = 1, Axis = 0):
        '''
        Data smoothing based on Savitzky-Golay method.

        Parameters
        ----------
        Data: array.
            Data that needs smoothing.
            
        **Optional
        ----------
        WindowSize = int. Default 3. 
            Smoothing window size. Must be a positive odd number.
    
        Times = int. Default 1. 
            Smoothing times.
    
        EdgeMode = str. Default 'interp'.
            Edge data processing methods. Supported methods include: 
    
            'nearest', 'mirror', 'interp', 'wrap'.

        Polyorder = int. Default 2. 
            Smoothing polynomial order. 

        Delta = float. Default 1. 
            The sample spacing at which the filter will be applied.            

        Axis = int. Default 0. 
            The axis to use for data smoothing.
            
        Returns
        ----------
        Type: array.
        
        '''

        SmoothM = _sig.Smooth(Data, WindowSize, Times, EdgeMode, Axis)
        Result = SmoothM.SavitzkyGolay(Polyorder, Delta)
        
        return Result

    def MovingAverage(Data, WindowSize = 3, Times = 1, EdgeMode = 'interp', Axis = 0):
        '''
        Data smoothing based on moving average method.

        Parameters
        ----------
        Data: array.
            Data that needs smoothing.
            
        **Optional
        ----------
        WindowSize = int. Default 3. 
            Smoothing window size. Must be a positive odd number.
    
        Times = int. Default 1. 
            Smoothing times.
    
        EdgeMode = str. Default 'interp'.
            Edge data processing methods. Supported methods include: 
    
            'nearest', 'mirror', 'interp', 'wrap'.

        Axis = int. Default 0. 
            The axis to use for data smoothing. 
            
        Returns
        ----------
        Type: array.
        
        '''
        SmoothM = _sig.Smooth(Data, WindowSize, Times, EdgeMode, Axis)
        Result = SmoothM.MovingAverage()
       
        return Result

@_InitAPIClass
class Evaluation:
    '''Data evaluation tools!'''

    def RMSE(Measure, Simulation, Axis = 0):
        '''
        RMSE.

        Parameters
        ----------
        Measure: array.
            Measured data.
    
        Simulation: array.
            Simulation data.
            
        **Optional
        ----------
        Axis = int. Default 0. 
            The axis to use for calculations.
            
        Returns
        ----------
        Type: array.
        
        '''
        EvaluationM = _mt.Evaluation(Measure, Simulation, Axis)
        Result = EvaluationM.RMSE()

        return Result

    def NRMSE(Measure, Simulation, Axis = 0):
        '''
        NRMSE.
        
        Parameters
        ----------
        Measure: array.
            Measured data.
    
        Simulation: array.
            Simulation data.
            
        **Optional
        ----------
        Axis = int. Default 0. 
            The axis to use for calculations.
            
        Returns
        ----------
        Type: array.        

        '''
        EvaluationM = _mt.Evaluation(Measure, Simulation, Axis)
        Result = EvaluationM.NRMSE()

        return Result

    def D(Measure, Simulation, Axis = 0):
        '''
        D index.
        
        Parameters
        ----------
        Measure: array.
            Measured data.
    
        Simulation: array.
            Simulation data.
            
        **Optional
        ----------
        Axis = int. Default 0. 
            The axis to use for calculations.
            
        Returns
        ----------
        Type: array.           
        
        '''
        
        EvaluationM = _mt.Evaluation(Measure, Simulation, Axis)
        Result = EvaluationM.D()

        return Result

    def CORR(Measure, Simulation, Method = 'pearson', Axis = 0):
        '''
        Correlation coefficient and significance.
        
        Parameters
        ----------
        Measure: array.
            Measured data.
    
        Simulation: array.
            Simulation data.
            
        **Optional
        ----------
        Method = str. Default 'pearson'. 
            Supported methods include: 'pearson', 'kendall', 'spearman'.
            
        Axis = int. Default 0. 
            The axis to use for calculations.
            
        Returns
        ----------
        Type: namedtuple.
        
        '''
        
        EvaluationM = _mt.Evaluation(Measure, Simulation, Axis)
        Result = EvaluationM.CORR(Method)

        return Result
  
    def R2(Measure, Simulation, Axis = 0):
        '''
        R2.
        
        Parameters
        ----------
        Measure: array.
            Measured data.
    
        Simulation: array.
            Simulation data.
            
        **Optional
        ----------
        Axis = int. Default 0. 
            The axis to use for calculations.
            
        Returns
        ----------
        Type: array.  
        
        '''
        EvaluationM = _mt.Evaluation(Measure, Simulation, Axis)
        Result = EvaluationM.R2()

        return Result

    def MaxAE(Measure, Simulation, Axis):
        '''
        Maximum absolute error.
        
        Parameters
        ----------
        Measure: array.
            Measured data.
    
        Simulation: array.
            Simulation data.
            
        **Optional
        ----------
        Axis = int. Default 0. 
            The axis to use for calculations.
            
        Returns
        ----------
        Type: array.          

        '''
        EvaluationM = _mt.Evaluation(Measure, Simulation, Axis)
        Result = EvaluationM.MaxAE()

        return Result

@_InitAPIClass
class Kernel:
    '''Kernel computing tools.'''
    def Aggregate(Data, KernelSize = 3, NoData = None, Axis = None, Method = 'Max'):
        '''
        Aggregate array.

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
            Calculation axis. Automatically expand to all axis by default (None).
        
        Method = str. Default 'Max'. 
            Aggregation method. Indicate how the value of each output cell is determined. 
            Supported methods include:
        
            'Mean', 'Max', 'Min', 'Sum', 'Median'.
            
        Returns
        ----------
        Type: array.
               
        '''
        
        return _kn.KOperation(Data, KernelSize, NoData, Axis).Aggregate(Method)
    
    
    def GeneralFilter(Data, KernelSize = 3, NoData = None, Axis = None, EdgeEXPMode = 'Edge', Method = 'Mean'):
        '''
        Apply a general filter to an array.

        Parameters
        ----------
        Data: array.
            Data to be calculated.

        **Optional
        ----------
        KernelSize = int. Default 3. 
            Filter kernel size.
        
        NoData = float. Default None. 
            Invalid value in input array. This value will not participate in the aggregation 
            calculation and is automatically set by default (None).
        
        Axis = int or list. Default None. 
            Calculation axis. Automatically expand to all axis by default (None).
        
        EdgeEXPMode = str or float. Default 'Edge'. 
        
            Edge data scaling method. Supported methods include:
        
            'Edge', 'Linear_Ramp', 'Maximum', 'Mean', 'Median', 'Minimum',            
            'Reflect', 'Symmetric', 'Wrap', 'Empty'.
            
            *If the configuration is a constant, it will be extended with this constant.
            
        Method = str. Default 'Mean'. 
            Indicate how the value of each output cell is determined. Supported methods include:
        
            'Mean', 'Max', 'Min', 'Sum', 'Median'.
            
        Returns
        ----------
        Type: array.
               
        '''
        
        return _fl.FOperation(Data, KernelSize, NoData, Axis, EdgeEXPMode).GeneralFilter(Method)
    
    def GaussFilter(Data, KernelSize = 3, NoData = None, Axis = None, EdgeEXPMode = 'Edge', Sigma = 1, NSRange = 1):
        '''
        Apply a gaussian filter to an array.

        **Optional
        ----------
        KernelSize = int. Default 3. 
            Filter kernel size.
        
        NoData = float. Default None. 
            Invalid value in input array. This value will not participate in the aggregation 
            calculation and is automatically set by default (None).
        
        Axis = int or list. Default None. 
            Calculation axis. Automatically expand to all axis by default (None).
        
        EdgeEXPMode = str or float. Default 'Edge'. 
        
            Edge data scaling method. Edge value expansion ('Edge') is used by default. 
            Supported methods include:
        
            'Edge', 'Linear_Ramp', 'Maximum', 'Mean', 'Median', 'Minimum',            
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

@_InitAPIClass
class Stretch:
    '''Data stretching tools.'''
    def Percentage(Data, MinLabel = None, MaxLabel = None, IgnoreValue = None, MinPER = 5, MaxPER = 95):
        '''
        Truncates the array based on the percentage interval entered.
        Then stretch it to the specified range.

        Parameters
        ----------
        Data: array.
            The data to be stretched.

        **Optional
        ----------
        MinLabel = float or None. Default None. 
            Minimum value after stretching. Default(None) is the minimum value of the input data(ignore IgnoreValue).
        
        MaxLabel = float or None. Default None. 
            Maximum value after stretching. Default(None) is the maximum value of the input data(ignore IgnoreValue).

        IgnoreValue = float or None. Default None.
            The value that is not involved in the calculation.

        MinPER = float. Default 5.
            Specify the percentage of the low values to exclude from the stretch, which must be between 0 and 100.

        MaxPER = float. Default 5.
            Specify the percentage of the high values to exclude from the stretch, which must be between 0 and 100.

        Returns
        ----------
        Type: array.
            
        '''

        return _eh.Stretch(Data, MinLabel, MaxLabel, IgnoreValue).Percentage(MinPER, MaxPER)


    def STD(Data, MinLabel = None, MaxLabel = None, IgnoreValue = None, NUMofSTD = 2):
        '''
        Standard deviation stretch. This method is used to emphasize how much feature values vary from the mean value;
        it is best when used on normally distributed data.

        Parameters
        ----------
        Data: array.
            The data to be stretched.

        **Optional
        ----------
        MinLabel = float or None. Default None. 
            Minimum value after stretching. Default(None) is the minimum value of the input data(ignore IgnoreValue).
        
        MaxLabel = float or None. Default None. 
            Maximum value after stretching. Default(None) is the maximum value of the input data(ignore IgnoreValue).

        IgnoreValue = float or None. Default None.
            The value that is not involved in the calculation.

        NUMofSTD = float. Default 2.
            Number of standard deviation.

        Returns
        ----------
        Type: array.
            
        '''

        return _eh.Stretch(Data, MinLabel, MaxLabel, IgnoreValue).STD(NUMofSTD)

    def MaxMin(Data, MinLabel = None, MaxLabel = None, IgnoreValue = None, MinV = None, MaxV = None):
        '''
        Use linear stretching with the minimum and maximum output pixel values as the endpoints of the histogram.

        Parameters
        ----------
        Data: array.
            The data to be stretched.

        **Optional
        ----------
        MinLabel = float or None. Default None. 
            Minimum value after stretching. Default(None) is the minimum value of the input data(ignore IgnoreValue).
        
        MaxLabel = float or None. Default None. 
            Maximum value after stretching. Default(None) is the maximum value of the input data(ignore IgnoreValue).

        IgnoreValue = float or None. Default None.
            The value that is not involved in the calculation.

        MinV = float or None. Default None.
            Minimum value. Default(None) is the minimum value of the input data(ignore IgnoreValue).

        MaxV = float or None. Default None.
            Maximum value. Default(None) is the minimum value of the input data(ignore IgnoreValue).

        Returns
        ----------
        Type: array.
            
        '''

        return _eh.Stretch(Data, MinLabel, MaxLabel, IgnoreValue).MaxMin(MinV, MaxV)
    

    def HistEqualize(Data, MinLabel = None, MaxLabel = None, IgnoreValue = None, Bins = 256):
        '''
        Apply non-linear contrast stretching, where the values are distributed within the bit depth range.

        Parameters
        ----------
        Data: array.
            The data to be stretched.

        **Optional
        ----------
        MinLabel = float or None. Default None. 
            Minimum value after stretching. Default(None) is the minimum value of the input data(ignore IgnoreValue).
        
        MaxLabel = float or None. Default None. 
            Maximum value after stretching. Default(None) is the maximum value of the input data(ignore IgnoreValue).

        IgnoreValue = float or None. Default None.
            The value that is not involved in the calculation.

        Bins = int. Default 256.
            Number of histogram bins.

        Returns
        ----------
        Type: array.
            
        '''

        return _eh.Stretch(Data, MinLabel, MaxLabel, IgnoreValue).HistEqualize(Bins)

@_InitAPIClass
class Correction:
    '''Data correction tools.'''
    def Gamma(Data, Constant = 1, IgnoreValue = None, GammaV = 1):
        '''
        Gamma transform.
        Reference equation: Out = Constant * ((Data - Min) / RangeV) ** GammaV) * RangeV.

        Parameters
        ----------
        Data: array.
            The data to be corrected.

        **Optional
        ----------
        Constant = float. Default 1. 
            The constant term of the correction factor.

        IgnoreValue = float or None. Default None.
            The value that is not involved in the calculation.
            
        GammaV = float. Default 1.
            Gamma value.

        **Note
        ----------
        If the input data type is uint8, the data will be transformed between 0 ~ 255.
        Otherwise, it will transform between the maximum and minimum values of the input array.

        Returns
        ----------
        Type: array.
        

        '''
        return _eh.Correction(Data, Constant, IgnoreValue).Gamma(GammaV)

    def Log(Data, Constant = 1, IgnoreValue = None, Inverse = False):
        '''
        Logarithmic transformation.
        Reference equation: Out = log2(1 + (Data - Min) / RangeV) * RangeV * Constant.

        Parameters
        ----------
        Data: array.
            The data to be corrected.

        **Optional
        ----------
        Constant = float. Default 1. 
            The constant term of the correction factor.

        IgnoreValue = float or None. Default None.
            The value that is not involved in the calculation.
            
        Inverse = bool. Default False.
            Whether to perform the inverse change.

        Returns
        ----------
        Type: array.
        

        '''
        return _eh.Correction(Data, Constant, IgnoreValue).Log(Inverse)

    def Sigmoid(Data, Constant = 1, IgnoreValue = None, Inverse = False, Cutoff = 0.5):
        '''
        S-shaped curve function transformation.
        Reference equation: Out = 1 / (1 + exp(Constant * (Cutoff - (Data - Min) / RangeV))) * RangeV.

        Parameters
        ----------
        Data: array.
            The data to be corrected.

        **Optional
        ----------
        Constant = float. Default 1. 
            The constant term of the correction factor.

        IgnoreValue = float or None. Default None.
            The value that is not involved in the calculation.
            
        Inverse = bool. Default False.
            Whether to perform the inverse change.

        Cutoff = bool. Default 0.5.
            The intercept point of the S-curve. The default is the midpoint (0.5).

        Returns
        ----------
        Type: array.
        

        '''
        return _eh.Correction(Data, Constant, IgnoreValue).Sigmoid(Inverse, Cutoff)
