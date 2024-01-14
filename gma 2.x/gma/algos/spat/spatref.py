# -*- coding: utf-8 -*-


from ..core.iplib import osr

class SpatialReference:
    '''
    Coordinate system!
    
    **Optional
    ----------
    Proj = str, int or a class of gma SpatialReference. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or SpatialReference class.

    '''
    
    def __init__(self, Proj = 'WGS84'):
        
        if isinstance(Proj, osr.SpatialReference):
            self._Spat = Proj
        elif isinstance(Proj, SpatialReference):
            self._Spat = Proj._Spat
        elif Proj == '':
            self._Spat = osr.SpatialReference()           
        else:
            self._Spat = osr.SpatialReference()
            
            try:
                Proj = int(Proj)
            except:
                pass
            
            # EPSG\EPSGA
            if isinstance(Proj, int):
                Info = self._Spat.ImportFromEPSG(Proj)
                if Info != 0:
                    Info = self._Spat.ImportFromEPSGA(Proj)  
            else:
                Info = 5
            # 其他    
            if Info != 0:
                Proj = str(Proj)
                InWKT = str(osr.GetUserInputAsWKT(Proj))
                Info = self._Spat.ImportFromWkt(InWKT)            
                if Info != 0:
                    ProjMethods = ['Wkt', 'Proj4', 'ERM', 'ESRI', 'MICoordSys', 'Ozi', 'PCI', 'USGS', 'Url', 'XML']
                    for M in ProjMethods:
                        try:
                            Info = eval(f'self._Spat.ImportFrom{M}(Proj)') 
                        except:
                            pass
                        if Info == 0:
                            break  
                if Info != 0:
                    raise ValueError(f'Unsupported coordinate system: {Proj}!') 
                       
    @property 
    def AxesCount(self):    
        '''Number of coordinate axes.--> int'''    
        return self._Spat.GetAxesCount()
    
    @property 
    def InvFlattening(self):    
        '''Inverse flattening.--> float'''    
        return self._Spat.GetInvFlattening()
    
    @property
    def Name(self):    
        '''Name of the coordinate system.--> str'''    
        return self._Spat.GetName()
    
    @property
    def SpheroidName(self):    
        '''Spheroid name.--> str'''    
        return self._Spat.GetAttrValue("SPHEROID")

    @property 
    def SemiMajor(self):    
        '''Semi-major axis.--> float'''    
        return self._Spat.GetSemiMajor()
    
    @property
    def SemiMinor(self):    
        '''Semi-minor axis.--> float'''    
        return self._Spat.GetSemiMinor()
        
    @property
    def AngularUnits(self):    
        '''Angular units.--> float'''    
        return self._Spat.GetAngularUnits()

    @property
    def AngularUnitsName(self):    
        '''Angular units name.--> str'''    
        return self._Spat.GetAngularUnitsName()

    @property 
    def LinearUnits(self):    
        '''Linear units.--> float'''    
        return self._Spat.GetLinearUnits()
    
    @property 
    def LinearUnitsName(self):    
        '''Linear units name.--> str'''    
        return self._Spat.GetLinearUnitsName()
   
    @property 
    def EPSG(self):    
        '''EPSG Code.'''    
        try:
            EPSG = eval(self._Spat.ExportToPROJJSON())['id']['code']
        except:
            EPSG = 0   
            
        return EPSG
            
    @property 
    def PRIMEM(self):
        '''The difference between the zero meridian and the Greenwich meridian.'''     
        Value = self._Spat.GetAttrValue('PRIMEM', 1)
        return float(Value)
    
    @property 
    def PRIMEMName(self):
        '''The prime meridian name.'''     
        Name = self._Spat.GetAttrValue('PRIMEM', 0)
        return Name   

    def Export(self, Format = 'Wkt'):
        '''
        Export projection to string.
        
        **Optional
        ----------
        Format = str. Default 'Wkt'.
            Export format. Can be 'MICoordSys', 'PCI', 'PROJJSON', 'PrettyWkt', 
            'Proj4', 'USGS', 'Wkt', 'XML'.        
        
        '''
        MM = ['MICoordSys', 'PCI', 'PROJJSON', 'PrettyWkt', 'Proj4', 'USGS', 'Wkt', 'XML']
        try:
            Geom = eval(f'self._Spat.ExportTo{Format}()')
        except:
            raise ValueError(f'Please select the type from {", ".join(MM)}!') from None
        
        return Geom     

    def GetProjParms(self):
        '''Get projection parameters.'''
        Parms = {}
        if self._Spat.IsProjected() == 1:
            try:
                ParmsList = eval(self._Spat.ExportToPROJJSON())['conversion']['parameters']
            except:
                try:
                    ParmsList = eval(self._Spat.ExportToPROJJSON())['components'][0]['conversion']['parameters']
                except:
                    pass
        else:
            ParmsList = []
            
        for p in ParmsList:
            if 'name' in p:
                Name = p.pop('name')
                Parms[Name] = p
        return Parms

    @property 
    def AeraOfUse(self):
        '''Get the area where the coordinate system is used. West, South, East, North in degree.'''
        AOU = self._Spat.GetAreaOfUse()
        
        try:
            West = AOU.west_lon_degree
            East = AOU.east_lon_degree
            South = AOU.south_lat_degree
            North = AOU.north_lat_degree
            # if West > East:
            #     East = 180 + East - (-180)
  
        except:
            CLONG = self._GetCentralLongitude()
            West = CLONG - 180
            East = CLONG + 180          
            South = -90
            North = 90
            
        def TranLON(BOUOne, Max = 180):
            if (Max >= BOUOne >= -Max):
                return BOUOne
            elif BOUOne > Max:
                return (BOUOne - Max) % (Max * 2) - Max
            else:
                return (BOUOne + Max) % (-Max * 2) + Max
        
        West = TranLON(West, 180)
        East = TranLON(East, 180)
        South = TranLON(South, 180)
        North = TranLON(North, 180)
        
        # if East - West == 360:
        #     East = East - 0.01
        #     West = West + 0.01
        # South = max([South, -89.99])
        # North = min([North, 89.99])

        return [West, South, East, North]
        
    @property 
    def Type(self):        
        '''Space Reference Type'''
        Type = []
        if self._Spat.IsCompound() == 1:
            Type.append('Compound')
        if self._Spat.IsDerivedGeographic() == 1:
            Type.append('DerivedGeographic')
        if self._Spat.IsGeocentric() == 1:
            Type.append('Geocentric')
        if self._Spat.IsGeographic() == 1:
            Type.append('Geographic')
        if self._Spat.IsLocal() == 1:
            Type.append('Local')
        if self._Spat.IsProjected() == 1:
            Type.append('Projected')
        if self._Spat.IsVertical() == 1:
            Type.append('Vertical')
            
        Type = '/'.join(Type)
        
        return Type
   
    def _GetCentralLongitude(self):
        '''Get the longitude of the central meridian.'''

        if self._Spat.IsProjected() == 0:
            CLONG = self.PRIMEM
        else:
            CLONG = 112
            ProjParms = self.GetProjParms()
            CLONGNames = ['Longitude of natural origin',
                          'Longitude of projection centre',
                          'Longitude of origin',
                          'Longitude of false origin']
            
            for n in CLONGNames:
                if n in ProjParms:
                    CLONG = ProjParms[n]['value']
            
 
        return CLONG     

    def ShowInWorld(self):
        '''Show the area of use on a world map.'''
        from ...map import plot, inres

        # XW = self.AeraOfUse[2] - self.AeraOfUse[0]
        # YH = self.AeraOfUse[3] - self.AeraOfUse[1]

        # Extent = [self.AeraOfUse[0] - XW * 0.2, self.AeraOfUse[1] - YH * 0.2,
        #           self.AeraOfUse[2] + XW * 0.2, self.AeraOfUse[3] + YH * 0.2]

        # MapF = plot.MapFrame(BaseMapProj = 4326, Extent = Extent)

        MapF = plot.MapFrame(BaseMapProj = 4326)

        MapL0 = MapF.AddLayer(inres.WorldLayer.Land, FaceColor = '#E6E6FA', EdgeColor = 'lightgray', LineWidth = 0.1)
        # MapD0 = MapF.AddDataSetDiscrete(inres.WorldDataSet.NaturalEarth)

        MapF0 = MapF.AddFeature(self.GetUseFeatureInWGS84(),
                                FaceColor = [1, 0.84, 0, 0.4],
                                EdgeColor = 'gray', LineWidth = 0.2)



        

