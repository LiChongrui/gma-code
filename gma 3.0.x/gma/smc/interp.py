# -*- coding: utf-8 -*-
'''
Spatial interpolation; the public layer keeps the algorithm classes and a thin wrapper
that predicts the whole area.
'''

from .._algos.spmis import interp as _ip


def b_spline(points, values, bounds = None, resolution = None, crs = None,
             weights = 0.1, **kwargs):
    '''
    Use B-Spline method to interpolate points into a 2D array.

    Parameters
    ----------
    points: list, tuple or array.
        Interpolate point X (longitude), Y (latitude) coordinates. There must be at
        least 4 coordinate points.

    values: array.
        The data value corresponding to the coordinate point, which is the same as the
        number of points.

    Optional
    --------
    bounds = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude
        (left), the minimum latitude (bottom), the maximum longitude (right), and the
        maximum latitude (top). The default (None) is to extract the range from the
        input coordinate points.

    resolution = float. Default None.
        The resolution of the interpolation result. The default (None) is 1/10 of the
        minimum bounds X and Y difference.

    crs = str, int or CoordinateReferenceSystem. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem. In spherical mode the points are
        projected onto a local equal-area tangent plane centered on the input points
        before the spline is fitted, the same geometry as Natural Neighbor.

    weights = float or list. Default 0.1.
        Rank-1 array of weights, one per data point.

    **kwargs
        Additional keyword arguments, passed unchanged to scipy.interpolate.bisplrep
        (e.g., s, kx, ky, nxest, nyest). The weights and the spline degrees ('w', 'kx',
        'ky') are filled by the method itself when they are not given here.

    Returns
    --------
    namedtuple
        Contains data (data) and affine transformation (geo_transform).

    Note
    --------
    On a geographic CRS the points are projected onto a local equal-area tangent plane
    centered on the input points before the spline is fitted. Fewer than (kx + 1) * (ky
    + 1) points raise an error. The weights and the spline degrees are filled by the
    method when they are not given.

    References
    ----------
    [1] Dierckx P. An algorithm for surface fitting with spline functions Ima J. Numer.
    Anal. 1 (1981) 267-283.

    [2] Dierckx P. An algorithm for surface fitting with spline functions report tw50,
    Dept. Computer Science,K.U.Leuven, 1980.

    [3] Dierckx P. Curve and surface fitting with splines, Monographs on Numerical
    Analysis, Oxford University Press, 1993.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.smc import interp

    >>> sites = sample_data.get('sites')
    >>> pts = list(zip(sites.data['x'], sites.data['y']))
    >>> pr = list(sites.data['pr'])
    >>> extent = (584000, 4371000, 588000, 4374600)
    >>> grid = interp.b_spline(pts, pr, bounds = extent,
    ...                        resolution = 10, crs = 'EPSG:32646')
    >>> print(grid.data.shape)
    (360, 400)
    >>> print(grid.data[180, 200:203].round(1))
    [258.4 258.3 258.2]
    '''

    return _ip.BSpline(points, values, crs, weights, **kwargs).predict_region(bounds,
        resolution)


