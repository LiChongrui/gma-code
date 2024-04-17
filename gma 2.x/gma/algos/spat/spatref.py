# -*- coding: utf-8 -*-


from ..core.iplib import osr, pd, cached_property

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
        elif Proj == '' or Proj is None:
            self._Spat = osr.SpatialReference()  
        else:
            self._Spat = osr.SpatialReference()
            
            ## 格式化参数
            if isinstance(Proj, int):
                pass
            else:
                try:
                    Proj = int(Proj)
                except:
                    Proj = str(Proj)

            ## 生成参数
            if isinstance(Proj, str):
                InWKT = osr.GetUserInputAsWKT(Proj)
                if isinstance(InWKT, str):
                    Info = self._Spat.ImportFromWkt(InWKT)
                else:
                    Info = 5
                    
                def _FromStr(Spat, Proj):
                    ProjMethods = ['Wkt', 'Proj4', 'ESRI', 'MICoordSys', 
                                   'Ozi', 'PCI', 'USGS', 'Url', 'XML']
                    for M in ProjMethods:
                        try:
                            Info = eval(f'Spat.ImportFrom{M}(Proj)')
                        except:
                            Info = 5
                            continue
                        if Info == 0:
                            return 0
                    return 5

                if Info != 0:
                   Info = _FromStr(self._Spat, Proj)
                   
            else: # EPSG\EPSGA
                Info = self._Spat.ImportFromEPSG(Proj)
                if Info != 0:
                    Info = self._Spat.ImportFromEPSGA(Proj)

            # 初始化异常   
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
    def DatumName(self):    
        '''Datum name.--> str'''    
        return self._Spat.GetAttrValue("DATUM")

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
        
        Value = self._Spat.GetAngularUnits()
        Units = self._Spat.GetAngularUnitsName()
        
        return [Value, Units]

    @property 
    def LinearUnits(self):    
        '''Linear units and name. -> list [Value, Name]'''  
        
        Value = self._Spat.GetLinearUnits()
        Units = self._Spat.GetLinearUnitsName()
        
        return [Value, Units]
   
    @property 
    def WKID(self):    
        '''Well-known ID Code and name. -> list [Value, Name]'''  
        
        try:
            if self._Spat.AutoIdentifyEPSG() == 0:
                ID = int(self._Spat.GetAttrValue('AUTHORITY', 1))
                IDName = self._Spat.GetAttrValue('AUTHORITY', 0)  
            else:
                ID = IDName = ''
        except:
            ID = IDName = ''
            
        return [ID, IDName]

    @property 
    def Primem(self):
        '''The prime meridian and name. -> list [Value, Name]'''  
        
        Value = self._Spat.GetAttrValue('PRIMEM', 1)
        Value = 0 if Value is None else float(Value)
        
        Name = self._Spat.GetAttrValue('PRIMEM', 0)
        
        return [Value, Name] 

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

    @property 
    def AeraOfUse(self):
        '''Get the area where the coordinate system is used. West, South, East, North in degree.'''
        AOU = self._Spat.GetAreaOfUse()
        
        try:
            West = AOU.west_lon_degree
            East = AOU.east_lon_degree
            South = AOU.south_lat_degree
            North = AOU.north_lat_degree  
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
            CLONG = self.Primem[0]
        else:
            CLONG = 0
            ProjParms = self.GetProjParms()
            CLONGNames = ['Longitude of natural origin',
                          'Longitude of projection centre',
                          'Longitude of origin',
                          'Longitude of false origin']
            
            for n in CLONGNames:
                if n in ProjParms:
                    CLONG = ProjParms[n]['value']

        return CLONG     

    def __eq__(self, OSpatRef):
        '''
        Test whether the two spatial references are the same. -> bool
        '''    
        
        if self._Spat.IsSame(SpatialReference(OSpatRef)._Spat) == 1:
            return True
        else:
            return False

    def __str__(self):
        '''WKT -> str'''    
        return self._Spat.__str__()

    def __repr__(self):
        '''WKT -> str'''    
        return self._Spat.__str__()    
    
    @property
    def ProjMethod(self):
        '''The project method name. -> str'''  
        return self._Spat.GetAttrValue('PROJECTION')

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
    
    @cached_property 
    def _GeogCSInfo(self):
        '''Geographic info. -> DataFrame'''

        GeogCS = SpatialReference(self._Spat.CloneGeogCS())
        
        
        Indexs0 = ['GeogCS'] * 8
        Indexs1 = ['Name', 'Angular Unit', 'Primem', 'Datum', 'Spheriod', 'SemiMajor',
                   'SemiMinor', 'InvFlattening']
        Index = pd.MultiIndex.from_arrays([Indexs0, Indexs1])
        
        GeogCSInfo = pd.DataFrame('', index = Index,
                                  columns = ['Value', 'Type'], 
                                  dtype = 'object')
        GeogCSInfo.columns.name = 'Item'    

        GeogCSInfo.at[('GeogCS', 'Name'), 'Value'] = GeogCS.Name
        
        GeogCSInfo.loc[('GeogCS', 'Angular Unit'), :] = GeogCS.AngularUnits
        
        GeogCSInfo.loc[('GeogCS', 'Primem'), :] = GeogCS.Primem
        
        GeogCSInfo.at[('GeogCS', 'Datum'), 'Value'] = GeogCS.DatumName
        
        GeogCSInfo.at[('GeogCS', 'Spheriod'), 'Value'] = GeogCS.SpheroidName
        GeogCSInfo.at[('GeogCS', 'SemiMajor'), 'Value'] = GeogCS.SemiMajor
        GeogCSInfo.at[('GeogCS', 'SemiMinor'), 'Value'] = GeogCS.SemiMinor
        
        GeogCSInfo.at[('GeogCS', 'InvFlattening'), 'Value'] = GeogCS.InvFlattening

        return GeogCSInfo        

    @cached_property 
    def _ProjCSInfo(self):
        '''Projected info. -> DataFrame.'''
        
        if 'Projected' in self.Type:
            
            Indexs1 = ['Projection Method']
            Values = [self.ProjMethod]
            Units = ['']
            
            Indexs1.append('Linear Unit')
            
            LinearUnits = self.LinearUnits
            Values.append(LinearUnits[0])
            Units.append(LinearUnits[1])

            ProjParms = self.GetProjParms()
            
            for k, v in ProjParms.items():
                PN = k.replace('_', ' ').title()
                Indexs1.append(PN)
                Values.append(v.get('value', ''))

                U = v.get('unit', '')
                if isinstance(U, dict):
                    Units.append(U.get('value', ''))
                else:
                    Units.append(U)

            Indexs0 = ['ProjCS'] * len(Indexs1)
            Index = pd.MultiIndex.from_arrays([Indexs0, Indexs1])
            
            ProjCSInfo = pd.DataFrame('', index = Index,
                                      columns = ['Value', 'Type'], 
                                      dtype = 'object')
            ProjCSInfo.columns.name = 'Item'            

            ProjCSInfo['Value'] = Values
            ProjCSInfo['Type'] = Units
            
        else:
            ProjCSInfo = pd.DataFrame()
        
        return ProjCSInfo  

    @cached_property 
    def _SpatRefInfo(self):
        '''Spatial Reference info. -> DataFrame'''
        
        Indexs0 = ['Base'] * 3
        Indexs1 = ['Spatial Reference Name', 'Aera Of Use', 'Well-known ID']
        Index = pd.MultiIndex.from_arrays([Indexs0, Indexs1])
        
        SpatRefInfo = pd.DataFrame('', index = Index, 
                                   columns = ['Value', 'Type'], dtype = 'object')
        SpatRefInfo.columns.name = 'Item'
        
        SpatRefInfo.loc[Index[0], 'Value'] = self.Name
        SpatRefInfo.loc[Index[1], 'Value'] = self.AeraOfUse
        
        SpatRefInfo.loc[Index[2], :] = self.WKID

        
        return SpatRefInfo         
    
    @cached_property  
    def Info(self):
        '''Spatial Reference info. -> DataFrame'''
        if self.__str__() == '':
            return pd.DataFrame()

        SpatRefInfo = self._SpatRefInfo

        GeogCSInfo = self._GeogCSInfo
        
        ProjCSInfo = self._ProjCSInfo

        ########################################################

        return pd.concat([SpatRefInfo, ProjCSInfo, GeogCSInfo])
    
    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
        return  self.Info._repr_html_()