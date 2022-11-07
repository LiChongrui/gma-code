
Preface
--------

For most scholars of geosciences or meteorology, data processing is a big project, which can take several hours or days of data processing. Without good tools or methods, it will be extremely difficult to analyze and research data with multiple time series (such as time series remote sensing data) and large-scale (such as nationwide), because data processing itself is very time-consuming and labor-intensive.

In order to solve these problems, gma (Geographic and Meteorological Analysis) encapsulates the data processing process (Depends on gdal, pandas, numpy et al.). 

Climate and meteorology (climet)
--------------------------------------

* SPEI: Standardized Precipitation Evapotranspiration Index.

* SPI: Standardized Precipitation Index.

* PAP: Precipitation Anomaly Percentage.

* MKMutationTest: Mutation test was performed on time series data based on Mann Kendall method.

* ET0.PenmanMonteith: The daily crop reference evapotranspiration is calculated based on penman Monteith method (FAO-56).

* ET0.Thornthwaite: The monthly potential evapotranspiration is calculated based on Thornthwaite (1948) method.

* ET0.Hargreaves: The daily potential evapotranspiration is calculated based on Hargreaves (1998) method.

* Other.DaylightHours: Calculates daylight hours (h) based on the method recommended by FAO-56.

* Other.Declination: Calculates declination (red) based on the method recommended by FAO-56.

* Other.HourAngle: Calculates hour angle based on the method recommended by FAO-56 (t).

* Other.RDBSunAndEarth: Calculates the sun earth relative distance (AU) based on the method recommended by FAO-56.

* Other.SolarRadiationFluxOA: Calculates the extraatmospheric solar radiation flux (MJ/m2) based on the method recommended by FAO-56.

Remote sensing index (rsvi)
----------------------------

* EVI: Enhanced Vegetation Index.

* NDBI: Normalized Difference Water Index.

* NDWI: Normalized Difference Water Index.

* NDVI: Normalized Difference Vegetation Index.

* TVDI: Temperature Vegetation Drought Index.

Mathematical Calculations (math)
-------------------------------------

* ToNumericArray: Force the input data to be converted into a numeric array, and the value that cannot be converted will be modified to nan.

* FillNoData: Interpolate and replace nodata or outlier values.

* Smooth.SavitzkyGolay: Use the Savitzky Golay method to smooth the data.

* Smooth.MovingAverage: Use the Moving Average method to smooth the data.

* Evaluation.RMSE: Root Mean Square Error.

* Evaluation.NRMSE: Normalized Root Mean Square Error.

* Evaluation.D: D index.

* Evaluation.CORR: Correlation coefficient and significance level.

* Evaluation.R2: Decisive factor.

* Evaluation.MaxAE: Maximum Absolute Error.

* Evaluation.Select:Select one or more Evaluation indicators to be calculated in evaluation for calculation.

* Evaluation.Methods: Record all evaluation methods in the evaluation class.

* Kernel.Aggregate: Array aggregation.

* Kernel.GeneralFilter: Perform general filtering on the array.

* Kernel.GaussFilter: Perform gaussian filtering on the array.

System interaction (osf)
---------------------------

* GetPath: Find the target file.

* Zip: Compress files or folders to be a .Zip file.

* UnZip: Unzip the. Zip file.

* DateSeries: Construct a date series.

* Modify.Rename: Change the original file (folder) name to a new name.

* Modify.Replace: Replace the string in the original file (folder) name as the new file (folder) name.

* Modify.Intercept: Intercept some strings in the file (folder) name as the new file (folder) name.

* MultiThreading: Create multiple threads to realize the synchronous execution of multiple parameters of the same function.

Space miscellaneous calculation (smc)
-------------------------------------

* CALArea: Calculates the area of the polygon formed by the input multipoint.

* CALDistance: Calculate the distance between two or more input points.

* TRANCoordinate: Transform the coordinates of the input point to the coordinates of the target coordinate system.

* Interpolate.IDW: Spatial interpolation of point data based on inverse distance weight method.

* Interpolate.NaturalNeighbor: Spatial interpolation of point data based on natural neighbor method.

* Interpolate.BSpline: Spatial interpolation of point data based on B-spline method.

* Interpolate.Kriging: Spatial interpolation of point data based on ordinary or universal kriging method.

* Interpolate.Trend: Spatial interpolation of point data based on trend method.

Raster analysis (raa)
---------------------------

* DEM.Roughness: Calculate roughness from any supported DEM raster file.

* DEM.HillShade: Calculate hill shade from any supported DEM raster file.

* DEM.Slope: Calculate slope from any supported DEM raster file.

* DEM.Aspect: Calculate aspect from any supported DEM raster file.

* DEM.TRI: Calculate terrain ruggedness index from any supported DEM raster file.

* DEM.TPI: Calculate topographic position index from any supported DEM raster file.

* Kernel.Aggregate: Raster aggregation.

* Kernel.GeneralFilter: Perform general filtering on the image.

* Kernel.GaussFilter: Perform gaussian filtering on the image.

* Extraction.Isopleth: Generate a smooth curve formed by connecting points with equal quantity index values.

Raster processing (rasp)
---------------------------

* BandSynthesis: Single-band file synthesis multi-band file.

* BandDecomposition: Split multi-band files into single-band files.

* Clip: Clip the raster by the vector boundary.

* ToOtherFormat: Convert one raster format to another raster format.

* Mosaic: Combine multiple raster datasets into a new raster dataset.

* Resample: Change the spatial resolution of raster data.

* Reproject: Project spatial data from one coordinate system to another.

* ChangeDataType: Change the data type of the raster.

* MultiSDSToTif: Extract multi-dimensional data containing sub-data sets as GTiff files.

* ToVector: Convert raster data to vector data.

* WriteRaster: Save the numpy array as a raster.

* GenerateOVR: Construct .ovr raster pyramids for GTiff files, or compulsorily construct .ovr pyramids for other types of raster format.

* OrthophotoCorrection: Orthorect the image based on rational polynomial coefficients (RPC).

* Deformation: Complete one or more functions such as mosaic-cutting-resampling-reprojection-format conversion.

* Fusion.Pansharpen: Fusion of panchromatic images and multispectral images based on Pansharpen method.

* AddColorTable: Add color mapping to raster data.

* SplitImage: Cut an image into small images with a specific number of rows and columns.

Vector processing (vesp)
----------------------------

* Split: Split each element of the vector file into a single file.

* Check: Vector file validity check.

* ToRaster: Convert vector layer to raster file.

* Clip: Use vector to clip vector.

* Erase: Remove the intersecting part of the second vector from the first vector.

* Intersection: Take the intersection of two vectors.

* Union: Take the union of two vectors.

* Update: Update one vector with another.

* ToOtherFormat: Convert one vector format to another.

* Reproject: Convert the projection of the vector file to another projection.

* SymDifference: Take the part where two vectors do not intersect.

* Simplify: Simplify features in vector data.

* FixGeometry: Fix invalid geometric features in vector data.

Thanks
--------

Thank you for giving me encouragement, classmates, colleagues and friends all the way. Because of your existence, I have more power to complete. I will not list the personnel here, but I still sincerely thank you.

Due to the limited level, there will be more or less problems in the function. Looking forward to your feedback and corrections. 

More functions will be added later. I hope you can provide valuable comments.