def idw(points, values, bounds = None, resolution = None, crs = None,
        n_neighbors = 12, power = 2, **kwargs):
    '''
    Use IDW method to interpolate points into a 2D array.

    Parameters
    ----------
    points: list, tuple or array.
        Interpolate point X (longitude), Y (latitude) coordinates. There must be at
        least 4 coordinate points.

    values: array.
        The data value corresponding to the coordinate point, which is the same as the
        number of points.

    Optional
    --------
    bounds = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude
        (left), the minimum latitude (bottom), the maximum longitude (right), and the
        maximum latitude (top). The default (None) is to extract the range from the
        input coordinate points.

    resolution = float. Default None.
        The resolution of the interpolation result. The default (None) is 1/10 of the
        minimum bounds X and Y difference.

    crs = str, int or CoordinateReferenceSystem. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem.

    n_neighbors = int. Default 12.
        Specifies the number of nearest input sample points to use to perform
        interpolation. It is silently capped at the number of input points.

    power = int or float. Default 2.
        The power of the inverse distance weighting.

    **kwargs
        Additional keyword arguments, passed unchanged to scipy.spatial.cKDTree.query
        (e.g., workers, distance_upper_bound, eps, p). Grid points with no sample inside
        distance_upper_bound are returned as NaN.

    Returns
    --------
    namedtuple
        Contains data (data) and affine transformation (geo_transform).

    Note
    --------
    Neighbors are found with cKDTree. A grid point whose neighbors all lie beyond
    distance_upper_bound, or whose weights all vanish, is set to NaN; the distance to a
    coincident sample is replaced by env.Interp['idw.zero_distance'] so the weight stays
    finite.

    References
    ----------
    [1] Philip, G. M., and D. F. Watson. A Precise Method for Determining Contoured
    Surfaces. Australian Petroleum Exploration Association Journal 22: 205-212. 1982.

    [2] Watson, D. F., and G. M. Philip. A Refinement of Inverse Distance Weighted
    Interpolation. Geoprocessing 2:315-327. 1985.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.smc import interp

    >>> sites = sample_data.get('sites')
    >>> pts = list(zip(sites.data['x'], sites.data['y']))
    >>> pr = list(sites.data['pr'])
    >>> extent = (584000, 4371000, 588000, 4374600)
    >>> grid = interp.idw(pts, pr, bounds = extent,
    ...                   resolution = 10, crs = 'EPSG:32646',
    ...                   power = 3)
    >>> print(grid.data.shape)
    (360, 400)
    >>> print(grid.data[180, 200:203].round(1))
    [257.2 257.3 257.4]
    '''

    return _ip.InverseDistanceWeighting(points, values, crs, n_neighbors, power,
                                        **kwargs).predict_region(bounds, resolution)


def kriging(points, values, bounds = None, resolution = None, crs = None,
            n_neighbors = 12, variogram_model = 'Linear', variogram_parameters = None,
            method = 'Ordinary', var_max_points = None, **kwargs):
    '''
    Interpolate points into a 2D array by ordinary or universal kriging.

    Parameters
    ----------
    points: list, tuple or array.
        Interpolate point X (longitude), Y (latitude) coordinates. There must be at
        least 4 coordinate points.

    values: array.
        The data value corresponding to the coordinate point, which is the same as the
        number of points.

    Optional
    --------
    bounds = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude
        (left), the minimum latitude (bottom), the maximum longitude (right), and the
        maximum latitude (top). The default (None) is to extract the range from the
        input coordinate points.

    resolution = float. Default None.
        The resolution of the interpolation result. The default (None) is 1/10 of the
        minimum bounds X and Y difference.

    crs = str, int or CoordinateReferenceSystem. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem.

    variogram_model = str. Default 'Linear'.
        Semivariogram model. Include 'Linear', 'Power', 'Gaussian', 'Spherical',
        'Exponential' or 'HoleEffect'.

    variogram_parameters = dict. Default None.
        Semivariogram model parameters. The default (None) fits them by least squares. A
        dict is required (a list is rejected), its keys are case-sensitive and must all
        be present; extra keys are rejected; the order is fixed by the model, not by the
        dict.

        Supported models and their parameters:

            'Linear': 'Slope' (slope per unit distance), 'Nugget'

            'Power': 'Scale', 'Exponent', 'Nugget'

            'Gaussian': 'PSill' (partial sill), 'Range', 'Nugget'

            'Spherical': 'PSill' (partial sill), 'Range', 'Nugget'

            'Exponential': 'PSill' (partial sill), 'Range', 'Nugget'

            'HoleEffect': 'PSill' (partial sill), 'Range', 'Nugget'

    n_neighbors = int. Default 12.
        Specifies the number of nearest input sample points to use to perform
        interpolation. It is silently capped at the number of input points.

    method = str. Default 'Ordinary'.
        Kriging method. Include 'Ordinary' or 'Universal'.

    var_max_points = int. Default None.
        Upper limit of sample points used to fit the experimental variogram. The default
        (None) uses all points.

    **kwargs
        Other parameters passed to the variogram fit.

    Returns
    --------
    namedtuple
        Contains data (data), variance at specified grid points or at the specified set
        of points (sigma_sq) and affine transformation (geo_transform).

    Note
    --------
    When variogram_parameters is None the parameters are fitted by least squares against
    the experimental variogram; var_max_points subsamples the points with a fixed seed.
    method='Universal' also returns sigma_sq, the kriging variance at each grid point.

    References
    ----------
    [1] P.K. Kitanidis, Introduction to Geostatistcs: Applications in Hydrogeology,
    Cambridge University Press, 1997(p272).

    [2] N. Cressie, Statistics for spatial data, Wiley Series in Probability and
    Statistics, 1993(p137).

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.smc import interp

    >>> sites = sample_data.get('sites')
    >>> pts = list(zip(sites.data['x'], sites.data['y']))
    >>> pr = list(sites.data['pr'])
    >>> extent = (584000, 4371000, 588000, 4374600)
    >>> grid = interp.kriging(pts, pr, bounds = extent,
    ...                       resolution = 10, crs = 'EPSG:32646',
    ...                       variogram_model = 'Spherical')
    >>> print(grid.data.shape)
    (360, 400)
    >>> print(grid.data[180, 200:203].round(1))
    [257.7 257.7 257.6]
    '''

    return _ip.interpolate_by(points, values, 'kriging', bounds, resolution, crs,
                              method = method, n_neighbors = n_neighbors,
                              variogram_model = variogram_model,
                              variogram_parameters = variogram_parameters,
                              var_max_points = var_max_points, **kwargs)


