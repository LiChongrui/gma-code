# -*- coding: utf-8 -*-

from .algos.spmis import meatran as _mt
from .algos.spmis import interpolate as _inp
from .algos.core.utils import _InitAPIClass 

@_InitAPIClass
class Query:
    '''Spatial coordinate point query tools.'''
    def TRANCoordinate(Points, InProjection = 'WGS84', OutProjection = 'EPSG:4490'):
        '''
        Transform the coordinates of the input point to the coordinates of the target coordinate system.
    
        Parameters
        ----------
        Points: list, tuple or array.
            The X (longitude), Y (latitude) coordinates (and Z (elevation), if any) of the point 
            (or multiple points) to be transformed.
    
            For example: Points = [(130.1, 45.2), (131.5, 40.2)]
    
        **Optional
        ----------
        InProjection = str or int. Default 'WGS84'.
            The data coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters.
    
        OutProjection = str or int. Default 'EPSG:4490'.
            The data coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters.
    
        Returns
        ----------
        Type：array.
    
        '''
    
        return _mt.Miscellaneous(Points, InProjection).TRANCoordinate(OutProjection)

    def CALDistance(Points, Projection = 'WGS84', Unit = 'meter'):
        '''
        Calculate the distance between two or more input points.
    
        Parameters
        ----------
        Points: list, tuple or array.
            The X (longitude), Y (latitude) coordinates of two points (or multiple points) for 
            which distances need to be calculated. 
    
            For example: Points = [(130.1, 45.2), (131.5, 40.2)]
            
        **Optional
        ----------
        Projection = str or int. Default 'WGS84'.
            The data coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters.
    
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
        Calculate the area of the polygon formed by the input multipoints.
    
        Parameters
        ----------
        Points: list, tuple or array.
            The X (longitude), Y (latitude) coordinates of the vertices of the polygon 
            need to be calculated.
    
            For example: Points = [(130.1, 45.2), (131.5, 40.2), (131.5, 45.2)]
    
        **Optional
        ----------
        Projection = str or int. Default 'WGS84'.
            The data coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters.
    
        Unit = str. Default 'square meter'.
            The unit in which to calculate the area result.
            
            Other supported units: 'square meter', 'square millimeter', 'square centimeter',
            'square decimeter', 'square kilometers', 'hectare', 'acre', 'mu'.
    
        Returns
        ----------
        Type：array.
    
        '''
    
        return _mt.Miscellaneous(Points, Projection).CALArea(Unit = Unit)

@_InitAPIClass
class Interpolate:
    '''Spatial interpolation tools.'''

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
        
        InProjection = str or int. Default 'WGS84'.
            The data coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters.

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
            
        Weights = float or list. 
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
        
        InProjection = str or int. Default 'WGS84'.
            The data coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters.
        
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
            Kriging method. Include 'Ordinary' or 'Universal'. 
        
        **Other parameters(Effective when VariogramParameters = None)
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
                            SearchRadius, KMethod,**kwargs).Execute()
    
    
    
    
