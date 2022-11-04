# -*- coding: utf-8 -*-

from .algorithm.spmis import meatran as _mt
from .algorithm.spmis import interpolate as _inp


def TRANCoordinate(Points, InProjection = 'WGS84', OutProjection = 'EPSG:4490'):
    '''
    Convert the coordinates of the input single point or multiple points to the coordinates 
    in the target coordinate system.

    Parameters
    ----------
    Points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates (and Z (elevation), if any) of the point 
        (or multiple points) to be transformed.

        For example： Points = [(130.1, 45.2), (131.5, 40.2)]

    **Optional
    ----------
    InProjection = str. Default 'WGS84'.
        The input coordinate system. (EPSG, wkb, or coordinate system name, etc.)

    OutProjection = str. Default 'EPSG:4490'.
        The output coordinate system. (EPSG, wkb, or coordinate system name, etc.)

    Returns
    ----------
    Type：array.

    '''

    return _mt.Miscellaneous(Points, InProjection).TRANCoordinate(OutProjection)

def CALDistance(Points, Projection = 'WGS84', Unit = 'meter'):
    '''
    Calculates the total distance between the input two or more points connected in sequence.

    Parameters
    ----------
    Points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates of two points (or multiple points) for 
        which distances need to be calculated. 

        For example: Points = [(130.1, 45.2), (131.5, 40.2)]
        
    **Optional
    ----------
    Projection = str. Default 'WGS84'.
        The input coordinate system. (EPSG, wkb, or coordinate system name, etc.)

    Unit = str. Default 'meter'.
        The unit in which to calculate the distance result.

        Other supported units: 'decimeter', 'centimeter', 'millimeter', 'micron', 'picometer',
        'fermi', 'kilometer', 'inch', 'foot', 'yard', 'mile', 'mil', 'point', 'survey foot',
        'survey mile', 'nautical mile', 'angstrom', 'astronomical unit', 'light year', 'parsec'.

    Returns
    ----------
    Type：array.

    '''

    return _mt.Miscellaneous(Points, Projection).CALDistance(Unit = Unit)


def CALArea(Points, Projection = 'WGS84', Unit = 'square meter'):
    '''
    Calculates the area of the polygon formed by the input multipoints.

    Parameters
    ----------
    Points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates of the vertices of the polygon 
        need to be calculated.

        For example: Points = [(130.1, 45.2), (131.5, 40.2), (131.5, 45.2)]

    **Optional
    ----------
    Projection = str. Default 'WGS84'.
        The input coordinate system. (EPSG, wkb, or coordinate system name, etc.)

    Unit = str。Default 'square meter'.
        The unit in which to calculate the area result.
        
        Other supported units: 'square meter', 'square millimeter', 'square centimeter',
        'square decimeter', 'square kilometers', 'hectare', 'acre', 'mu'.

    Returns
    ----------
    Type：array.

    '''

    return _mt.Miscellaneous(Points, Projection).CALArea(Unit = Unit)