def natural_neighbor(points, values, bounds = None, resolution = None, crs = None):
    '''
    Use Natural Neighbor method to interpolate points into a 2D array.

    Parameters
    ----------
    points: list, tuple or array.
        Interpolate point X (longitude), Y (latitude) coordinates. There must be at
        least 3 non-collinear coordinate points.

    values: array.
        The data value corresponding to the coordinate point, which is the same as the
        number of points.

    Optional
    --------
    bounds = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude
        (left), the minimum latitude (bottom), the maximum longitude (right), and the
        maximum latitude (top). The default (None) is to extract the range from the
        input coordinate points.

    resolution = float. Default None.
        The resolution of the interpolation result. The default (None) is 1/10 of the
        minimum bounds X and Y difference.

    crs = str, int or CoordinateReferenceSystem. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem.

    Returns
    --------
    namedtuple
        Contains data (data) and affine transformation (geo_transform). Grid points
        outside the convex hull of the input points are set to NaN.

    Note
    --------
    On a geographic CRS the points are projected onto a local equal-area tangent plane
    centered on the input points, and the geometry is done on that plane. Points on
    degenerate triangles are also NaN.

    References
    ----------
    [1] Sibson, R. (1981). A brief description of natural neighbor interpolation
    (Chapter 2). In V. Barnett (ed.). Interpolating Multivariate Data. Chichester: John
    Wiley. pp. 21-36.

    [2] V.V. Belikov; V.D. Ivanov; V.K. Kontorovich; S.A. Korytnik; A.Y. Semenov (1997).
    The non-Sibsonian interpolation: A new method of interpolation of the values of a
    function on an arbitrary set of points. Computational mathematics and mathematical
    physics. 37 (1): 9-15.

    [3] N.H. Christ; R. Friedberg, R.; T.D. Lee (1982). weights of links and plaquettes
    in a random lattice. Nuclear Physics B. 210 (3): 337-346.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.smc import interp

    >>> sites = sample_data.get('sites')
    >>> pts = list(zip(sites.data['x'], sites.data['y']))
    >>> pr = list(sites.data['pr'])
    >>> grid = interp.natural_neighbor(pts, pr, resolution = 10,
    ...                                crs = 'EPSG:32646')
    >>> print(grid.data.shape)
    (312, 337)
    >>> print(grid.data[150, 160:163].round(1))
    [254.7 254.9 255. ]
    '''

    return _ip.NaturalNeighbor(points, values, crs).predict_region(bounds, resolution)


