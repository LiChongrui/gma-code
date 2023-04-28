# -*- coding: utf-8 -*-


from .iplib import osr

class SpatialReference:
    '''Coordinate system!'''
    
    def __init__(self, Proj = 'WGS84'):
        self._Spat = osr.SpatialReference()
        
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
            try:
                self.EPSG = eval(self._Spat.ExportToPROJJSON())['id']['code']
            except:
                self.EPSG = 0                    
        else:
            self.EPSG = Proj

        self.AngularUnits = self._Spat.GetAngularUnits()
        self.AngularUnitsName = self._Spat.GetAngularUnitsName()

        self.AxesCount = self._Spat.GetAxesCount()
        self.InvFlattening = self._Spat.GetInvFlattening()
        self.LinearUnits = self._Spat.GetLinearUnits()
        self.LinearUnitsName = self._Spat.GetLinearUnitsName()
        self.Name = self._Spat.GetName()
        self.SemiMajor = self._Spat.GetSemiMajor()
        self.SemiMinor = self._Spat.GetSemiMinor()  
        
    @property 
    def PRIMEM(self):
        '''The difference between the zero meridian and the Greenwich meridian.'''     
        Name = self._Spat.GetAttrValue('PRIMEM', 0)
        Value = self._Spat.GetAttrValue('PRIMEM', 1)
        return {Name: float(Value)}

    def Export(self, Format = 'Wkt'):
        '''Export projection to string.'''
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
            if West > East:
                East = 180 + East - (-180)
  
        except:
            CLONG = self._GetCentralLongitude()
            West = CLONG - 180
            East = CLONG + 180          
            South = -90
            North = 90

        if East - West == 360:
            East = East - 0.01
            West = West + 0.01
        South = max([South, -89.99])
        North = min([North, 89.99])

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
            CLONG = float(list(self.PRIMEM.values())[0])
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