class Interpolate:

    def IDW(Points, Values, Boundary = None, Resolution = None, Power = 2.0, SearchRadius = 12, InProjection = 'WGS84'):
        '''
        Use IDW method to interpolate points into a 2D array.

        Parameters
        ----------
        Points: list, tuple or array.
            Interpolate point X (longitude), Y (latitude) coordinates. There must be at least
            4 coordinate points.

            For example: Points = [(122.52, 52.97), (124.72, 52.35), (124.4, 51.67), (126.63, 51.73)]

        Values: array.
            The data value corresponding to the coordinate point, which is the same as the number 
            of Points.

        **Optional
        ----------
        Boundary = tuple. Default None.
            The four boundaries of the interpolation result are the minimum longitude (left), 
            the minimum latitude (bottom), the maximum longitude (right), and the maximum 
            latitude (top). The default (None) is to extract the range from the input coordinate points.

        Resolution = float. Default None.
            The resolution of the interpolation result. The default (None) is 1/10 of the minimum 
            Boundary longitude and latitude difference.

        Power = float. Default 2.0.
            Distance exponent (power). Used to control the saliency of points around the interpolation.

        SearchRadius = int. Default 12.
            Specifies the number of nearest input sample points to use to perform interpolation.
        
        InProjection = str. Default 'WGS84'.
            The input coordinate system. (EPSG, wkb, or coordinate system name, etc.)

        Returns
        ----------
        Type: namedtuple. Contains data (Data) and affine transformation (Transform).

        References
        ----------
        [1] Philip, G. M., and D. F. Watson. A Precise Method for Determining Contoured Surfaces.
        Australian Petroleum Exploration Association Journal 22: 205–212. 1982.

        [2] Watson, D. F., and G. M. Philip. A Refinement of Inverse Distance Weighted Interpolation.
        Geoprocessing 2:315–327. 1985.

        '''

        return _inp.IPolate(Points, Values, Boundary, Resolution, InProjection).IDW(Power, SearchRadius)
    
    def NaturalNeighbor(Points, Values, Resolution = None):
        '''
        Use Natural Neighbor method to interpolate points into a 2D array.

        Parameters
        ----------
        Points: list, tuple or array.
            Interpolate point X (longitude), Y (latitude) coordinates. There must be at least
            4 coordinate points.

            For example: Points = [(122.52, 52.97), (124.72, 52.35), (124.4, 51.67), (126.63, 51.73)]

        Values: array.
            The data value corresponding to the coordinate point, which is the same as the number 
            of Points.

        **Optional
        ----------
        Resolution = float. Default None.
            The resolution of the interpolation result. The default (None) is 1/10 of the minimum 
            Boundary longitude and latitude difference.
            
        Returns
        ----------
        Type: namedtuple. Contains data (Data) and affine transformation (Transform).

        References
        ----------
        [1] Sibson, R. (1981). A brief description of natural neighbor interpolation (Chapter 2). 
        In V. Barnett (ed.). Interpolating Multivariate Data. Chichester: John Wiley. pp. 21–36.
        
        [2] V.V. Belikov; V.D. Ivanov; V.K. Kontorovich; S.A. Korytnik; A.Y. Semenov (1997). 
        The non-Sibsonian interpolation: A new method of interpolation of the values of a 
        function on an arbitrary set of points. Computational mathematics and mathematical physics. 37 (1): 9–15.
        
        [3] N.H. Christ; R. Friedberg, R.; T.D. Lee (1982). Weights of links and plaquettes 
        in a random lattice. Nuclear Physics B. 210 (3): 337–346.

        '''

        return _inp.IPolate(Points, Values, Resolution = Resolution).NaturalNeighbor()    
    
    def Trend(Points, Values, Boundary = None, Resolution = None, Order = 1):
        '''
        Use Trend method (Global Polynomial Interpolation) to interpolate points into a 2D array.

        Parameters
        ----------
        Points: list, tuple or array.
            Interpolate point X (longitude), Y (latitude) coordinates. There must be at least
            4 coordinate points.

            For example: Points = [(122.52, 52.97), (124.72, 52.35), (124.4, 51.67), (126.63, 51.73)]

        Values: array.
            The data value corresponding to the coordinate point, which is the same as the number 
            of Points.

        **Optional
        ----------
        Boundary = tuple. Default None.
            The four boundaries of the interpolation result are the minimum longitude (left), 
            the minimum latitude (bottom), the maximum longitude (right), and the maximum 
            latitude (top). The default (None) is to extract the range from the input coordinate points.

        Resolution = float. Default None.
            The resolution of the interpolation result. The default (None) is 1/10 of the minimum 
            Boundary longitude and latitude difference.
            
        Order = int. Default 1.
            Polynomial order.

        Returns
        ----------
        Type: namedtuple. Contains data (Data), affine transformation (Transform) and the estimated 
        covariance (PCOV) of the polynomial coefficients.

        '''

        return _inp.IPolate(Points, Values, Boundary, Resolution).Trend(Order) 
    
    def BSpline(Points, Values, Boundary = None, Resolution = None, Weights = 0.1):
        '''
        Use B-Spline method to interpolate points into a 2D array.

        Parameters
        ----------
        Points: list, tuple or array.
            Interpolate point X (longitude), Y (latitude) coordinates. There must be at least
            4 coordinate points.

            For example: Points = [(122.52, 52.97), (124.72, 52.35), (124.4, 51.67), (126.63, 51.73)]

        Values: array.
            The data value corresponding to the coordinate point, which is the same as the number 
            of Points.

        **Optional
        ----------
        Boundary = tuple. Default None.
            The four boundaries of the interpolation result are the minimum longitude (left), 
            the minimum latitude (bottom), the maximum longitude (right), and the maximum 
            latitude (top). The default (None) is to extract the range from the input coordinate points.

        Resolution = float. Default None.
            The resolution of the interpolation result. The default (None) is 1/10 of the minimum 
            Boundary longitude and latitude difference.
            
        Weights = float or list。
            Rank-1 array of weights.

        Returns
        ----------
        Type: namedtuple. Contains data (Data) and affine transformation (Transform).

        References
        ----------
        [1] Dierckx P. An algorithm for surface fitting with spline functions Ima J. Numer. Anal. 1 (1981) 267-283.

        [2] Dierckx P. An algorithm for surface fitting with spline functions report tw50, Dept. Computer Science,K.U.Leuven, 1980.

        [3] Dierckx P. Curve and surface fitting with splines, Monographs on Numerical Analysis, Oxford University Press, 1993.

        '''

        return _inp.IPolate(Points, Values, Boundary, Resolution).BSpline(Weights)     
    
    def Kriging(Points, Values, Boundary = None, Resolution = None, SearchRadius = 12, InProjection = 'WGS84',
                VariogramModel = 'Linear', VariogramParameters = None, KMethod = 'Ordinary', **kwargs):
        '''
        Use Ordinary Kriging or Universal Kriging method to interpolate points into a 2D array.

        Parameters
        ----------
        Points: list, tuple or array.
            Interpolate point X (longitude), Y (latitude) coordinates. There must be at least
            4 coordinate points.

            For example: Points = [(122.52, 52.97), (124.72, 52.35), (124.4, 51.67), (126.63, 51.73)]

        Values: array.
            The data value corresponding to the coordinate point, which is the same as the number 
            of Points.

        **Optional
        ----------
        Boundary = tuple. Default None.
            The four boundaries of the interpolation result are the minimum longitude (left), 
            the minimum latitude (bottom), the maximum longitude (right), and the maximum 
            latitude (top). The default (None) is to extract the range from the input coordinate points.

        Resolution = float. Default None.
            The resolution of the interpolation result. The default (None) is 1/10 of the minimum 
            Boundary longitude and latitude difference.
            
        SearchRadius = int. Default 12.
            Specifies the number of nearest input sample points to use to perform interpolation. 
        
        InProjection = str. Default 'WGS84'.
            The input coordinate system. (EPSG, wkb, or coordinate system name, etc.)
        
        VariogramModel = str. Default 'Linear'.
            Semivariogram model.
        
        VariogramParameters = dict. Default None.
            Semivariate model parameters. By default, the least squares method is used to automatically
            calculate the variogram model parameters (None).
        
            Supported models and configurable parameters include:
            
                'Linear': 'Slope', 'Nugget'
                 
                'Power': 'Scale', 'Exponent', 'Nugget'
                 
                'Gaussian': 'PSill', 'Range', 'Nugget'
                     
                'Spherical': 'PSill', 'Range', 'Nugget'
                     
                'Exponential': 'PSill', 'Range', 'Nugget'
                     
                'HoleEffect': 'PSill', 'Range', 'Nugget'
                
        KMethod = str. Default 'Ordinary'.
            Kriging method. Include 'Ordinary' or 'Universal'. Configuration errors are fixed as' Ordinary'.
        
        ** Other parameters(Effective when VariogramParameters = None)
        ----------        
        NLags = int. Default 6.
            The mean number of bins for the semivariogram. 
        
        Weight = bool. Default False.
            Specifies whether the semivariance for smaller lags should be weighted.

        Returns
        ----------
        Type: namedtuple. Contains data (Data),  variance at specified grid points or at the specified set of 
        points (SigmaSQ) and affine transformation (Transform).

        References
        ----------
        [1] P.K. Kitanidis, Introduction to Geostatistcs: Applications in Hydrogeology, Cambridge University Press, 1997(p272).

        [2] N. Cressie, Statistics for spatial data, Wiley Series in Probability and Statistics, 1993(p137).

        '''

        return _inp.Kriging(Points, Values, Boundary, Resolution, InProjection, VariogramModel, VariogramParameters,
                            **kwargs).Execute(SearchRadius, KMethod)
    
    
    
    