def nearest(points, values, bounds = None, resolution = None, crs = None, **kwargs):
    '''
    Use Nearest-neighbor method to interpolate points into a 2D array.

    Parameters
    ----------
    points: list, tuple or array.
        Interpolate point X (longitude), Y (latitude) coordinates. There must be at
        least 4 coordinate points.

    values: array.
        The data value corresponding to the coordinate point, which is the same as the
        number of points.

    Optional
    --------
    bounds = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude
        (left), the minimum latitude (bottom), the maximum longitude (right), and the
        maximum latitude (top). The default (None) is to extract the range from the
        input coordinate points.

    resolution = float. Default None.
        The resolution of the interpolation result. The default (None) is 1/10 of the
        minimum bounds X and Y difference.

    crs = str, int or CoordinateReferenceSystem. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem.

    **kwargs
        Additional keyword arguments, passed unchanged to scipy.spatial.cKDTree.query
        (e.g., workers, distance_upper_bound, eps, p). Grid points with no sample inside
        distance_upper_bound are returned as NaN.

    Returns
    --------
    namedtuple
        Contains data (data) and affine transformation (geo_transform).

    Note
    --------
    The value of the nearest sample is returned unchanged, with no smoothing. Grid
    points with no sample inside distance_upper_bound are NaN; ties keep the sample with
    the smallest index.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.smc import interp

    >>> sites = sample_data.get('sites')
    >>> pts = list(zip(sites.data['x'], sites.data['y']))
    >>> pr = list(sites.data['pr'])
    >>> extent = (584000, 4371000, 588000, 4374600)
    >>> grid = interp.nearest(pts, pr, bounds = extent,
    ...                       resolution = 10, crs = 'EPSG:32646')
    >>> print(grid.data.shape)
    (360, 400)
    >>> print(grid.data[180, 200:203].round(1))
    [257.2 257.2 257.2]
    '''

    return _ip.Nearest(points, values, crs, **kwargs).predict_region(bounds, resolution)


def rbf(points, values, bounds = None, resolution = None, crs = None,
        kernel = 'thin_plate_spline', n_neighbors = 12, **kwargs):
    '''
    Use Radial Basis Function method to interpolate points into a 2D array.

    Parameters
    ----------
    points: list, tuple or array.
        Interpolate point X (longitude), Y (latitude) coordinates. There must be at
        least 4 coordinate points.

    values: array.
        The data value corresponding to the coordinate point, which is the same as the
        number of points.

    Optional
    --------
    bounds = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude
        (left), the minimum latitude (bottom), the maximum longitude (right), and the
        maximum latitude (top). The default (None) is to extract the range from the
        input coordinate points.

    resolution = float. Default None.
        The resolution of the interpolation result. The default (None) is 1/10 of the
        minimum bounds X and Y difference.

    crs = str, int or CoordinateReferenceSystem. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem.

    kernel = str. Default 'thin_plate_spline'.
        Type of RBF. This should be one of:

            'linear' : -r. 'thin_plate_spline' : r**2 * log(r). 'cubic' : r**3.
            'quintic' : -r**5. 'multiquadric' : -sqrt(1 + r**2). 'inverse_multiquadric'
            : 1/sqrt(1 + r**2). 'inverse_quadratic' : 1/(1 + r**2). 'gaussian' :
            exp(-r**2).

    n_neighbors = int. Default 12.
        The value of the interpolant at each evaluation point will be computed using
        only this many nearest data points. It is silently capped at the number of input
        points.

    **kwargs
        Additional keyword arguments, passed unchanged to
        scipy.interpolate.RBFInterpolator (e.g., degree, smoothing, neighbors, epsilon).

    Returns
    --------
    namedtuple
        Contains data (data) and affine transformation (geo_transform).

    Note
    --------
    On a geographic CRS both the samples and the prediction points are converted to 3D
    Cartesian coordinates on the mean-radius sphere. kernel, degree, smoothing and
    epsilon go to RBFInterpolator; the neighbor count is capped at the number of input
    points.

    References
    ----------
    [1] Fasshauer, G., 2007. Meshfree Approximation Methods with Matlab. World
    Scientific Publishing Co.

    [2] http://amadeus.math.iit.edu/~fass/603_ch3.pdf

    [3] Wahba, G., 1990. Spline Models for Observational Data. SIAM.

    [4] http://pages.stat.wisc.edu/~wahba/stat860public/lect/lect8/lect 8.pdf

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.smc import interp

    >>> sites = sample_data.get('sites')
    >>> pts = list(zip(sites.data['x'], sites.data['y']))
    >>> pr = list(sites.data['pr'])
    >>> extent = (584000, 4371000, 588000, 4374600)
    >>> grid = interp.rbf(pts, pr, bounds = extent,
    ...                   resolution = 10, crs = 'EPSG:32646',
    ...                   kernel = 'linear')
    >>> print(grid.data.shape)
    (360, 400)
    >>> print(grid.data[180, 200:203].round(1))
    [256.6 256.7 256.9]
    '''

    return _ip.RadialBasisFunction(points, values, crs, kernel, n_neighbors,
                                   **kwargs).predict_region(bounds, resolution)


def trend(points, values, bounds = None, resolution = None, order = 1, crs = None,
    **kwargs):
    '''
    Interpolate points into a 2D array by a global polynomial trend.

    Parameters
    ----------
    points: list, tuple or array.
        Interpolate point X (longitude), Y (latitude) coordinates. There must be at
        least as many coordinate points as the polynomial coefficients, which grows with
        order (3 for order 1, 6 for order 2).

    values: array.
        The data value corresponding to the coordinate point, which is the same as the
        number of points.

    Optional
    --------
    bounds = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude
        (left), the minimum latitude (bottom), the maximum longitude (right), and the
        maximum latitude (top). The default (None) is to extract the range from the
        input coordinate points.

    resolution = float. Default None.
        The resolution of the interpolation result. The default (None) is 1/10 of the
        minimum bounds X and Y difference.

    order = int. Default 1.
        Polynomial order. On a geographic (spherical) CRS the fit is done on 3D
        Cartesian coordinates, where terms of order 2 and above are linearly dependent
        (x**2 + y**2 + z**2 is constant), so order 1 is recommended there. Coefficients
        (and the returned covariance) follow total-degree order, with the constant term
        first and, within the same degree, lexicographic variable order. A rank
        deficient design matrix (too few points, or order 2 and above on a geographic
        CRS) issues a warning; the fit is then not unique.

    crs = str, int or CoordinateReferenceSystem. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem.

    **kwargs
        Reserved for call compatibility. The polynomial is linear in its coefficients,
        so it is solved by least squares and no optimizer arguments are used.

    Returns
    --------
    namedtuple
        Contains data (data), affine transformation (geo_transform) and the estimated
        covariance (pcov) of the polynomial coefficients. pcov is None when the number
        of points does not exceed the number of coefficients.

    Note
    --------
    The fit is global: one polynomial over the whole domain, with no local weighting and
    no extrapolation guard. A rank deficient design matrix issues a warning and the
    least-norm solution is used, which is not unique; pcov is None when the point count
    does not exceed the coefficient count.

    References
    ----------
    [1] K. Vugrin et al. Confidence region estimation techniques for nonlinear
    regression in groundwater flow: Three case studies. Water Resources Research, Vol.
    43, W03423, doi:10.1029/2005WR004804.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.smc import interp

    >>> sites = sample_data.get('sites')
    >>> pts = list(zip(sites.data['x'], sites.data['y']))
    >>> pr = list(sites.data['pr'])
    >>> extent = (584000, 4371000, 588000, 4374600)
    >>> grid = interp.trend(pts, pr, bounds = extent,
    ...                     resolution = 10, crs = 'EPSG:32646')
    >>> print(grid.data.shape)
    (360, 400)
    >>> print(grid.data[180, 200:203].round(1))
    [260.8 260.8 260.8]
    '''

    return _ip.Trend(points, values, crs, order, **kwargs).predict_region(bounds,
        resolution)


def anusplin(points, values, bounds = None, resolution = None, crs = None,
    cov_in = None, cov_out_ds = None, order = 2, n_knots = None, rho = None,
    rho0 = None, coord_scale = 'auto', x_transform = None, z_transform = None,
    se = False):
    '''
    Use ANUSPLIN thin plate spline method to interpolate points into a 2D array.

    Parameters
    ----------
    points: list, tuple or array.
        Interpolate point X (longitude), Y (latitude) coordinates. There must be at
        least 4 coordinate points.

    values: array.
        The data value corresponding to the coordinate point, which is the same as the
        number of points.

    Optional
    --------
    bounds = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude
        (left), the minimum latitude (bottom), the maximum longitude (right), and the
        maximum latitude (top). The default (None) is to extract the range from the
        input coordinate points.

    resolution = float. Default None.
        The resolution of the interpolation result. The default (None) is 1/10 of the
        minimum bounds X and Y difference.

    crs = str, int or CoordinateReferenceSystem. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem.

    cov_in = array. Default None.
        Covariate at each input point, one row per point and one column per covariate.
        When it is set, the fitted model is ``spline(lon, lat) + cov_in @ coefficient``.
        It is never sampled automatically; without it the model has no covariate.

    cov_out_ds = Dataset or list. Default None.
        Raster covariates used to sample the covariate at output points given as
        coordinates only. All bands of all Datasets are taken in order, so the band
        count must equal the number of covariate columns. CRS and geotransform come from
        each Dataset.

    order = int. Default 2.
        Thin plate spline order. The polynomial part contains all monomials with total
        degree below this order.

    n_knots = int. Default None.
        Number of spline knots. The default (None) reads ``anusplin.n_knots`` from the
        environment and falls back to 150. If the input has fewer points, all points are
        used.

    rho = float. Default None.
        Smoothing parameter, in the original coordinate units of the model. The default
        (None) minimizes GCV to select rho automatically. Planar coordinates keep their
        own units, geographic coordinates are taken on the unit sphere. The conversion
        to the scaled system used internally is handled by coord_scale.

    rho0 = float. Default None.
        Starting rho for GCV, in the original coordinate units. The default (None) reads
        ``anusplin.rho0_2d`` in planar mode or ``anusplin.rho0_3d`` in spherical mode
        from the environment, and falls back to 1.0 or 1e-3 respectively. In planar mode
        the default is that value taken in the scaled system, i.e. ``rho0 * L ** (2 *
        order - 2)`` in the original units.

    coord_scale = float or 'auto'. Default 'auto'.
        Characteristic length used to normalize the planar coordinates (``x / L``)
        before fitting. It only improves the conditioning of the thin plate system and
        does not change the surface: rho and rho0 are converted by ``L ** (2 * order -
        2)`` internally and the reported rho stays in the original units.

        - 'auto': the larger standard deviation of the input coordinates - positive
        number: fix L explicitly - 1: fit in the original coordinates

        Spherical mode is already on the unit sphere and ignores this argument.

    x_transform = int, tuple or None. Default None.
        Transform of the spline variables, given as ``(code, params)`` and applied to
        every coordinate column before fitting and to prediction points alike, so the
        surface is defined in the transformed coordinates:

        - 0, 7, 8: keep the values - 1: ``x / p0`` - 2: ``x * p0`` - 3: ``p0 * log(x +
        p1)`` - 4: ``sqrt(x)`` - 5: ``p0 * exp(p1 * x)`` - 6: ``p0 * asinh(x / p1)``

        Codes 1 and 2 take one parameter, codes 3, 5 and 6 take two. The default (None)
        is code 0.

    z_transform = int, tuple or None. Default None.
        Dependent-variable transform and its restore, given as ``(code, msr)``:

        - 0: keep the values - 1: fit ``log(value)``, restore ``exp(z)`` - 2: fit
        ``sqrt(value - msr)``, restore ``z ** 2 + msr``

        Prediction standard errors are scaled by the derivative of the restore. The
        default (None) is code 0.

    se = bool or str. Default False.
        Whether to compute the prediction standard error. False skips the variance solve
        and fills sigma with NaN, which is much faster for large grids.

        - False: do not compute sigma - True or 'observed': model variance plus data
        error variance - 'fitted': model variance only

    Returns
    --------
    namedtuple
        Contains data (data), prediction standard error (sigma), fitted smoothing
        parameter (rho), effective degrees of freedom (edf), number of knots (n_knots)
        and affine transformation (geo_transform).

    Note
    --------
    Knot count, GCV starting rho and the series truncation come from
    env.Interp['anusplin.*'] when they are not given. A geographic CRS fits with the
    spherical thin plate kernel on the unit sphere, a projected CRS with the planar
    kernel. se=False fills sigma with NaN without solving for the variance.

    References
    ----------
    [1] Hutchinson, M.F. ANUSPLIN Version 4.3 User Guide. Centre for Resource and
    Environmental Studies, Australian National University, 2000.

    [2] Wahba, G. Spline Models for Observational Data. SIAM, 1990.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.smc import interp

    >>> sites = sample_data.get('sites')
    >>> pts = list(zip(sites.data['x'], sites.data['y']))
    >>> pr = list(sites.data['pr'])
    >>> extent = (584000, 4371000, 588000, 4374600)
    >>> grid = interp.anusplin(pts, pr, bounds = extent,
    ...                        resolution = 10,
    ...                        crs = 'EPSG:32646', n_knots = 10)
    >>> print(grid.data.shape)
    (360, 400)
    >>> print(grid.data[180, 200:203].round(1))
    [257.9 257.8 257.7]
    '''

    return _ip.Anusplin(points, values, crs, cov_in, cov_out_ds, order, n_knots,
                        rho, rho0, coord_scale, x_transform, z_transform,
                        se).predict_region(bounds, resolution)
